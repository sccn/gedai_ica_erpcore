"""Post hoc arm: ICA and ICLabel without any rejection of data.

Asked by the senior author on December 17, 2026 and declared in docs/decisions.md (entry of that
date) before any of its outcomes was computed, after every other outcome of the study
was known. The version `nativeica` is the filtered-only data (`nativeinput`: 256 Hz,
0.5 Hz high-pass, 30 channels, average reference, no clean_rawdata, all trials) after
arm A (Picard ICA, ICLabel, Muscle or Eye at 0.90 or more removed), written by
code/matlab/run_native_ica.m. It is compared with the native GEDAI pipeline
(`nativegedai`), which starts from the same recording and keeps the same trials, and
each of the two with the filtered-only data.

This script writes new tables only. It reads the tables of the study and never writes
them: results/tables/decoding_scores.csv, erp_measures.csv, artifact_measures.csv and
the time courses and waves stay as they are.

Steps, on the compute server, from code/python (GEDAI_VARIANT must be "written", the default):
    python run_nativeica.py --qc                    any environment
        results/qc/recordings_nativeica.csv, one row per recording
    python run_nativeica.py --artifacts --jobs 16   environment of EEGPrep (reads recordings)
        results/tables/nativeica_artifact_measures.csv
    python run_nativeica.py --erp --jobs 16         environment of Kessler et al. (m4d), as below
        results/tables/nativeica_erp_measures.csv, nativeica_erp_waves_<experiment>.csv
    python run_nativeica.py --collect               after run_decoding.py --versions nativeica removed_nativeica
        results/tables/nativeica_decoding_scores.csv, nativeica_decoding_timecourses_<experiment>.csv
    python run_nativeica.py --stats --jobs 8
        results/tables/nativeica_stats_paired.csv, nativeica_stats_across.csv,
        nativeica_stats_timecourse.csv, nativeica_stats_morphology.csv,
        nativeica_participants.csv (the values of each participant behind the rows)
    python run_nativeica.py --pilot sub-001 P3      environment of EEGPrep
        the checks of one recording and experiment before the batch; nothing written
    python run_nativeica.py --artifacts --erp --stats --parity --jobs 16
        the checks below on the versions of the study only; nothing written. It needs
        no file of the new arm (--artifacts in the environment of EEGPrep).

The artifact and ERP steps compute the rows of `nativegedai` again with the same code
and count those that differ from the tables of the study, to the printed digit: the
count must be 0, which shows that the new rows are computed as the earlier ones
(same samples, same blinks, same bootstrap draws over trials).

Statistics: the functions of group_stats.py and the margin rule of paired_revision.py.
Direction as in the study: GEDAI minus ICA + ICLabel, here nativegedai minus nativeica.
"""

from __future__ import annotations

import argparse
import io
import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import measures
import study

TASKS = ["flankers", "MMN", "N170", "N2pc", "N400", "P3"]
SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
TABLES = study.TABLES
MIN_TRIALS_PER_CLASS = 10  # docs/parameters.md section 8.4 (decoding.MIN_TRIALS_PER_CLASS)
ICA, GEDAI, FILTERED = "nativeica", "nativegedai", "nativeinput"
FORMAT = "%.6g"
# tolerances of the checks, as shares of the RMS of the recording: far above the rounding
# of single precision, far below any real difference (another filter, component or sample).
# The input computed again differs from the saved file by about 1e-4 of the RMS (measured on
# the 240 recordings), so the first tolerance of 1e-4 was replaced by 1e-2, and the ICA runs
# on the saved file itself (docs/decisions.md, December 17, 2026, point 10).
INPUT_TOLERANCE = 1e-2  # as in run_native_ica.m, which stops above it
REMOVAL_TOLERANCE = 1e-3


def printed(frame: pd.DataFrame) -> pd.DataFrame:
    """The table as it reads once written with the format of the study's tables."""
    return pd.read_csv(io.StringIO(frame.to_csv(index=False, float_format=FORMAT)))


def rows_not_found(new: pd.DataFrame, existing: pd.DataFrame) -> int:
    """Number of rows of `new` that are not in `existing`, to the printed digit."""
    columns = list(existing.columns)

    def lines(frame: pd.DataFrame) -> set[str]:
        return set(printed(frame[columns]).to_csv(index=False, header=False, float_format=FORMAT).splitlines())

    return len(lines(new) - lines(existing))


