"""Read-only checks of the post hoc ICA arm on the compute server (m4d).

Use the queue's GEDAI_OUT. Check recording quality, ERP rows and epoch metadata,
then rebuild fold fingerprints and score means for each result. After collection,
check the score tables used for fitting. Only --stage partial permits missing
ICA results. The default also requires both removed signals.
"""

import argparse
import json

import numpy as np
import pandas as pd

import decoding
import study
from run_decoding import NATIVE_POSTHOC, SUBJECTS, result_file, signature

MAIN = ("nativeinput", "nativegedai", "nativeica")
CONTROLS = ("removed_nativegedai", "removed_nativeica")


def require(condition, context):
    if not condition:
        raise ValueError(context)


def recordings():
    index = ["subject", "task"]
    qc = pd.read_csv(study.QC / "recordings_nativeica.csv").set_index(index, verify_integrity=True)
    artifacts = pd.read_csv(study.TABLES / "nativeica_artifact_measures.csv").set_index(index, verify_integrity=True)
    old = pd.read_csv(study.TABLES / "artifact_measures.csv")
    gedai = old[old.version == "nativegedai"].set_index(index, verify_integrity=True)
    tasks = {spec["task"] for spec in study.EXPERIMENTS.values()}
    expected = {(s, task) for s in SUBJECTS for task in tasks}
    for frame in (qc, artifacts, gedai):
        require(set(frame.index) == expected, f"Recording mismatch: {set(frame.index) ^ expected}")
    before = [
        "n_samples", "n_blinks_found", "n_blinks_used", "blink_uV_before",
        "heog_r2_before", "hf_power_db_before", "line_db_before",
    ]
    require(artifacts[before].equals(gedai.loc[artifacts.index, before]), "Different artifact inputs")
    for (subject, task), row in qc.iterrows():
        path = study.NATIVE_DERIVATIVES / subject / f"{subject}_task-{task}_desc-nativeica_qc.json"
        q = json.loads(path.read_text())
        ica = q["ica"]
        require((q["subject"], q["task"]) == (subject, task), path)
        require(study.clean_file(subject, task, "nativeica").stat().st_size > 0, path)
        require(q["input_is_saved_file"] and q["input_max_abs_diff_with_saved_uV"] <= 1e-2 * q["input_rms_uV"], path)
        require(ica["removal_max_abs_error_uV"] <= 1e-3 * q["input_rms_uV"], path)
        rank = min(q["rank_eig"], q["rank_svd"])
        # The original 232 recordings predate the rank cap (December 17, point 11).
        if q.get("rank_capped", False):
            require(rank == 30 and q["eigenvalue_smallest"] < 1e-4 * q["eigenvalue_next"], path)
            rank = 29
        require(2 <= rank <= 29 and rank == row["rank"] == q["rank"] == ica["n_components"], path)
        probabilities = np.asarray(ica["iclabel_probabilities"])
        require(probabilities.shape == (rank, 7) and np.isfinite(probabilities).all(), path)
        for label in ("Eye", "Muscle"):
            flags = probabilities[:, ica["iclabel_classes"].index(label)] >= 0.90
            require(flags.sum() == row["n_removed_" + label.lower()], path)
        require(row.n_removed == row.n_removed_eye + row.n_removed_muscle == ica["n_removed"], path)
    print(f"{len(qc)} recordings checked, {qc.n_removed_eye.sum()} eye and {qc.n_removed_muscle.sum()} muscle components")
    return qc


def erp_rows():
    keys = ["subject", "experiment"]
    table = pd.read_csv(study.TABLES / "nativeica_erp_measures.csv").set_index(keys, verify_integrity=True)
    expected = {(s, e) for s in SUBJECTS for e in study.EXPERIMENTS}
    require(set(table.index) == expected, "Missing or unexpected ERP rows")
    existing = pd.read_csv(study.TABLES / "erp_measures.csv")
    columns = ["n_first_class", "n_second_class", "enough_trials"]
    for version in ("nativeinput", "nativegedai"):
        other = existing[existing.version == version].set_index(keys, verify_integrity=True)
        require(table[columns].equals(other.loc[table.index, columns]), f"ERP trials differ from {version}")
    for experiment in study.EXPERIMENTS:
        path = study.TABLES / f"nativeica_erp_waves_{experiment}.csv"
        waves = pd.read_csv(path).set_index(keys, verify_integrity=True)
        participants = {key for key in table[table.enough_trials].index if key[1] == experiment}
        require(set(waves.index) == participants, path)
        times = study.time_columns(waves)
        require(times and np.isfinite(waves[times]).all().all(), path)
    print(f"{len(table)} ERP rows, {table.enough_trials.sum()} difference waves")
    return table


def epoch_metadata(subject, experiment, version):
    path = study.epochs_file(subject, experiment, version)
    with np.load(path) as block:
        counts = json.loads(str(block["counts"]))
        enough = min(counts.values()) >= decoding.MIN_TRIALS_PER_CLASS
        require(("data" in block.files) == enough, path)
        metadata = {k: block[k] for k in block.files if k != "data"}
    return counts, metadata


def score_rows(versions):
    """Index exactly one row per case and version, including exclusions."""
    rows = {}
    for filename in ("decoding_scores.csv", "nativeica_decoding_scores.csv"):
        table = pd.read_csv(study.TABLES / filename)
        for row in table[table.version.isin(versions)].itertuples():
            key = row.subject, row.experiment, row.version
            require((row.version in NATIVE_POSTHOC) == filename.startswith("nativeica_"), (filename, key))
            require(key not in rows, f"Duplicate score row: {key}")
            rows[key] = row
    expected = {(s, e, v) for s in SUBJECTS for e in study.EXPERIMENTS for v in versions}
    require(rows.keys() == expected, f"Missing or unexpected score rows: {rows.keys() ^ expected}")
    return rows


