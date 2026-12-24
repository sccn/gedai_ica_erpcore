"""Epochs of every participant, experiment and version, cut with EEGPrep.

EEGPrep needs Python 3.12 and the decoders need the library versions of Kessler et al.
(Python 3.11), so the study has two environments (docs/decisions.md, December 11,
2026). This script runs in the environment of EEGPrep: it reads the cleaned recordings
(pop_loadset), cuts the epochs (pop_epoch) and removes the baseline (pop_rmbase)
through study.make_epochs, and writes one file per participant, experiment and version.
run_decoding.py, run_erp.py and run_leakage.py read these files.

Versions, as in run_decoding.py:
    controlled   common (gives the trial list), ica, gedai, eog
    native       nativeinput (gives the trial list), nativegedai, nativeeog
    leakage      N170, pipeline as written: icasealed1..5, gedaisealed1..5, on the
                 trial list of common
    nativeica    nativeica (ICA and ICLabel without rejection, post hoc, docs/decisions.md,
                 December 17, 2026), on the trial list of nativeinput. The epochs of
                 nativeinput are read and checked against the file on disk, not written.
The trial list of a group is built once, on its first version, and every other version
must give the same events. Arm A must also give the same list when it is read alone,
because the native EEGLAB pipeline (ica_native in run_decoding.py) uses its epochs.
When a class has fewer than 10 kept trials, only the trial counts are written.

Run on the compute server with the Python of software/envs/eegprep, from code/python:
    python export_epochs.py --jobs 24                 # everything that is missing
    GEDAI_VARIANT=noreference python export_epochs.py --jobs 24
    python export_epochs.py --only sub-001 P3         # one participant and experiment
    python export_epochs.py --jobs 24 --group nativeica   # one group only
    python export_epochs.py --check                   # counts the files and the failures
"""

from __future__ import annotations

import argparse

import numpy as np
from joblib import Parallel, delayed

import study

SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
MIN_TRIALS_PER_CLASS = 10  # docs/parameters.md section 8.4 (decoding.MIN_TRIALS_PER_CLASS)
GROUPS = {"controlled": ("common", "ica", "gedai", "eog"), "native": ("nativeinput", "nativegedai", "nativeeog"), "nativeica": ("nativeinput", "nativeica")}
# groups whose first version belongs to another group: it gives the trial list, its
# epochs must equal the file already on disk, and it is not written again
FIRST_READ_ONLY = ("nativeica",)
VARIANT_FREE_GROUPS = ("native", "nativeica")  # exported once, with the pipeline as written
LEAKAGE_EXPERIMENT = "N170"
SEALED = tuple(f"{arm}sealed{fold}" for arm in ("ica", "gedai") for fold in range(1, 6))


def failure_file(subject: str, experiment: str, group: str):
    return study.epochs_file(subject, experiment, GROUPS[group][0]).with_name(f"{subject}_{experiment}_{group}.failed.txt")


def written_versions(experiment: str, group: str) -> tuple[str, ...]:
    """Versions whose epochs files the group writes."""
    versions = versions_of(experiment, group)
    return versions[1:] if group in FIRST_READ_ONLY else versions


def versions_of(experiment: str, group: str) -> tuple[str, ...]:
    """Versions of one group. The sealed versions of the leakage test exist for the
    N170 recordings of the pipeline as written only."""
    versions = GROUPS[group]
    if group == "controlled" and experiment == LEAKAGE_EXPERIMENT and study.VARIANT == "written":
        versions = versions + SEALED
    return versions