# ------------------------------------------------------------------ quality table


def qc_table() -> None:
    """One row per recording from the files of run_native_ica.m."""
    rows, missing = [], []
    for subject in SUBJECTS:
        for task in TASKS:
            folder = study.NATIVE_DERIVATIVES / subject
            base = f"{subject}_task-{task}_desc-nativeica"
            if not (folder / f"{base}_qc.json").exists() or not (folder / f"{base}_eeg.set").exists():
                missing.append(f"{subject} {task}")
                continue
            qc = json.loads((folder / f"{base}_qc.json").read_text())
            ica = qc["ica"]
            rows.append(
                {
                    "subject": subject,
                    "task": task,
                    "started": qc["started"],
                    "seconds_all": qc["seconds_all"],
                    "threads": qc["threads"],
                    "duration_s": qc["common"]["duration_s"],
                    "n_events_kept": qc["common"]["n_events_kept"],
                    "input_max_abs_diff_with_saved_uV": qc["input_max_abs_diff_with_saved_uV"],
                    "input_rms_uV": qc["input_rms_uV"],
                    "input_is_saved_file": bool(qc.get("input_is_saved_file", False)),
                    "rank": qc["rank"],
                    "rank_capped": bool(qc.get("rank_capped", False)),
                    "rank_eig": qc["rank_eig"],
                    "rank_svd": qc["rank_svd"],
                    "n_components": ica["n_components"],
                    "picard_iterations": ica["picard_iterations"],
                    "picard_gradient_norm": ica["picard_gradient_norm"],
                    "picard_reached_limit": bool(ica["picard_reached_limit"]),
                    "iclabel_compiled": bool(ica["iclabel_compiled"]),
                    "n_removed": ica["n_removed"],
                    "n_removed_eye": ica["n_removed_eye"],
                    "n_removed_muscle": ica["n_removed_muscle"],
                    "n_flag_rules_differ": ica["n_flag_rules_differ"],
                    "removal_max_abs_error_uV": ica["removal_max_abs_error_uV"],
                    "signal_removed": ica["signal_removed"],
                    "seconds_ica": ica["seconds_ica"],
                    "seconds_iclabel": ica["seconds_iclabel"],
                    "seconds_removal": ica["seconds_removal"],
                    "seconds_total": ica["seconds_total"],
                }
            )
    failures = sorted((study.ROOT / "logs" / "failed").glob("*_nativeica.txt"))
    table = pd.DataFrame(rows)
    study.QC.mkdir(parents=True, exist_ok=True)
    table.to_csv(study.QC / "recordings_nativeica.csv", index=False, float_format=FORMAT)
    print(f"{len(table)} of {len(SUBJECTS) * len(TASKS)} recordings with a quality file, {len(missing)} missing")
    for name in missing[:20]:
        print("  missing: " + name)
    print(f"failure files of the batch: {len(failures)}")
    for file in failures:
        print(f"  {file.name}: {file.read_text().strip().splitlines()[0] if file.read_text().strip() else ''}")
    if len(table):
        print(f"rank: {table['rank'].value_counts().sort_index().to_dict()}")
        print(f"recordings in which a 30th eigenvalue of rounding was counted and the rank set to 29: {int(table['rank_capped'].sum())}")
        print(f"largest difference between the input and the saved filtered-only file: {table['input_max_abs_diff_with_saved_uV'].max():g} microvolts")
        share = table["input_max_abs_diff_with_saved_uV"] / table["input_rms_uV"]
        print(f"the same difference as a share of the RMS of the recording: median {share.median():.2g}, largest {share.max():.2g} (the recording stops above {INPUT_TOLERANCE:g})")
        print(f"recordings in which the ICA ran on the saved filtered-only file: {int(table['input_is_saved_file'].sum())}")
        print(f"largest difference between what was removed and the flagged components: {table['removal_max_abs_error_uV'].max():g} microvolts")
        print(f"components removed: {int(table['n_removed'].sum())} of {int(table['n_components'].sum())} ({int(table['n_removed_eye'].sum())} eye, {int(table['n_removed_muscle'].sum())} muscle), none in {int((table['n_removed'] == 0).sum())} recordings, median {table['n_removed'].median():g} per recording")
        print(f"Picard stopped at its limit of iterations in {int(table['picard_reached_limit'].sum())} recordings, the two flag rules differ for {int(table['n_flag_rules_differ'].sum())} components")
        print(f"share of the signal removed: median {table['signal_removed'].median():.4f}, time of the cleaning step: median {table['seconds_total'].median():.1f} s")
    print("NATIVEICA_QC_DONE")


