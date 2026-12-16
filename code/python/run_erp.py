"""ERP measure of every participant and experiment (docs/parameters.md section 9.2).

For each participant and experiment: the mean amplitude of the difference wave in the
ERP CORE window at the ERP CORE channel, its standardized measurement error (bootstrap
over trials, 1,000 draws, the same draws for every version of the recording), and the
difference wave over the whole epoch. Versions: the common stream before the branch and
both arms (same trials), then the native GEDAI pipeline and its input (all trials).

A participant enters with at least 10 kept trials in each class, as for the decoding.
The epochs are read from the files that export_epochs.py wrote with EEGPrep.

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python run_erp.py --jobs 16           # everything, writes the tables
    python run_erp.py --only sub-001 P3   # one participant and experiment, prints its rows

Output: results/tables/erp_measures.csv (one row per participant, experiment and
version) and results/tables/erp_waves_<experiment>.csv (the difference waves, one row
per participant and version, one column per time point).
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import decoding
import measures
import study

SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
# pipeline, versions (the first one gives the trial list), number added to the seed
PIPELINES = [("controlled", ("common", "ica", "gedai"), 0), ("native", ("nativeinput", "nativegedai"), 1)]


def one_case(subject: str, experiment: str) -> tuple[list[dict], list[dict]]:
    """Rows of the measure table and of the wave table for one participant and experiment."""
    spec = study.EXPERIMENTS[experiment]
    rows, waves = [], []
    for pipeline, versions, seed_number in PIPELINES:
        if not study.epochs_file(subject, experiment, versions[0]).exists():
            continue
        reference, counts = study.load_epochs(subject, experiment, versions[0])
        base = {"subject": subject, "experiment": experiment, "pipeline": pipeline, "n_first_class": counts[spec["classes"][0]], "n_second_class": counts[spec["classes"][1]]}
        if min(counts.values()) < decoding.MIN_TRIALS_PER_CLASS:
            rows.extend({**base, "version": version, "enough_trials": False} for version in versions)
            continue
        epochs = {version: reference if version == versions[0] else study.load_epochs(subject, experiment, version)[0] for version in versions}
        labels = study.labels_of(reference)
        class_of = study.class_of_label(reference)
        seed = [study.SEED, int(subject[4:]), list(study.EXPERIMENTS).index(experiment), seed_number]
        draws = measures.bootstrap_draws(counts, seed)
        for version in versions:
            if not np.array_equal(epochs[version].events, reference.events):
                raise RuntimeError(f"{subject} {experiment} {version}: the trials differ from those of {versions[0]}")
            data = epochs[version].get_data(copy=True)
            scores = measures.trial_scores(data, labels, reference.times, reference.ch_names, spec, class_of)
            amplitude, sme = measures.erp_amplitude_and_sme(scores, spec, draws)
            rows.append({**base, "version": version, "enough_trials": True, "amplitude_uV": amplitude, "sme_uV": sme, "amplitude_over_sme": amplitude / sme})
            wave = measures.difference_wave(data, labels, reference.ch_names, spec, class_of)
            waves.append({"subject": subject, "experiment": experiment, "pipeline": pipeline, "version": version, **{f"{time:.4f}": value for time, value in zip(reference.times, wave)}})
    return rows, waves


def safe_case(subject: str, experiment: str) -> tuple[list[dict], list[dict], str]:
    """Rows of one case, or the error message when it stops."""
    try:
        return (*one_case(subject, experiment), "")
    except Exception as error:  # the failure is reported with the case, the batch goes on
        return [], [], f"{subject} {experiment}: {type(error).__name__}: {error}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--only", nargs=2, metavar=("SUBJECT", "EXPERIMENT"))
    arguments = parser.parse_args()
    if arguments.only:
        rows, _ = one_case(*arguments.only)
        print(pd.DataFrame(rows).T.to_string())
        return
    results = Parallel(n_jobs=arguments.jobs)(delayed(safe_case)(subject, experiment) for subject in SUBJECTS for experiment in study.EXPERIMENTS)
    rows = [row for part, _, _ in results for row in part]
    waves = [row for _, part, _ in results for row in part]
    failures = [message for _, _, message in results if message]
    outdir = study.TABLES
    outdir.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows)
    table.to_csv(outdir / "erp_measures.csv", index=False, float_format="%.6g")
    # the epochs of ERN and LRP have other time axes than the rest: one file per experiment
    wave_table = pd.DataFrame(waves)
    for experiment, part in wave_table.groupby("experiment"):
        part = part.dropna(axis=1, how="all")
        part[["subject", "experiment", "pipeline", "version", *study.time_columns(part)]].to_csv(outdir / f"erp_waves_{experiment}.csv", index=False, float_format="%.5g")
    print(f"{len(table)} rows, left out for fewer than {decoding.MIN_TRIALS_PER_CLASS} trials in a class: {int((~table['enough_trials']).sum())} rows")
    print(f"failures: {len(failures)}")
    for message in failures:
        print("  " + message)
    print("RUN_ERP_DONE")


if __name__ == "__main__":
    main()
