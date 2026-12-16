"""Leakage test on N170 (docs/parameters.md section 11, after m4d/src/latent_leak/).

The input of the two cleaning arms was cut by run_leakage.m into 5 contiguous segments
of equal length, which are the 5 folds: the decoder trains on the trials of 4 segments
and is tested on those of the fifth.
    leaky   the files of the main analysis: the cleaning step saw the whole recording
    sealed  for fold k the files of run_leakage.m: ICA and its flags were fitted
            without the test segment, GEDAI was run apart on the training segments and
            on the test segment
Both conditions and both arms use the same trials, the same folds and the same seed, one
fold at a time, with EEGNet as in section 8.1 (decoding.decode_eegnet). A trial belongs
to a segment when its whole epoch lies inside it, 0.2 s after its start and 1.0 s before
its end at least, as in m4d (leakage_preproc.py line 103).

One task is one participant, arm and condition. It writes one file in
<derivatives>/outcomes/leakage/ and is skipped when the file exists. The epochs are read
from the files that export_epochs.py wrote with EEGPrep.

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python run_leakage.py --jobs 24                  # everything that is missing
    python run_leakage.py --only sub-001 ica sealed  # one task
    python run_leakage.py --collect                  # table in results/tables/
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import decoding
import study

EXPERIMENT = "N170"
TASK = study.EXPERIMENTS[EXPERIMENT]["task"]
OUTDIR = study.OUT_DERIVATIVES / "outcomes" / "leakage"
SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
ARMS = ["ica", "gedai"]
CONDITIONS = ["leaky", "sealed"]
MARGIN_START_S = 0.2  # m4d/src/latent_leak/leakage_preproc.py line 103
MARGIN_END_S = 1.0


def result_file(subject: str, arm: str, condition: str, failed: bool = False) -> Path:
    return OUTDIR / f"{subject}_{arm}_{condition}.{'failed.txt' if failed else 'json'}"


def segments_of(subject: str) -> np.ndarray:
    """First and last sample (0-based) of the 5 segments, as run_leakage.m cut them."""
    file = study.DERIVATIVES / "leakage" / subject / f"{subject}_task-{TASK}_leakage_qc.json"
    return np.asarray(json.loads(file.read_text())["segments"], dtype=int) - 1


def trial_segments(events: np.ndarray, segments: np.ndarray, sfreq: float) -> np.ndarray:
    """Segment (0 to 4) of each trial, or -1 when its epoch is not inside one segment
    with the margins."""
    tmin, tmax = study.EXPERIMENTS[EXPERIMENT]["window"]
    first = events[:, 0] + int(round(tmin * sfreq))
    last = events[:, 0] + int(round(tmax * sfreq))
    segment = np.full(len(events), -1)
    for index, (start, end) in enumerate(segments):
        inside = (first >= start + int(round(MARGIN_START_S * sfreq))) & (last <= end - int(round(MARGIN_END_S * sfreq)))
        segment[inside] = index
    return segment


def run_task(subject: str, arm: str, condition: str, force: bool = False) -> str:
    """Decode one participant, arm and condition, and write the result file."""
    target = result_file(subject, arm, condition)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not force:
        return "skipped"
    start = time.time()
    try:
        reference, counts = study.load_epochs(subject, EXPERIMENT, "common")
        report = {"subject": subject, "arm": arm, "condition": condition, "decoded": False}
        if min(counts.values()) >= decoding.MIN_TRIALS_PER_CLASS:
            segments = segments_of(subject)
            segment = trial_segments(reference.events, segments, reference.sfreq)
            used = segment >= 0
            labels = study.labels_of(reference)[used]
            segment = segment[used]
            names = study.class_of_label(reference)
            counts = {name: int((labels == value).sum()) for value, name in names.items()}
            folds = [(np.flatnonzero(segment != k), np.flatnonzero(segment == k)) for k in range(len(segments))]
            report["n_trials_per_fold"] = [[int((labels[test] == value).sum()) for value in sorted(names)] for _, test in folds]
        report["n_trials"] = counts
        if min(counts.values()) < decoding.MIN_TRIALS_PER_CLASS:
            report["reason"] = "fewer than 10 trials in a class"
        elif any(len(np.unique(labels[part])) < 2 for fold in folds for part in fold):
            report["reason"] = "a fold without trials of both classes in its training or its test part"
        else:
            scores = []
            for k, fold in enumerate(folds):
                desc = arm if condition == "leaky" else f"{arm}sealed{k + 1}"
                epochs, _ = study.load_epochs(subject, EXPERIMENT, desc)
                if not np.array_equal(epochs.events, reference.events):
                    raise RuntimeError(f"{subject} {desc}: the trials differ from those of the common stream")
                x = epochs.get_data(copy=True)[used]
                scores.append(float(decoding.decode_eegnet(x, labels, [fold])[0]))
            report.update(decoded=True, fold_scores=scores, balanced_accuracy=float(np.mean(scores)))
        report["seconds"] = time.time() - start
        target.write_text(json.dumps(report))
        return "done" if report["decoded"] else "left out"
    except Exception as error:  # the failure is written next to the results, the batch goes on
        result_file(subject, arm, condition, failed=True).write_text(f"{type(error).__name__}: {error}\n")
        return f"failed: {subject} {arm} {condition}: {type(error).__name__}: {error}"


def collect() -> None:
    """Table of all the result files, in results/tables/."""
    files, borrowed = study.result_files(OUTDIR, study.DERIVATIVES / "outcomes" / "leakage")
    if borrowed:
        print(f"{borrowed} result files are those of the earlier run in {study.ROOT} (not computed again yet)")
    reports = [json.loads(file.read_text()) for file in files]
    rows = []
    for report in reports:
        row = {key: report[key] for key in ("subject", "arm", "condition", "decoded")}
        row["reason"] = report.get("reason", "")
        row["n_trials"] = sum(report["n_trials"].values())
        if report["decoded"]:
            row["balanced_accuracy"] = report["balanced_accuracy"]
            row.update({f"fold_{index + 1}": score for index, score in enumerate(report["fold_scores"])})
            row["smallest_test_class"] = min(min(pair) for pair in report["n_trials_per_fold"])
        rows.append(row)
    table = pd.DataFrame(rows)
    study.TABLES.mkdir(parents=True, exist_ok=True)
    table.to_csv(study.TABLES / "leakage_scores.csv", index=False, float_format="%.6g")
    print(f"{len(table)} result files, {int(table['decoded'].sum())} decoded, {int((~table['decoded']).sum())} left out")
    failed = sorted(OUTDIR.glob("*.failed.txt"))
    print(f"failure files: {len(failed)}")
    for file in failed:
        print(f"  {file.name}: {file.read_text().strip()}")
    print("COLLECT_LEAKAGE_DONE")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--only", nargs=3, metavar=("SUBJECT", "ARM", "CONDITION"))
    parser.add_argument("--collect", action="store_true")
    arguments = parser.parse_args()
    if arguments.collect:
        collect()
        return
    if arguments.only:
        print(run_task(*arguments.only, force=True))
        print(result_file(*arguments.only).read_text()[:600])
        return
    tasks = [(subject, arm, condition) for subject in SUBJECTS for arm in ARMS for condition in CONDITIONS]
    outcomes = Parallel(n_jobs=arguments.jobs, verbose=5)(delayed(run_task)(*task) for task in tasks)
    for outcome in sorted(set(outcomes)):
        print(f"{outcomes.count(outcome)} tasks: {outcome}")
    print("RUN_LEAKAGE_DONE")


if __name__ == "__main__":
    main()