# ------------------------------------------------------------------ pilot


def pilot(subject: str, experiment: str) -> None:
    """Checks of one recording and one experiment before the batch (the pilot asked
    by the instructions). Stops with a non-zero status when one fails."""
    task = study.EXPERIMENTS[experiment]["task"]
    qc = json.loads((study.NATIVE_DERIVATIVES / subject / f"{subject}_task-{task}_desc-nativeica_qc.json").read_text())
    ica = qc["ica"]
    failures = []

    def check(passed: bool, text: str) -> None:
        print(("  passed: " if passed else "  FAILED: ") + text)
        if not passed:
            failures.append(text)

    print(f"pilot {subject} {task} ({experiment})")
    print(f"  rank {qc['rank']} (eigenvalues {qc['rank_eig']}, rank() {qc['rank_svd']}), {ica['n_components']} components, Picard {ica['picard_iterations']} iterations, gradient norm {ica['picard_gradient_norm']:g}")
    print(f"  removed: {ica['n_removed']} components ({ica['n_removed_eye']} eye, {ica['n_removed_muscle']} muscle), share of the signal removed {ica['signal_removed']:.4f}, cleaning {ica['seconds_total']:.1f} s, ICLabel compiled: {ica['iclabel_compiled']}")
    rms = qc["input_rms_uV"]
    check(qc["input_max_abs_diff_with_saved_uV"] <= INPUT_TOLERANCE * rms, f"input computed again equal to the saved filtered-only file within rounding (largest difference {qc['input_max_abs_diff_with_saved_uV']:g} microvolts, RMS {rms:.3g})")
    check(qc.get("input_is_saved_file") is True, "the ICA ran on the data of the saved filtered-only file")
    check(ica["removal_max_abs_error_uV"] <= REMOVAL_TOLERANCE * rms, f"what was removed is the back-projection of the flagged components (largest difference {ica['removal_max_abs_error_uV']:g} microvolts)")
    check(ica["n_components"] == qc["rank"] and not ica["picard_reached_limit"], "as many components as the rank, and Picard stopped before its limit of iterations")
    before = study.load_clean(subject, task, FILTERED)
    after = study.load_clean(subject, task, ICA)
    gedai = study.load_clean(subject, task, GEDAI)
    check(after.n_times == before.n_times == gedai.n_times and after.ch_names == before.ch_names == gedai.ch_names, f"same samples and channels as the filtered-only data and the native GEDAI pipeline ({after.n_times} samples, {len(after.ch_names)} channels)")
    check(np.array_equal(after.latency, before.latency) and after.types == before.types, f"same events ({len(after.types)})")
    difference = float(np.abs(after.get_data() - before.get_data()).max())
    check((difference > 0) == (ica["n_removed"] > 0), f"the data change if and only if a component was removed (largest change {difference:g} in the units of the reader)")
    check(float(np.abs(after.get_data().mean(axis=0)).max()) <= 1e-3 * float(after.get_data().std()), "average reference of the 30 channels")
    epochs, counts = study.load_epochs(subject, experiment, ICA)
    for other in (FILTERED, GEDAI):
        reference, reference_counts = study.load_epochs(subject, experiment, other)
        same = counts == reference_counts and (epochs is None) == (reference is None)
        if same and epochs is not None:
            same = np.array_equal(epochs.events, reference.events) and epochs.event_id == reference.event_id and epochs.data.shape == reference.data.shape and np.array_equal(epochs.times, reference.times) and epochs.ch_names == reference.ch_names
        check(same, f"epochs: trials, classes, channels and time points equal to those of {other} ({counts})")
    if failures:
        print(f"NATIVEICA_PILOT_FAILED {len(failures)} checks")
        raise SystemExit(1)
    print("NATIVEICA_PILOT_PASSED")


# ------------------------------------------------------------------ artifact measures


