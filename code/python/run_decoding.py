"""Decoding of every participant, experiment and version (docs/parameters.md section 8).

Controlled comparison, all on the trials and folds of the common stream:
    ica, gedai          the two arms (primary outcome)
    common              before the branch, as a level of reference (secondary)
    eog                 the two bipolar EOG channels alone (control, section 8.5)
    removed_ica, removed_gedai   what each arm removed, input minus output (control)
Native pipelines (section 10). The folds are drawn on the complete trial list of the
recording and each pipeline uses its kept trials inside them:
    nativegedai, nativeinput, nativeeog, removed_nativegedai   all trials
    ica_native          arm A (the native EEGLAB pipeline) on its kept trials
Post hoc arm without rejection of data (docs/decisions.md, December 17, 2026), on the
trials and folds of nativeinput, as nativegedai:
    nativeica           ICA and ICLabel on the filtered-only data, all trials
    removed_nativeica   what it removed (control)
These two are decoded only when named with --versions, and --collect leaves them out,
so the tables of the study do not change. run_nativeica.py collects them.

One task is one participant, experiment and version. It writes one file in
derivatives/outcomes/decoding/ and is skipped when the file exists. The epochs are read
from the files that export_epochs.py wrote with EEGPrep.

Post hoc (docs/decisions.md, December 11, 2026, point 3): with --seed the EEGNet
decoder is run again with another seed, which sets the shuffling of its 5 folds, its
initial weights and its batch order. Seed 108 is the planned analysis and writes the
files above. Another seed writes <...>_seed<seed>.json with the EEGNet scores only (the
time-resolved decoder has no random part). --collect also writes
decoding_scores_seeds.csv, one row per participant, experiment, arm and seed.

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python run_decoding.py --jobs 24                     # everything that is missing
    python run_decoding.py --jobs 24 --experiments P3 --versions ica gedai   # a part of it
    python run_decoding.py --jobs 24 --versions ica gedai --seed 109         # another seed
    python run_decoding.py --only sub-001 P3 gedai       # one task
    python run_decoding.py --collect                     # tables in results/tables/
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import decoding
import study

OUTDIR = study.OUT_DERIVATIVES / "outcomes" / "decoding"
NATIVE_OUTDIR = study.OUT_NATIVE_DERIVATIVES / "outcomes" / "decoding"
SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
CONTROLLED = ["ica", "gedai", "common", "eog", "removed_ica", "removed_gedai"]
NATIVE = ["nativegedai", "nativeinput", "nativeeog", "removed_nativegedai", "ica_native"]
VARIANT_FREE = NATIVE[:4]  # these do not depend on the variant of the controlled pipeline
NATIVE_POSTHOC = ["nativeica", "removed_nativeica"]  # post hoc, December 17, 2026: variant free as well


def result_file(subject: str, experiment: str, version: str, failed: bool = False, seed: int = decoding.EEGNET_SEED) -> Path:
    """File of one task. The versions of the native GEDAI pipeline are computed once,
    in the folder of the pipeline as written, and read from there by every variant.
    The planned seed has no mark in the name, as before."""
    folder = NATIVE_OUTDIR if version in VARIANT_FREE + NATIVE_POSTHOC else OUTDIR
    mark = "" if seed == decoding.EEGNET_SEED else f"_seed{seed}"
    return folder / f"{subject}_{experiment}_{version}{mark}.{'failed.txt' if failed else 'json'}"


def epochs_data(subject: str, experiment: str, desc: str, events: np.ndarray) -> np.ndarray:
    """Epochs of one version, checked to be the trials of the reference version."""
    epochs, _ = study.load_epochs(subject, experiment, desc)
    if not np.array_equal(epochs.events, events):
        raise RuntimeError(f"{subject} {experiment} {desc}: the trials differ from those of the reference version")
    return epochs.get_data(copy=False)


def restrict_folds(folds: list[tuple[np.ndarray, np.ndarray]], position: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """Folds of the complete trial list, expressed on the kept trials of one pipeline.

    position[i] is the place of trial i of the complete list among the kept trials, or
    -1 when the pipeline did not keep it.
    """
    restricted = []
    for train, test in folds:
        restricted.append((position[train][position[train] >= 0], position[test][position[test] >= 0]))
    return restricted


def usable_folds(folds: list[tuple[np.ndarray, np.ndarray]], labels: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """The folds that have both classes in their training part and in their test part."""
    return [(train, test) for train, test in folds if len(np.unique(labels[train])) == 2 and len(np.unique(labels[test])) == 2]


def load_task(subject: str, experiment: str, version: str, seed: int = decoding.EEGNET_SEED) -> dict:
    """Data, labels and folds of one task."""
    task = study.EXPERIMENTS[experiment]["task"]
    native = version in NATIVE + NATIVE_POSTHOC
    reference_desc = "nativeinput" if native else "common"
    reference, counts = study.load_epochs(subject, experiment, reference_desc)
    if min(counts.values()) < decoding.MIN_TRIALS_PER_CLASS:
        return {"n_trials": counts, "x": None, "reason": "fewer than 10 trials in a class"}
    labels = study.labels_of(reference)
    result = {"times": reference.times, "labels": labels, "n_trials": counts}
    folds_net = decoding.folds_eegnet(labels, seed)
    folds_time = decoding.folds_sliding(labels)

    def data(desc: str) -> np.ndarray:
        return epochs_data(subject, experiment, desc, reference.events)

    if version in ("common", "nativeinput"):
        x = reference.get_data(copy=True)
    elif version in ("ica", "gedai", "eog", "nativegedai", "nativeeog", "nativeica"):
        x = data(version)
    elif version in ("removed_ica", "removed_gedai", "removed_nativegedai", "removed_nativeica"):
        x = reference.get_data(copy=True) - data(version.removeprefix("removed_"))
    elif version == "ica_native":
        # arm A on its own kept trials, inside the folds of the complete trial list
        # (export_epochs.py checked that arm A read alone gives the trial list of the
        # common stream, so its epochs of the controlled comparison are these trials)
        kept, result["n_trials"] = study.load_epochs(subject, experiment, "ica")
        if min(result["n_trials"].values()) < decoding.MIN_TRIALS_PER_CLASS:
            return {**result, "x": None, "reason": "fewer than 10 trials in a class"}
        kept_labels = study.labels_of(kept)
        original = study.original_samples(study.load_qc(subject, task))[kept.events[:, 0]]
        # the event times are rounded to the sample in each file apart, and a latency
        # halfway between two samples can go either way: one sample of tolerance
        samples = reference.events[:, 0]
        index = np.clip(np.searchsorted(samples, original), 1, len(samples) - 1)
        index = np.where(np.abs(samples[index - 1] - original) < np.abs(samples[index] - original), index - 1, index)
        if np.abs(samples[index] - original).max() > 1 or len(np.unique(index)) != len(index):
            raise RuntimeError(f"{subject} {experiment}: kept trials of arm A not found in the complete trial list")
        if not np.array_equal(labels[index], kept_labels):
            raise RuntimeError(f"{subject} {experiment}: the kept trials of arm A do not match the complete trial list")
        position = np.full(len(labels), -1)
        position[index] = np.arange(len(index))
        result["labels"] = kept_labels
        # a fold in which arm A kept no trial of one class is left out of the mean, and
        # at least half of the folds must be left (docs/decisions.md, November 27, entry 9)
        n_net, n_time = len(folds_net), len(folds_time)
        folds_net = usable_folds(restrict_folds(folds_net, position), kept_labels)
        folds_time = usable_folds(restrict_folds(folds_time, position), kept_labels)
        if 2 * len(folds_net) < n_net or 2 * len(folds_time) < n_time:
            return {**result, "x": None, "reason": "fewer than half of the folds of the complete trial list hold kept trials of both classes"}
        x = kept.get_data(copy=True)
    else:
        raise ValueError(f"Unknown version {version}")
    return {**result, "x": x, "folds_net": folds_net, "folds_time": folds_time}


def signature(folds: list[tuple[np.ndarray, np.ndarray]]) -> str:
    """Short fingerprint of the test trials of every fold, to check that versions share them."""
    text = ";".join(",".join(str(int(index)) for index in test) for _, test in folds)
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def run_task(subject: str, experiment: str, version: str, force: bool = False, seed: int = decoding.EEGNET_SEED) -> str:
    """Decode one participant, experiment and version, and write the result file.
    With another seed than the planned one, only EEGNet is run."""
    planned = seed == decoding.EEGNET_SEED
    target = result_file(subject, experiment, version, seed=seed)
    failed = result_file(subject, experiment, version, failed=True, seed=seed)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not force and not failed.exists():
        return "skipped"
    spec = study.EXPERIMENTS[experiment]
    start = time.time()
    try:
        loaded = load_task(subject, experiment, version, seed)
        report = {
            "subject": subject,
            "experiment": experiment,
            "version": version,
            "seed": seed,
            "pipeline": "native" if version in NATIVE + NATIVE_POSTHOC else "controlled",
            "n_trials": loaded["n_trials"],
            "decoded": loaded["x"] is not None,
        }
        if loaded["x"] is None:
            report["reason"] = loaded["reason"]
        else:
            x = loaded["x"]
            labels = loaded["labels"]
            times = loaded["times"]
            report["times"] = [float(value) for value in times]
            report["folds_eegnet"] = signature(loaded["folds_net"])
            report["folds_sliding"] = signature(loaded["folds_time"])
            report["n_folds_eegnet"] = len(loaded["folds_net"])
            report["n_folds_sliding"] = len(loaded["folds_time"])
            report["removed_nothing"] = bool(version.startswith("removed_") and not np.any(x))
            if report["removed_nothing"]:
                # the method changed nothing: its removed signal holds no information
                report["eegnet_folds"] = [0.5] * len(loaded["folds_net"])
                course = np.full(len(times), 0.5)
            else:
                report["eegnet_folds"] = [float(score) for score in decoding.decode_eegnet(x, labels, loaded["folds_net"], seed)]
                course = decoding.decode_sliding(x, labels, loaded["folds_time"]).mean(axis=0) if planned else None
            report["eegnet_balanced_accuracy"] = float(np.mean(report["eegnet_folds"]))
            if planned:
                report["sliding_timecourse"] = [float(value) for value in course]
                report["sliding_mean_after_baseline"] = float(course[times >= spec["after_baseline"]].mean())
        report["seconds"] = time.time() - start
        # An interrupted write must not look like a completed task on restart.
        # An exclusion is also a successful result for this exact task and seed.
        temporary = target.with_name(target.name + ".part")
        temporary.write_text(json.dumps(report))
        temporary.replace(target)
        failed.unlink(missing_ok=True)
        return "done" if report["decoded"] else "left out"
    except Exception as error:  # the failure is written next to the results, the batch goes on
        failed.write_text(f"{type(error).__name__}: {error}\n")
        return f"failed: {subject} {experiment} {version} seed {seed}: {type(error).__name__}: {error}"


def collect_seeds(reports: list[dict]) -> None:
    """Table of the EEGNet scores of the two arms for every seed (post hoc)."""
    rows = []
    for report in reports:
        if report["version"] not in ("ica", "gedai") or not report["decoded"]:
            continue
        rows.append(
            {key: report[key] for key in ("subject", "experiment", "version")}
            | {"seed": report.get("seed", decoding.EEGNET_SEED), "eegnet_balanced_accuracy": report["eegnet_balanced_accuracy"], "folds_eegnet": report["folds_eegnet"], "seconds": report["seconds"]}
            | {f"eegnet_fold_{index + 1}": score for index, score in enumerate(report["eegnet_folds"])}
        )
    table = pd.DataFrame(rows).sort_values(["subject", "experiment", "seed", "version"])
    table.to_csv(study.TABLES / "decoding_scores_seeds.csv", index=False, float_format="%.6g")
    # the two arms of a participant, experiment and seed must share their folds
    mixed = table.groupby(["subject", "experiment", "seed"])["folds_eegnet"].nunique()
    complete = table.groupby(["subject", "experiment", "seed"])["version"].nunique()
    print(f"seeds: {table.groupby('seed').size().to_dict()} scores, cases whose arms do not share their folds: {int((mixed > 1).sum())}, cases with one arm only: {int((complete < 2).sum())}")


def collect() -> None:
    """Tables of all the result files, in results/tables/."""
    files, borrowed = study.result_files(OUTDIR, study.DERIVATIVES / "outcomes" / "decoding")
    if NATIVE_OUTDIR != OUTDIR:
        native, more = study.result_files(NATIVE_OUTDIR, study.NATIVE_DERIVATIVES / "outcomes" / "decoding")
        native = [file for file in native if file.stem.split("_", 2)[2] in VARIANT_FREE]
        files += native
        borrowed += sum(file.parent != NATIVE_OUTDIR for file in native) if more else 0
    if borrowed:
        print(f"{borrowed} result files are those of the earlier run in {study.ROOT} (not computed again yet)")
    # the post hoc arm of December 17, 2026 has its own tables (run_nativeica.py)
    files = [file for file in files if file.stem.split("_", 2)[2] not in NATIVE_POSTHOC]
    reports = [json.loads(file.read_text()) for file in files]
    outdir = study.TABLES
    outdir.mkdir(parents=True, exist_ok=True)
    collect_seeds(reports)
    # the tables below hold the planned analysis: the seed of Kessler et al. alone
    reports = [report for report in reports if report.get("seed", decoding.EEGNET_SEED) == decoding.EEGNET_SEED]
    rows, courses = [], []
    for report in reports:
        classes = study.EXPERIMENTS[report["experiment"]]["classes"]
        row = {key: report[key] for key in ("subject", "experiment", "pipeline", "version", "decoded")}
        row["n_first_class"] = report["n_trials"].get(classes[0], 0)
        row["n_second_class"] = report["n_trials"].get(classes[1], 0)
        row["reason"] = report.get("reason", "")
        if report["decoded"]:
            row.update(
                eegnet_balanced_accuracy=report["eegnet_balanced_accuracy"],
                sliding_mean_after_baseline=report["sliding_mean_after_baseline"],
                removed_nothing=report["removed_nothing"],
                folds_eegnet=report["folds_eegnet"],
                folds_sliding=report["folds_sliding"],
                n_folds_eegnet=report["n_folds_eegnet"],
                n_folds_sliding=report["n_folds_sliding"],
                seconds=report["seconds"],
                **{f"eegnet_fold_{index + 1}": score for index, score in enumerate(report["eegnet_folds"])},
            )
            courses.append(
                {key: report[key] for key in ("subject", "experiment", "pipeline", "version")}
                | {f"{time_point:.4f}": value for time_point, value in zip(report["times"], report["sliding_timecourse"])}
            )
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(outdir / "decoding_scores.csv", index=False, float_format="%.6g")
    for experiment, part in pd.DataFrame(courses).groupby("experiment"):
        part = part.dropna(axis=1, how="all")
        part[["subject", "experiment", "pipeline", "version", *study.time_columns(part)]].to_csv(outdir / f"decoding_timecourses_{experiment}.csv", index=False, float_format="%.5g")
    # versions that share a trial list must share their folds
    shared = table[table["decoded"] & (table["version"] != "ica_native")]
    mixed = shared.groupby(["subject", "experiment", "pipeline"])[["folds_eegnet", "folds_sliding"]].nunique().max(axis=1)
    print(f"{len(table)} result files, {int(table['decoded'].sum())} decoded, {int((~table['decoded']).sum())} left out")
    print(f"cases whose versions do not share their folds: {int((mixed > 1).sum())}")
    failed = sorted(OUTDIR.glob("*.failed.txt"))
    print(f"failure files: {len(failed)}")
    for file in failed:
        print(f"  {file.name}: {file.read_text().strip()}")
    print("COLLECT_DECODING_DONE")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--only", nargs=3, metavar=("SUBJECT", "EXPERIMENT", "VERSION"))
    parser.add_argument("--versions", nargs="+", default=CONTROLLED + NATIVE)
    parser.add_argument("--experiments", nargs="+", default=list(study.EXPERIMENTS))
    parser.add_argument("--seed", type=int, default=decoding.EEGNET_SEED, choices=decoding.EEGNET_SEEDS)
    parser.add_argument("--subjects", nargs="+", default=SUBJECTS)
    parser.add_argument("--collect", action="store_true")
    arguments = parser.parse_args()
    if arguments.collect:
        collect()
        return
    if arguments.only:
        outcome = run_task(*arguments.only, force=True, seed=arguments.seed)
        print(outcome)
        if outcome.startswith("failed:"):
            raise SystemExit(1)
        print(result_file(*arguments.only, seed=arguments.seed).read_text()[:600])
        return
    if arguments.seed != decoding.EEGNET_SEED and set(arguments.versions) - {"ica", "gedai"}:
        parser.error("another seed than the planned one is declared for the two arms only: --versions ica gedai")
    tasks = [(subject, experiment, version) for subject in arguments.subjects for experiment in arguments.experiments for version in arguments.versions]
    outcomes = Parallel(n_jobs=arguments.jobs, verbose=5)(delayed(run_task)(*task, seed=arguments.seed) for task in tasks)
    for outcome in sorted(set(outcomes)):
        print(f"{outcomes.count(outcome)} tasks: {outcome}")
    if any(outcome.startswith("failed:") for outcome in outcomes):
        raise SystemExit(1)
    print("RUN_DECODING_DONE")


if __name__ == "__main__":
    main()
