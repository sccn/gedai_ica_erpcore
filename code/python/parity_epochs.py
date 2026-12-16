"""Parity of the epochs cut with EEGPrep against those of the code of December 2, 2026.

Criterion fixed in docs/decisions.md (December 11, 2026, point 1) before this ran: the
same trials in every file, and epochs equal bit for bit (if they are not, the largest
difference is reported and must stay below 1e-12 of the signal).

For every participant, experiment and version, the epochs are cut again from the
cleaned recording with the code of the tag paper-2026-12-02 (its study.py, given by
--old), and compared with the epochs file that export_epochs.py wrote with EEGPrep:
trial counts, events (sample and class number of every trial), class numbers, time
axis, channel names and data.

Run on the compute server with the Python of software/envs/m4d (the earlier code needs its
libraries), from code/python, after export_epochs.py:
    git -C ../.. archive paper-2026-12-02 code/python | tar -x -C /some/folder
    python parity_epochs.py --old /some/folder/code/python --jobs 24
    GEDAI_VARIANT=noreference python parity_epochs.py --old /some/folder/code/python --jobs 24

Output: results/qc<variant>/parity_eegprep_epochs.csv, one row per file.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import export_epochs
import study

MIN_TRIALS_PER_CLASS = export_epochs.MIN_TRIALS_PER_CLASS


def earlier_study(folder: str):
    """The study module of the earlier code, loaded next to the present one."""
    specification = importlib.util.spec_from_file_location("study_earlier", Path(folder) / "study.py")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def compare_group(old_folder: str, subject: str, experiment: str, group: str) -> list[dict]:
    """One row per version of one participant, experiment and group."""
    old = earlier_study(old_folder)
    task = study.EXPERIMENTS[experiment]["task"]
    versions = export_epochs.versions_of(experiment, group)
    if group == "native" and study.VARIANT != "written":
        return []
    if not old.clean_file(subject, task, versions[0]).exists():
        return []
    rows = []
    try:
        reference_raw = old.load_clean(subject, task, versions[0])
        starts = old.segment_starts(reference_raw)
        counts = old.trial_counts(reference_raw, experiment, subject, starts)
        enough = min(counts.values()) >= MIN_TRIALS_PER_CLASS
        for version in versions:
            row = {"subject": subject, "experiment": experiment, "version": version, "enough_trials": enough}
            new, new_counts = study.load_epochs(subject, experiment, version)
            row["same_counts"] = new_counts == counts
            if enough:
                raw = reference_raw if version == versions[0] else old.load_clean(subject, task, version)
                epochs = old.make_epochs(raw, experiment, subject, starts)
                data = epochs.get_data(copy=False)
                row.update(
                    n_trials=len(epochs),
                    same_events=bool(np.array_equal(epochs.events, new.events)),
                    same_classes=dict(epochs.event_id) == new.event_id,
                    same_times=bool(np.array_equal(epochs.times, new.times)),
                    same_channels=list(epochs.ch_names) == new.ch_names,
                    same_shape=data.shape == new.data.shape,
                )
                if row["same_shape"]:
                    row["identical_data"] = bool(np.array_equal(data, new.data))
                    row["largest_difference_V"] = float(np.abs(data - new.data).max())
                    row["largest_difference_over_sd"] = row["largest_difference_V"] / float(data.std())
            else:
                row["no_epochs_in_file"] = new is None
            rows.append(row)
    except Exception as error:  # reported with the case, the batch goes on
        rows.append({"subject": subject, "experiment": experiment, "version": group, "error": f"{type(error).__name__}: {error}"})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", required=True, help="folder code/python of the tag paper-2026-12-02")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--subjects", nargs="+", default=export_epochs.SUBJECTS)
    parser.add_argument("--experiments", nargs="+", default=list(study.EXPERIMENTS))
    arguments = parser.parse_args()
    tasks = [(subject, experiment, group) for subject in arguments.subjects for experiment in arguments.experiments for group in export_epochs.GROUPS]
    parts = Parallel(n_jobs=arguments.jobs)(delayed(compare_group)(arguments.old, *task) for task in tasks)
    table = pd.DataFrame([row for part in parts for row in part])
    study.QC.mkdir(parents=True, exist_ok=True)
    table.to_csv(study.QC / "parity_eegprep_epochs.csv", index=False, float_format="%.6g")
    cut = table[table["enough_trials"] == True] if "enough_trials" in table else table.iloc[:0]  # noqa: E712
    print(f"variant {study.VARIANT}: {len(table)} files compared, {len(cut)} with epochs, {int(cut['n_trials'].sum()) if len(cut) else 0} epochs")
    if "error" in table:
        print(f"errors: {int(table['error'].notna().sum())}")
        for message in table["error"].dropna():
            print("  " + message)
    for column in ("same_counts", "same_events", "same_classes", "same_times", "same_channels", "same_shape", "identical_data"):
        if column in table:
            part = table[column].dropna()
            print(f"{column}: {int(part.astype(bool).sum())} of {len(part)}")
    if "largest_difference_over_sd" in table:
        print(f"largest difference: {table['largest_difference_V'].max():.3g} V, {table['largest_difference_over_sd'].max():.3g} of the standard deviation of the epochs")
    print("PARITY_EPOCHS_DONE")


if __name__ == "__main__":
    main()