def artifact_recording(subject: str, task: str, versions: tuple[str, ...]) -> tuple[list[dict], str]:
    """Rows of one recording: the native GEDAI pipeline again, and the new arm, each
    against the filtered-only data, on the same samples (run_artifacts.py)."""
    try:
        before = study.load_clean(subject, task, FILTERED)
        eog = study.load_clean(subject, task, "nativeeog")
        starts = study.segment_starts(before)
        if eog.n_times != before.n_times:
            raise RuntimeError("the EOG channels and the EEG do not have the same samples")
        rows = []
        for version in versions:
            after = study.load_clean(subject, task, version)
            if after.n_times != before.n_times or after.ch_names != before.ch_names:
                raise RuntimeError(f"{version}: samples or channels differ from the input of the cleaning step")
            values = measures.artifact_measures(after.get_data(), before.get_data(), eog.get_data(), before.ch_names, eog.ch_names, before.sfreq, starts)
            rows.append({"subject": subject, "task": task, "pipeline": "native", "version": version, "n_samples": int(before.n_times), **values})
        return rows, ""
    except Exception as error:  # the failure is reported with the recording, the batch goes on
        return [], f"{subject} {task}: {type(error).__name__}: {error}"


def artifacts(jobs: int, parity: bool) -> None:
    versions = (GEDAI,) if parity else (GEDAI, ICA)
    results = Parallel(n_jobs=jobs)(delayed(artifact_recording)(subject, task, versions) for subject in SUBJECTS for task in TASKS)
    table = pd.DataFrame([row for part, _ in results for row in part])
    failures = [message for _, message in results if message]
    existing = pd.read_csv(TABLES / "artifact_measures.csv")
    again = table[table["version"] == GEDAI]
    if not parity:
        new = table[table["version"] == ICA]
        new.to_csv(TABLES / "nativeica_artifact_measures.csv", index=False, float_format=FORMAT)
        print(f"{len(new)} rows of {ICA}, blink measure not defined in {int(np.isnan(new['blink_ratio']).sum())}")
    print(f"rows of {GEDAI} computed again: {len(again)}, of which not found in artifact_measures.csv: {rows_not_found(again, existing)}")
    print(f"failures: {len(failures)}")
    for message in failures:
        print("  " + message)
    if failures:
        raise RuntimeError("Incomplete artifact measurements")
    print("NATIVEICA_ARTIFACTS_DONE")


# ------------------------------------------------------------------ ERP measure


def erp_case(subject: str, experiment: str, versions: tuple[str, ...]) -> tuple[list[dict], list[dict], str]:
    """Rows of the measure table and of the wave table for one participant and
    experiment, as run_erp.py computes them for the native versions (same bootstrap
    draws over trials: same seed and same trial counts)."""
    try:
        spec = study.EXPERIMENTS[experiment]
        if ICA in versions and not study.epochs_file(subject, experiment, ICA).exists():
            return [], [], f"{subject} {experiment}: no epochs file of {ICA}"
        reference, counts = study.load_epochs(subject, experiment, FILTERED)
        base = {"subject": subject, "experiment": experiment, "pipeline": "native", "n_first_class": counts[spec["classes"][0]], "n_second_class": counts[spec["classes"][1]]}
        if min(counts.values()) < MIN_TRIALS_PER_CLASS:
            return [{**base, "version": version, "enough_trials": False} for version in versions], [], ""
        labels = study.labels_of(reference)
        class_of = study.class_of_label(reference)
        seed = [study.SEED, int(subject[4:]), list(study.EXPERIMENTS).index(experiment), 1]  # 1: the native versions in run_erp.py
        draws = measures.bootstrap_draws(counts, seed)
        rows, waves = [], []
        for version in versions:
            epochs = reference if version == FILTERED else study.load_epochs(subject, experiment, version)[0]
            if not np.array_equal(epochs.events, reference.events):
                raise RuntimeError(f"{version}: the trials differ from those of {FILTERED}")
            data = epochs.get_data(copy=True)
            scores = measures.trial_scores(data, labels, reference.times, reference.ch_names, spec, class_of)
            amplitude, sme = measures.erp_amplitude_and_sme(scores, spec, draws)
            rows.append({**base, "version": version, "enough_trials": True, "amplitude_uV": amplitude, "sme_uV": sme, "amplitude_over_sme": amplitude / sme})
            if version == ICA:
                wave = measures.difference_wave(data, labels, reference.ch_names, spec, class_of)
                waves.append({"subject": subject, "experiment": experiment, "pipeline": "native", "version": version, **{f"{time:.4f}": value for time, value in zip(reference.times, wave)}})
        return rows, waves, ""
    except Exception as error:  # the failure is reported with the case, the batch goes on
        return [], [], f"{subject} {experiment}: {type(error).__name__}: {error}"


