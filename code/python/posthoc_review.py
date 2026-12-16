"""Post hoc checks added after the round of criticism of the paper.

Not planned: declared in docs/decisions.md on December 2, 2026, after all outcomes
were known, and labelled post hoc in the paper. Each cleaned version is compared with
the data before its cleaning step, per participant, for the two decoders:
    controlled  ica minus common, gedai minus common (same trials and folds)
    native      ica_native minus nativeinput, nativegedai minus nativeinput
                (nativeinput: resampled and high-pass filtered only, all trials)
Statistics as in group_stats.py (bootstrap interval, Cohen's dz, t-test, Wilcoxon,
Holm over the experiments inside each contrast and decoder, mixed model across).

Writes stats_posthoc_paired.csv and stats_posthoc_across.csv in the tables folder of
the variant. Run on the compute server with the Python of software/envs/m4d, from code/python:
    python posthoc_review.py
    GEDAI_VARIANT=noreference python posthoc_review.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

import study
from group_stats import mixed_model, paired_row, paired_values

TABLES = study.TABLES
# name in the tables, version before the cleaning step, version after it
CONTRASTS = [
    ("icacommon", "common", "ica"),
    ("gedaicommon", "common", "gedai"),
    ("icanative", "nativeinput", "ica_native"),
    ("gedainative", "nativeinput", "nativegedai"),
]
SCORES = {"eegnet": "eegnet_balanced_accuracy", "sliding": "sliding_mean_after_baseline"}


def main() -> None:
    table = pd.read_csv(TABLES / "decoding_scores.csv")
    table = table[table["decoded"]]
    paired, across = [], []
    for contrast, before, after in CONTRASTS:
        for score, column in SCORES.items():
            block, long = [], []
            for experiment in study.EXPERIMENTS:
                a, b, subjects = paired_values(table, "experiment", experiment, column, before, after)
                if len(subjects) < 3:
                    continue
                block.append({"contrast": contrast, "score": score, "group": experiment, "version_a": before, "version_b": after, **paired_row(a, b)})
                long.extend({"subject": subject, "experiment": experiment, "difference": value} for subject, value in zip(subjects, b - a))
            if not block:
                continue
            p_values = np.array([row["p_t"] for row in block])
            tested = ~np.isnan(p_values)
            holm = np.full(len(block), np.nan)
            if tested.any():
                holm[tested] = multipletests(p_values[tested], alpha=0.05, method="holm")[1]
            for row, value in zip(block, holm):
                row["p_holm"] = value
            paired.extend(block)
            across.append({"contrast": contrast, "score": score, "n_groups_b_higher": sum(row["mean_difference"] > 0 for row in block), "n_groups": len(block), **mixed_model(pd.DataFrame(long), "experiment")})
    pd.DataFrame(paired).to_csv(TABLES / "stats_posthoc_paired.csv", index=False, float_format="%.6g")
    pd.DataFrame(across).to_csv(TABLES / "stats_posthoc_across.csv", index=False, float_format="%.6g")
    print(f"{len(paired)} post hoc paired comparisons, {len(across)} mixed models")
    print("POSTHOC_REVIEW_DONE")


if __name__ == "__main__":
    main()
