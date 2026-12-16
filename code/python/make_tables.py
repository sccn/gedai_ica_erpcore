"""One summary table per experiment for the paper (section 9 of the instructions):
signal detection, decoding, artifact measures, data loss and runtime, for both arms.

Reads the tables of one variant (GEDAI_VARIANT, see study.py) written by group_stats.py,
run_decoding.py --collect, run_erp.py and qc_table.py, computes nothing new except the
descriptive numbers of data loss and runtime, and writes in results/tables/ (or
results/tables_noreference/):
    summary_table.csv   one row per experiment and measure: number of participants,
                        mean of arm A (ICA and ICLabel), mean of arm B (GEDAI), paired
                        difference B minus A with its 95% bootstrap interval, Cohen's
                        dz, p of the paired t-test, p after Holm, and a note

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python make_tables.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import study

TABLES = study.TABLES
EXPERIMENTS = list(study.EXPERIMENTS)
# outcome of stats_paired.csv, name in the table, kind of measure, key ("experiment" or "task")
PAIRED = [
    ("EEGNet balanced accuracy", "EEGNet balanced accuracy", "decoding", "experiment"),
    ("time-resolved accuracy after the baseline", "Time-resolved accuracy, mean after the baseline", "decoding", "experiment"),
    ("ERP effect over its measurement error", "ERP effect divided by its measurement error", "signal detection", "experiment"),
    ("ERP effect (microvolts)", "ERP effect (microvolts)", "signal detection", "experiment"),
    ("ERP measurement error (microvolts)", "ERP measurement error (microvolts)", "signal detection", "experiment"),
    ("residual blink ratio", "Residual blink ratio", "artifacts", "task"),
    ("residual horizontal eye movement ratio", "Residual horizontal eye movement ratio", "artifacts", "task"),
    ("residual high-frequency power (dB)", "Power at 70 to 110 Hz, dB relative to before cleaning", "artifacts", "task"),
    ("line noise at 60 Hz after cleaning (dB)", "Line noise at 60 Hz after cleaning (dB)", "artifacts", "task"),
    ("signal removed", "Share of the signal removed", "signal loss", "task"),
    ("signal removed, median over channels", "Share of the signal removed, median over channels", "signal loss", "task"),
    ("EEGNet accuracy from the removed signal", "EEGNet accuracy from the removed signal", "control", "experiment"),
]


def main() -> None:
    paired = pd.read_csv(TABLES / "stats_paired.csv")
    paired = paired[paired["comparison"] == "controlled"]
    quality = pd.read_csv(study.QC / "recordings_controlled.csv")
    scores = pd.read_csv(TABLES / "decoding_scores.csv") if (TABLES / "decoding_scores.csv").exists() else None
    native_scores = pd.read_csv(study.REPO / "results" / "tables" / "decoding_scores.csv") if (study.REPO / "results" / "tables" / "decoding_scores.csv").exists() else None
    courses = pd.read_csv(TABLES / "stats_timecourse.csv") if (TABLES / "stats_timecourse.csv").exists() else None
    erp = pd.read_csv(TABLES / "erp_measures.csv")
    rows = []
    for experiment in EXPERIMENTS:
        task = study.EXPERIMENTS[experiment]["task"]
        for outcome, name, kind, key in PAIRED:
            part = paired[(paired["outcome"] == outcome) & (paired["group"] == (experiment if key == "experiment" else task))]
            if part.empty:
                continue
            row = part.iloc[0]
            rows.append(
                {
                    "experiment": experiment,
                    "kind": kind,
                    "measure": name,
                    "n": int(row["n"]),
                    "ica": row["mean_a"],
                    "gedai": row["mean_b"],
                    "difference": row["mean_difference"],
                    "ci_low": row["ci_low"],
                    "ci_high": row["ci_high"],
                    "cohen_dz": row["cohen_dz"],
                    "p": row["p_t"],
                    "p_holm": row["p_holm"],
                    "note": "per recording, shared by ERN and LRP" if key == "task" and task == "flankers" else "",
                }
            )
        if courses is not None:
            part = courses[(courses["comparison"] == "controlled") & (courses["experiment"] == experiment)]
            if not part.empty:
                row = part.iloc[0]
                rows.append(
                    {
                        "experiment": experiment,
                        "kind": "decoding",
                        "measure": "Time-resolved decoding, T-sum across participants",
                        "n": int(row["n"]),
                        "ica": row["tsum_a"],
                        "gedai": row["tsum_b"],
                        "difference": row["tsum_difference"],
                        "ci_low": row["ci_low"],
                        "ci_high": row["ci_high"],
                        "note": f"cluster test of the difference: smallest p = {row['smallest_cluster_p_of_difference']:.3f}",
                    }
                )
        # data loss, identical in both arms of the controlled comparison
        counts = erp[(erp["experiment"] == experiment) & (erp["version"] == "common")]
        kept = counts.set_index("subject")[["n_first_class", "n_second_class"]].sum(axis=1)
        rows.append({"experiment": experiment, "kind": "data loss", "measure": "Participants with at least 10 trials per class, of 40", "n": 40, "ica": int(counts["enough_trials"].sum()), "gedai": int(counts["enough_trials"].sum()), "note": "same trials in both arms"})
        if native_scores is not None:
            total = native_scores[(native_scores["experiment"] == experiment) & (native_scores["version"] == "nativeinput")].set_index("subject")[["n_first_class", "n_second_class"]].sum(axis=1)
            share = (100 * kept / total).dropna()
            rows.append({"experiment": experiment, "kind": "data loss", "measure": "Trials kept after clean_rawdata (%), median over participants", "n": len(share), "ica": share.median(), "gedai": share.median(), "note": f"range {share.min():.0f} to {share.max():.0f}, same trials in both arms"})
        recordings = quality[quality["task"] == task]
        rows.append({"experiment": experiment, "kind": "data loss", "measure": "Channels removed and interpolated, of 30, median over recordings", "n": len(recordings), "ica": recordings["n_channels_removed"].median(), "gedai": recordings["n_channels_removed"].median(), "note": f"range {recordings['n_channels_removed'].min()} to {recordings['n_channels_removed'].max()}, same channels in both arms"})
        # runtime of the cleaning step alone, and what each method removed
        seconds = recordings["gedai_seconds"] - recordings["ica_seconds"]
        rows.append(
            {
                "experiment": experiment,
                "kind": "runtime",
                "measure": "Runtime of the cleaning step (s), median over recordings",
                "n": len(recordings),
                "ica": recordings["ica_seconds"].median(),
                "gedai": recordings["gedai_seconds"].median(),
                "difference": seconds.median(),
                "note": f"ICA and ICLabel {recordings['ica_seconds'].min():.0f} to {recordings['ica_seconds'].max():.0f} s, GEDAI {recordings['gedai_seconds'].min():.1f} to {recordings['gedai_seconds'].max():.1f} s, no failure",
            }
        )
        rows.append({"experiment": experiment, "kind": "runtime", "measure": "Recordings in which the method removed nothing", "n": len(recordings), "ica": int((recordings["ica_n_removed"] == 0).sum()), "gedai": int((recordings["gedai_signal_removed"] == 0).sum()), "note": "ICA: no component flagged. GEDAI: output equal to input"})
        if scores is not None:
            part = scores[(scores["experiment"] == experiment) & scores["decoded"] & scores["version"].isin(["common", "eog"])]
            means = part.groupby("version")["eegnet_balanced_accuracy"].agg(["mean", "size"])
            for version, name in (("common", "EEGNet accuracy before cleaning (common stream)"), ("eog", "EEGNet accuracy from the two EOG channels alone")):
                if version in means.index:
                    rows.append({"experiment": experiment, "kind": "control", "measure": name, "n": int(means.loc[version, "size"]), "ica": means.loc[version, "mean"], "gedai": means.loc[version, "mean"], "note": "one value, the same for both arms"})
    table = pd.DataFrame(rows)
    table.to_csv(TABLES / "summary_table.csv", index=False, float_format="%.5g")
    print(f"{len(table)} rows, {table.groupby('experiment').size().to_dict()}")
    print(f"measures without a value for an arm: {int(np.isnan(table[['ica', 'gedai']].to_numpy(float)).any(axis=1).sum())}")
    print("MAKE_TABLES_DONE")


if __name__ == "__main__":
    main()