def erp(jobs: int, parity: bool) -> None:
    versions = (FILTERED, GEDAI) if parity else (FILTERED, GEDAI, ICA)
    results = Parallel(n_jobs=jobs)(delayed(erp_case)(subject, experiment, versions) for subject in SUBJECTS for experiment in study.EXPERIMENTS)
    table = pd.DataFrame([row for part, _, _ in results for row in part])
    waves = pd.DataFrame([row for _, part, _ in results for row in part])
    failures = [message for _, _, message in results if message]
    existing = pd.read_csv(TABLES / "erp_measures.csv")
    again = table[table["version"].isin([FILTERED, GEDAI])]
    if not parity:
        new = table[table["version"] == ICA]
        new.to_csv(TABLES / "nativeica_erp_measures.csv", index=False, float_format=FORMAT)
        for experiment, part in waves.groupby("experiment"):
            part = part.dropna(axis=1, how="all")
            part[["subject", "experiment", "pipeline", "version", *study.time_columns(part)]].to_csv(TABLES / f"nativeica_erp_waves_{experiment}.csv", index=False, float_format="%.5g")
        print(f"{len(new)} rows of {ICA}, left out for fewer than {MIN_TRIALS_PER_CLASS} trials in a class: {int((~new['enough_trials'].astype(bool)).sum())}")
    print(f"rows of {FILTERED} and {GEDAI} computed again: {len(again)}, of which not found in erp_measures.csv: {rows_not_found(again, existing)}")
    print(f"failures: {len(failures)}")
    for message in failures:
        print("  " + message)
    if failures:
        raise RuntimeError("Incomplete ERP measurements")
    print("NATIVEICA_ERP_DONE")


# ------------------------------------------------------------------ decoding tables


def collect(stage: str = "control") -> None:
    """Tables of the result files of nativeica and removed_nativeica, with the columns
    of decoding_scores.csv (run_decoding.py --collect leaves these files out)."""
    from run_decoding import NATIVE_POSTHOC, result_file

    # Never mix a partially completed control into the first publication.
    versions = [ICA] if stage == "main" else NATIVE_POSTHOC
    rows, courses = [], []
    for subject in SUBJECTS:
        for experiment in study.EXPERIMENTS:
            for version in versions:
                file = result_file(subject, experiment, version)
                failed = result_file(subject, experiment, version, failed=True)
                if failed.exists():
                    raise RuntimeError(f"{failed}: {failed.read_text().strip()}")
                report = json.loads(file.read_text())
                if (report["subject"], report["experiment"], report["version"]) != (subject, experiment, version):
                    raise ValueError(f"Wrong result in {file}")
                classes = study.EXPERIMENTS[experiment]["classes"]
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
    print(f"{len(table)} result files, {int(table['decoded'].sum())} decoded, {int((~table['decoded']).sum())} left out")
    # the new versions must share the trials and the folds of the native GEDAI pipeline
    existing = pd.read_csv(TABLES / "decoding_scores.csv")
    reference = existing[existing["version"] == GEDAI].set_index(["subject", "experiment"])
    different = 0
    for _, row in table.iterrows():
        other = reference.loc[(row["subject"], row["experiment"])]
        same = bool(other["decoded"]) == bool(row["decoded"]) and other["n_first_class"] == row["n_first_class"] and other["n_second_class"] == row["n_second_class"]
        if same and row["decoded"]:
            same = other["folds_eegnet"] == row["folds_eegnet"] and other["folds_sliding"] == row["folds_sliding"]
        different += not same
    print(f"cases whose trials or folds differ from those of {GEDAI}: {different}")
    if different:
        raise ValueError("Inconsistent trials or folds")
    table.to_csv(TABLES / "nativeica_decoding_scores.csv", index=False, float_format=FORMAT)
    for experiment, part in pd.DataFrame(courses).groupby("experiment"):
        part = part.dropna(axis=1, how="all")
        part[["subject", "experiment", "pipeline", "version", *study.time_columns(part)]].to_csv(TABLES / f"nativeica_decoding_timecourses_{experiment}.csv", index=False, float_format="%.5g")
    print("NATIVEICA_COLLECT_DONE")


