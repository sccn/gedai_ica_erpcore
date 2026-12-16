"""Artifact measures of every recording (docs/parameters.md section 9.3).

For each recording, each cleaned version is measured against its own input, on the
same samples: the two arms of the controlled comparison against the common stream
before the branch, and the native GEDAI pipeline against its filtered input.

The recordings are read with EEGPrep (study.load_clean), so this script runs in the
environment of EEGPrep, like export_epochs.py.

Run on the compute server with the Python of software/envs/eegprep, from code/python:
    python run_artifacts.py --jobs 16          # all recordings, writes the table
    python run_artifacts.py --only sub-001 P3  # one recording, prints its rows

Output: results/tables/artifact_measures.csv, one row per recording and version
(results/tables_noreference/ with GEDAI_VARIANT=noreference, see study.py).
"""

from __future__ import annotations

import argparse
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import measures
import study

TASKS = ["flankers", "MMN", "N170", "N2pc", "N400", "P3"]
SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
# pipeline, input of the cleaning step, EOG file, cleaned versions
COMPARISONS = [
    ("controlled", "common", "eog", ("ica", "gedai")),
    ("native", "nativeinput", "nativeeog", ("nativegedai",)),
]


def one_recording(subject: str, task: str) -> list[dict]:
    """Rows of one recording: one per cleaned version."""
    rows = []
    for pipeline, before_desc, eog_desc, versions in COMPARISONS:
        if not study.clean_file(subject, task, before_desc).exists():
            continue
        before = study.load_clean(subject, task, before_desc)
        eog = study.load_clean(subject, task, eog_desc)
        starts = study.segment_starts(before)
        if eog.n_times != before.n_times:
            raise RuntimeError(f"{subject} {task}: the EOG channels and the EEG do not have the same samples")
        for version in versions:
            after = study.load_clean(subject, task, version)
            if after.n_times != before.n_times or after.ch_names != before.ch_names:
                raise RuntimeError(f"{subject} {task} {version}: samples or channels differ from the input of the cleaning step")
            values = measures.artifact_measures(
                after.get_data(), before.get_data(), eog.get_data(), before.ch_names, eog.ch_names, before.sfreq, starts
            )
            rows.append({"subject": subject, "task": task, "pipeline": pipeline, "version": version, "n_samples": int(before.n_times), **values})
    return rows


def safe_recording(subject: str, task: str) -> tuple[list[dict], str]:
    """Rows of one recording, or the error message when it stops."""
    try:
        return one_recording(subject, task), ""
    except Exception as error:  # the failure is reported with the recording, the batch goes on
        return [], f"{subject} {task}: {type(error).__name__}: {error}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--only", nargs=2, metavar=("SUBJECT", "TASK"))
    arguments = parser.parse_args()
    if arguments.only:
        print(pd.DataFrame(one_recording(*arguments.only)).T.to_string())
        return
    results = Parallel(n_jobs=arguments.jobs)(delayed(safe_recording)(subject, task) for subject in SUBJECTS for task in TASKS)
    rows = [row for part, _ in results for row in part]
    failures = [message for _, message in results if message]
    outdir = study.TABLES
    outdir.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows)
    table.to_csv(outdir / "artifact_measures.csv", index=False, float_format="%.6g")
    print(f"{len(table)} rows, {table.groupby(['pipeline', 'version']).size().to_dict()}")
    print(f"blink measure not defined (fewer than {measures.BLINK_MIN_COUNT} blinks): {int(np.isnan(table['blink_ratio']).sum())} rows")
    print(f"failures: {len(failures)}")
    for message in failures:
        print("  " + message)
    print("RUN_ARTIFACTS_DONE")


if __name__ == "__main__":
    main()