def export_group(subject: str, experiment: str, group: str, force: bool = False) -> str:
    """Write the epochs files of one participant, experiment and group."""
    task = study.EXPERIMENTS[experiment]["task"]
    versions = versions_of(experiment, group)
    if group in VARIANT_FREE_GROUPS and study.VARIANT != "written":
        return "skipped"  # the native GEDAI pipeline is exported once, with the pipeline as written
    if not study.clean_file(subject, task, versions[0]).exists():
        return f"no recording: {group}"
    if group in FIRST_READ_ONLY and not all(study.clean_file(subject, task, version).exists() for version in versions[1:]):
        return f"no recording: {group}"
    files = {version: study.epochs_file(subject, experiment, version) for version in written_versions(experiment, group)}
    if all(file.exists() for file in files.values()) and not force:
        return "skipped"
    failed = failure_file(subject, experiment, group)
    try:
        reference_recording = study.load_clean(subject, task, versions[0])
        starts = study.segment_starts(reference_recording)
        counts = study.trial_counts(reference_recording, experiment, subject, starts)
        enough = min(counts.values()) >= MIN_TRIALS_PER_CLASS
        reference = study.make_epochs(reference_recording, experiment, subject, starts) if enough else None
        if group in FIRST_READ_ONLY:
            saved, saved_counts = study.load_epochs(subject, experiment, versions[0])
            same = saved_counts == counts and (saved is None) == (reference is None)
            if same and reference is not None:
                same = np.array_equal(saved.events, reference.events) and np.array_equal(saved.data, reference.data)
            if not same:
                raise RuntimeError(f"{versions[0]}: its epochs differ from the file on disk")
        for version in versions:
            if version == versions[0]:
                epochs = reference
            else:
                recording = study.load_clean(subject, task, version)
                if recording.n_times != reference_recording.n_times:
                    raise RuntimeError(f"{version}: its samples differ from those of {versions[0]}")
                if version == "ica":
                    # read alone, arm A must give the trial list of the common stream
                    own_starts = study.segment_starts(recording)
                    if not np.array_equal(own_starts, starts) or study.trial_counts(recording, experiment, subject, own_starts) != counts:
                        raise RuntimeError("arm A read alone does not give the trial list of the common stream")
                epochs = study.make_epochs(recording, experiment, subject, starts) if enough else None
                if enough and (not np.array_equal(epochs.events, reference.events) or epochs.event_id != reference.event_id):
                    raise RuntimeError(f"{version}: the trials differ from those of {versions[0]}")
            if version in files:
                study.save_epochs(files[version], epochs, counts)
        failed.unlink(missing_ok=True)
        return "done" if enough else "left out (fewer than 10 trials in a class)"
    except Exception as error:  # the failure is written next to the files, the batch goes on
        failed.parent.mkdir(parents=True, exist_ok=True)
        failed.write_text(f"{type(error).__name__}: {error}\n")
        return f"failed: {subject} {experiment} {group}: {type(error).__name__}: {error}"


def check() -> None:
    """Count the files that exist and print the failures."""
    missing, present, failures = 0, 0, []
    for subject in SUBJECTS:
        for experiment in study.EXPERIMENTS:
            for group in GROUPS:
                if group in VARIANT_FREE_GROUPS and study.VARIANT != "written":
                    continue
                if group in FIRST_READ_ONLY and not study.clean_file(subject, study.EXPERIMENTS[experiment]["task"], GROUPS[group][1]).exists():
                    continue  # a post hoc group that was not computed is not counted as missing
                for version in written_versions(experiment, group):
                    exists = study.epochs_file(subject, experiment, version).exists()
                    present += exists
                    missing += not exists
                if failure_file(subject, experiment, group).exists():
                    failures.append(f"{subject} {experiment} {group}: {failure_file(subject, experiment, group).read_text().strip()}")
    print(f"variant {study.VARIANT}: {present} epochs files, {missing} missing, {len(failures)} failures")
    for failure in failures:
        print("  " + failure)
    print("EXPORT_EPOCHS_CHECKED")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--only", nargs=2, metavar=("SUBJECT", "EXPERIMENT"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--group", choices=list(GROUPS), help="one group only (default: all)")
    arguments = parser.parse_args()
    if arguments.check:
        check()
        return
    groups = [arguments.group] if arguments.group else list(GROUPS)
    if arguments.only:
        for group in groups:
            print(group, export_group(*arguments.only, group, force=True))
        return
    tasks = [(subject, experiment, group) for subject in SUBJECTS for experiment in study.EXPERIMENTS for group in groups]
    outcomes = Parallel(n_jobs=arguments.jobs)(delayed(export_group)(*task) for task in tasks)
    for outcome in sorted(set(outcomes)):
        print(f"{outcomes.count(outcome)} groups: {outcome}")
    print("EXPORT_EPOCHS_DONE")


if __name__ == "__main__":
    main()