# ------------------------------------------------------------------ statistics


def morphology(experiments: list[str], pairs: list[tuple[str, str, str]]) -> list[dict]:
    """Grand-average difference waves of two versions over the whole epoch, as
    group_stats.morphology_rows, with the waves of the new arm added."""
    rows = []
    for experiment in experiments:
        files = [TABLES / f"erp_waves_{experiment}.csv", TABLES / f"nativeica_erp_waves_{experiment}.csv"]
        if not all(file.exists() for file in files):
            continue
        table = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)
        times = study.time_columns(table)
        for comparison, version_a, version_b in pairs:
            a = table[table["version"] == version_a].set_index("subject")[times]
            b = table[table["version"] == version_b].set_index("subject")[times]
            subjects = sorted(set(a.index) & set(b.index))
            if len(subjects) < 3:
                continue
            grand_a, grand_b = a.loc[subjects].mean().to_numpy(float), b.loc[subjects].mean().to_numpy(float)
            rows.append(
                {
                    "comparison": comparison,
                    "experiment": experiment,
                    "version_a": version_a,
                    "version_b": version_b,
                    "n": len(subjects),
                    "correlation": float(np.corrcoef(grand_a, grand_b)[0, 1]),
                    "rms_difference_uV": float(np.sqrt(np.mean((grand_b - grand_a) ** 2))),
                    "rms_a_uV": float(np.sqrt(np.mean(grand_a**2))),
                    "rms_b_uV": float(np.sqrt(np.mean(grand_b**2))),
                }
            )
    return rows


def with_new_arm(name: str, parity: bool) -> pd.DataFrame:
    """A table of the study with the rows of the new arm added (not for --parity)."""
    table = pd.read_csv(TABLES / name)
    return table if parity else pd.concat([table, pd.read_csv(TABLES / f"nativeica_{name}")], ignore_index=True)