def check_score(row, report, classes):
    """Compare the fitted scores at the six significant digits written by both collectors."""
    key = row.subject, row.experiment, row.version
    require(row.pipeline == report["pipeline"] == "native" and row.decoded == report["decoded"], key)
    require([row.n_first_class, row.n_second_class] == [report["n_trials"][c] for c in classes], key)
    if not row.decoded:
        require(row.reason == report["reason"], key)
        return
    for name in ("folds_eegnet", "folds_sliding", "n_folds_eegnet", "n_folds_sliding", "removed_nothing"):
        require(getattr(row, name) == report[name], (key, name))
    for name in ("eegnet_balanced_accuracy", "sliding_mean_after_baseline"):
        require(getattr(row, name) == float("%.6g" % report[name]), (key, name))
    for i, value in enumerate(report["eegnet_folds"], 1):
        require(getattr(row, f"eegnet_fold_{i}") == float("%.6g" % value), (key, i))


def check_case(subject, experiment, spec, erp, unchanged, totals, rows):
    counts, reference = epoch_metadata(subject, experiment, "nativeinput")
    for version in ("nativeica", "nativegedai"):
        other, meta = epoch_metadata(subject, experiment, version)
        require(
            counts == other and reference.keys() == meta.keys()
            and all(np.array_equal(reference[k], meta[k]) for k in reference),
            f"Trial metadata differ: {subject} {experiment} {version}",
        )
    enough = min(counts.values()) >= decoding.MIN_TRIALS_PER_CLASS
    require(
        enough == erp.enough_trials
        and [counts[c] for c in spec["classes"]] == [erp.n_first_class, erp.n_second_class],
        f"ERP counts differ from epochs: {subject} {experiment}",
    )
    if enough:
        # Event numbers do not always follow the order of the ERP contrast.
        ids = json.loads(str(reference["event_id"]))
        events = reference["events"][:, -1]
        labels = events - 1
        require(
            set(ids) == set(spec["classes"]) and set(ids.values()) == {1, 2}
            and len(events) == sum(counts.values())
            and {name: int((events == code).sum()) for name, code in ids.items()} == counts,
            f"Class counts differ: {subject} {experiment}",
        )
        net, sliding = decoding.folds_eegnet(labels), decoding.folds_sliding(labels)
        if unchanged:
            x, _ = study.load_epochs(subject, experiment, "nativeica")
            y, _ = study.load_epochs(subject, experiment, "nativeinput")
            require(np.array_equal(x.data, y.data), f"Unflagged signal changed: {subject} {experiment}")
    for version in totals:
        path = result_file(subject, experiment, version)
        failed = result_file(subject, experiment, version, failed=True)
        require(not failed.exists(), failed)
        if rows is None and version in NATIVE_POSTHOC and not path.exists():
            continue
        r = json.loads(path.read_text())
        require((r["subject"], r["experiment"], r["version"]) == (subject, experiment, version), path)
        require(r["seed"] == decoding.EEGNET_SEED and r["n_trials"] == counts and r["decoded"] == enough, path)
        if not enough:
            require(r["reason"] == "fewer than 10 trials in a class", path)
        else:
            require(r["folds_eegnet"] == signature(net) and r["folds_sliding"] == signature(sliding), path)
            scores = np.asarray(r["eegnet_folds"])
            course = np.asarray(r["sliding_timecourse"])
            times = reference["times"]
            require(len(net) == len(scores) == r["n_folds_eegnet"] and len(sliding) == r["n_folds_sliding"], path)
            require(np.array_equal(times, r["times"]) and times.shape == course.shape, path)
            for values in (scores, course):
                require(((0 <= values) & (values <= 1)).all(), path)
            require(abs(scores.mean() - r["eegnet_balanced_accuracy"]) < 1e-12, path)
            require(abs(course[times >= spec["after_baseline"]].mean() - r["sliding_mean_after_baseline"]) < 1e-12, path)
            if version == "removed_nativeica" and unchanged:
                require(r["removed_nothing"] and (scores == 0.5).all() and (course == 0.5).all(), path)
        if rows is not None:
            check_score(rows[subject, experiment, version], r, spec["classes"])
        totals[version][int(enough)] += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("partial", "main", "control"), default="control")
    stage = parser.parse_args().stage
    require(study.VARIANT == "written", "Use GEDAI_VARIANT=written")
    failures = list((study.ROOT / "logs" / "failed").glob("*_nativeica.txt"))
    failures += list((study.OUT_NATIVE_DERIVATIVES / "epochs").glob("sub-*/*_nativeica.failed.txt"))
    require(not failures, failures)
    qc = recordings()
    erp = erp_rows()
    versions = MAIN if stage == "main" else MAIN + CONTROLS
    rows = None if stage == "partial" else score_rows(versions)
    for experiment, spec in study.EXPERIMENTS.items():
        totals = {v: [0, 0] for v in versions}
        for subject in SUBJECTS:
            unchanged = qc.loc[(subject, spec["task"]), "n_removed"] == 0
            check_case(subject, experiment, spec, erp.loc[(subject, experiment)], unchanged, totals, rows)
        for version, (excluded, decoded) in totals.items():
            left = len(SUBJECTS) - excluded - decoded
            print(f"{experiment} {version}: {decoded} decoded, {excluded} excluded, {left} outstanding")
    print(f"Checks passed for stage {stage}")


if __name__ == "__main__":
    main()