def statistics(jobs: int, skip_timecourses: bool, parity: bool, stage: str = "control") -> None:
    from group_stats import NEGATIVE_COMPONENTS, TASK_OF, mixed_model, paired_row, paired_values, timecourse_row
    from paired_revision import CHANCE, MARGIN_SHARE, holm, verdict

    experiments = list(study.EXPERIMENTS)
    tasks = list(dict.fromkeys(TASK_OF.values()))
    decoding_table = with_new_arm("decoding_scores.csv", parity)
    decoding_table = decoding_table[decoding_table["decoded"].astype(bool)]
    erp_table = with_new_arm("erp_measures.csv", parity)
    erp_table = erp_table[erp_table["enough_trials"].astype(bool)].copy()
    sign = np.where(erp_table["experiment"].isin(NEGATIVE_COMPONENTS), -1.0, 1.0)
    erp_table["effect_over_sme"] = sign * erp_table["amplitude_over_sme"]
    erp_table["effect_uV"] = sign * erp_table["amplitude_uV"]
    artifact_table = with_new_arm("artifact_measures.csv", parity)

    # name of the comparison, version A, version B: the difference is B minus A
    methods = [("norejection", ICA, GEDAI)]  # GEDAI minus ICA + ICLabel, neither with rejection of data
    filtered = [("icanorejection_filtered", FILTERED, ICA), ("gedainative_filtered", FILTERED, GEDAI)]
    removed = [("norejection", f"removed_{ICA}", f"removed_{GEDAI}")] if stage == "control" else []
    eligible = erp_table[erp_table.version == FILTERED]
    expected = {e: set(eligible.loc[eligible.experiment == e, "subject"]) for e in experiments}
    # outcome, family, table, key column, groups, value column, comparisons, margin rule
    outcomes = [
        ("EEGNet balanced accuracy", "decoding", decoding_table, "experiment", experiments, "eegnet_balanced_accuracy", methods + filtered, True),
        ("time-resolved accuracy after the baseline", "decoding", decoding_table, "experiment", experiments, "sliding_mean_after_baseline", methods + filtered, True),
        ("ERP effect over its measurement error", "ERP", erp_table, "experiment", experiments, "effect_over_sme", methods + filtered, False),
        ("ERP effect (microvolts)", "ERP", erp_table, "experiment", experiments, "effect_uV", methods + filtered, False),
        ("ERP measurement error (microvolts)", "ERP", erp_table, "experiment", experiments, "sme_uV", methods, False),
        ("residual blink ratio", "artifacts", artifact_table, "task", tasks, "blink_ratio", methods, False),
        ("residual high-frequency power (dB)", "artifacts", artifact_table, "task", tasks, "hf_db_re_before", methods, False),
        ("residual horizontal eye movement ratio", "artifacts", artifact_table, "task", tasks, "heog_r2_ratio", methods, False),
        ("signal removed", "artifacts", artifact_table, "task", tasks, "signal_removed", methods, False),
        ("signal removed, median over channels", "artifacts", artifact_table, "task", tasks, "signal_removed_median_channel", methods, False),
        ("blink amplitude after cleaning (microvolts)", "artifacts", artifact_table, "task", tasks, "blink_uV_after", methods, False),
        ("high-frequency power after cleaning (dB)", "artifacts", artifact_table, "task", tasks, "hf_power_db_after", methods, False),
        ("line noise at 60 Hz after cleaning (dB)", "artifacts", artifact_table, "task", tasks, "line_db_after", methods, False),
        ("EEGNet accuracy from the removed signal", "control", decoding_table, "experiment", experiments, "eegnet_balanced_accuracy", removed, False),
        ("time-resolved accuracy from the removed signal", "control", decoding_table, "experiment", experiments, "sliding_mean_after_baseline", removed, False),
    ]
    paired, across, participants = [], [], []
    for outcome, family, table, key, groups, column, comparisons, with_margin in outcomes:
        for comparison, version_a, version_b in comparisons:
            block, long = [], []
            for group in groups:
                a, b, subjects = paired_values(table, key, group, column, version_a, version_b)
                if not parity and family in ("decoding", "control") and set(subjects) != expected[group]:
                    raise ValueError(f"Incomplete pairs for {group} {outcome} {comparison}: {set(subjects) ^ expected[group]}")
                if len(subjects) < 3:
                    continue
                row = {"outcome": outcome, "family": family, "comparison": comparison, "group": group, "version_a": version_a, "version_b": version_b, **paired_row(a, b)}
                if with_margin and comparison == "norejection":
                    row["margin"] = MARGIN_SHARE * (np.concatenate([a, b]).mean() - CHANCE)
                    row["verdict"] = verdict(row["ci_low"], row["ci_high"], row["margin"])
                block.append(row)
                long.extend({"subject": subject, key: group, "difference": value} for subject, value in zip(subjects, b - a))
                participants.extend({"outcome": outcome, "comparison": comparison, "group": group, "subject": subject, "version_a": version_a, "version_b": version_b, "value_a": x, "value_b": y} for subject, x, y in zip(subjects, a, b))
            if not block:
                continue
            for name, source in (("p_holm", "p_t"), ("p_wilcoxon_holm", "p_wilcoxon")):
                for row, value in zip(block, holm([row[source] for row in block])):
                    row[name] = value
            paired.extend(block)
            if len(block) > 1:
                fit = mixed_model(pd.DataFrame(long), key, verify_fit=True)
                across.append({"outcome": outcome, "family": family, "comparison": comparison, "version_a": version_a, "version_b": version_b, "n_groups_b_higher": sum(row["mean_difference"] > 0 for row in block), "n_groups": len(block), **fit})
    paired = pd.DataFrame(paired)
    across = pd.DataFrame(across)
    if not parity:
        paired.to_csv(TABLES / "nativeica_stats_paired.csv", index=False, float_format=FORMAT)
        across.to_csv(TABLES / "nativeica_stats_across.csv", index=False, float_format=FORMAT)
        pd.DataFrame(participants).to_csv(TABLES / "nativeica_participants.csv", index=False, float_format=FORMAT)
        pairs = [("norejection", ICA, GEDAI), ("icanorejection_filtered", FILTERED, ICA), ("gedainative_filtered", FILTERED, GEDAI)]
        shapes = morphology(experiments, pairs)
        pd.DataFrame(shapes).to_csv(TABLES / "nativeica_stats_morphology.csv", index=False, float_format=FORMAT)
        print(f"{len(paired)} paired comparisons, {len(across)} mixed models, {len(shapes)} morphology rows")

    # check: the comparison of the native GEDAI pipeline with the filtered-only data must
    # give the rows of the post hoc table of December 2 again
    earlier = pd.read_csv(TABLES / "stats_posthoc_paired.csv")
    earlier = earlier[earlier["contrast"] == "gedainative"].set_index(["score", "group"])
    names = {"EEGNet balanced accuracy": "eegnet", "time-resolved accuracy after the baseline": "sliding"}
    again = paired[(paired["comparison"] == "gedainative_filtered") & paired["outcome"].isin(names)]
    different = 0
    for _, row in again.iterrows():
        other = earlier.loc[(names[row["outcome"]], row["group"])]
        different += any(f"{float(row[column]):.6g}" != f"{float(other[column]):.6g}" for column in ("n", "mean_difference", "ci_low", "ci_high", "p_t", "p_holm"))
    print(f"rows of the native GEDAI pipeline against the filtered-only data computed again: {len(again)}, of which differ from stats_posthoc_paired.csv: {different}")
    if parity:
        print("NATIVEICA_STATS_PARITY_DONE")
        return

    columns = ["outcome", "comparison", "group", "n", "mean_a", "mean_b", "mean_difference", "ci_low", "ci_high", "p_t", "p_holm", "p_wilcoxon_holm"]
    print(paired[paired["comparison"] == "norejection"][columns].to_string(index=False, float_format=lambda value: f"{value:.4g}"))
    print(across[["outcome", "comparison", "n_groups_b_higher", "n_groups", "mean_difference", "ci_low", "ci_high", "p_mean_difference", "p_experiment"]].to_string(index=False, float_format=lambda value: f"{value:.4g}"))

    if skip_timecourses:
        print("time courses left out")
        print("NATIVEICA_STATS_DONE")
        return
    jobs_list = []
    for experiment in experiments:
        files = [TABLES / f"decoding_timecourses_{experiment}.csv", TABLES / f"nativeica_decoding_timecourses_{experiment}.csv"]
        table = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)
        for version in (ICA, GEDAI):
            subjects = table.loc[table.version == version, "subject"]
            if subjects.duplicated().any() or set(subjects) != expected[experiment]:
                raise ValueError(f"Incomplete time courses for {experiment} {version}")
        jobs_list.append((experiment, "norejection", ICA, GEDAI, table))
    rows = Parallel(n_jobs=jobs)(delayed(timecourse_row)(*job) for job in jobs_list)
    courses = pd.DataFrame([row for row in rows if row is not None])
    courses.to_csv(TABLES / "nativeica_stats_timecourse.csv", index=False, float_format=FORMAT)
    print(f"{len(courses)} time-course analyses")
    if len(courses):
        print(courses.to_string(index=False, float_format=lambda value: f"{value:.4g}"))
    print("NATIVEICA_STATS_DONE")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--qc", action="store_true")
    parser.add_argument("--artifacts", action="store_true")
    parser.add_argument("--erp", action="store_true")
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--stage", choices=("main", "control"), default="control",
                        help="use main for --collect and --stats before decoding the removed signal")
    parser.add_argument("--skip-timecourses", action="store_true")
    parser.add_argument("--pilot", nargs=2, metavar=("SUBJECT", "EXPERIMENT"))
    parser.add_argument("--parity", action="store_true", help="only compute the rows of the study again and compare them; nothing written")
    arguments = parser.parse_args()
    if study.VARIANT != "written":
        parser.error("the arm does not depend on the variant: run it with the pipeline as written (GEDAI_VARIANT unset)")
    TABLES.mkdir(parents=True, exist_ok=True)
    if arguments.pilot:
        pilot(*arguments.pilot)
    if arguments.qc:
        qc_table()
    if arguments.artifacts:
        artifacts(arguments.jobs, arguments.parity)
    if arguments.erp:
        erp(arguments.jobs, arguments.parity)
    if arguments.collect:
        collect(arguments.stage)
    if arguments.stats:
        statistics(arguments.jobs, arguments.skip_timecourses, arguments.parity, arguments.stage)


if __name__ == "__main__":
    main()
