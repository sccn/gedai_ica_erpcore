"""Where GEDAI is lower or higher than ICA + ICLabel, experiment by experiment.

Post hoc: declared in docs/decisions.md on December 11, 2026 (points 2 to 4), after all
outcomes of the study were known, and labelled post hoc in the paper. For the EEGNet
balanced accuracy and the time-resolved accuracy, in each experiment: the mean of each
method, the paired difference GEDAI minus ICA + ICLabel across participants, its 95%
bootstrap interval, Cohen's dz, the paired t test and the Wilcoxon signed-rank test,
each with the Holm correction over the seven experiments, and a verdict against a
margin.

    analysis "one seed"    the planned analysis: EEGNet trained with seed 108
    analysis "five seeds"  the mean over the EEGNet seeds 108 to 112 of each participant,
                           for the participants that have all of them in both arms
    (the time-resolved decoder has no random part: one analysis)

Margin (point 4, fixed before any five-seed score existed): 10% of what the decoder
gains over chance in the experiment, 0.10 x (mean accuracy over the participants and
the two methods - 0.5). Verdict from the 95% bootstrap interval of the mean difference:
"not substantially different" when the whole interval lies inside plus or minus the
margin, "substantially lower" or "substantially higher" when the whole interval lies
beyond it, "undetermined" otherwise.

Writes stats_revision_paired.csv, stats_revision_across.csv,
stats_revision_participants.csv (the values of each participant behind the rows),
stats_revision_seeds.csv (how much a score moves from one seed to the next) and
stats_revision_wilcoxon.csv (the Wilcoxon tests of stats_paired.csv with the Holm
correction) in the tables folder of the variant. Run on the compute server with the Python of software/envs/m4d, from code/python:
    python paired_revision.py
    GEDAI_VARIANT=noreference python paired_revision.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

import decoding
import study
from group_stats import mixed_model, paired_row

TABLES = study.TABLES
MARGIN_SHARE = 0.10  # of the mean accuracy above chance
CHANCE = 0.5


def verdict(low: float, high: float, margin: float) -> str:
    """Place of the 95% interval of the difference relative to the margin."""
    if low >= -margin and high <= margin:
        return "not substantially different"
    if high < -margin:
        return "substantially lower"
    if low > margin:
        return "substantially higher"
    return "undetermined"


def holm(p_values: list[float]) -> np.ndarray:
    """Holm correction over the experiments that have a test."""
    p_values = np.asarray(p_values, dtype=float)
    corrected = np.full(len(p_values), np.nan)
    tested = ~np.isnan(p_values)
    if tested.any():
        corrected[tested] = multipletests(p_values[tested], alpha=0.05, method="holm")[1]
    return corrected


def block(wide: dict[str, pd.DataFrame], analysis: str, score: str, seeds: list[int]) -> tuple[list[dict], pd.DataFrame]:
    """Rows of one analysis and score: one per experiment. wide[experiment] holds one
    row per participant and the columns ica and gedai."""
    rows, long = [], []
    for experiment, values in wide.items():
        if len(values) < 3:
            continue
        a, b = values["ica"].to_numpy(float), values["gedai"].to_numpy(float)
        row = paired_row(a, b)
        margin = MARGIN_SHARE * (np.concatenate([a, b]).mean() - CHANCE)
        difference = b - a
        row.update(
            sd_ica=a.std(ddof=1),
            sd_gedai=b.std(ddof=1),
            sd_difference=difference.std(ddof=1),
            margin=margin,
            verdict=verdict(row["ci_low"], row["ci_high"], margin),
            # the two one-sided tests against the margin, for readers who prefer them
            # (not used for the verdict)
            p_tost=max(stats.ttest_1samp(difference, -margin, alternative="greater").pvalue, stats.ttest_1samp(difference, margin, alternative="less").pvalue),
        )
        rows.append({"analysis": analysis, "score": score, "experiment": experiment, "n_seeds": max(len(seeds), 1), "seeds": " ".join(map(str, seeds)), **row})
        long.extend({"subject": subject, "experiment": experiment, "difference": value} for subject, value in zip(values.index, difference))
    for name, column in (("p_holm", "p_t"), ("p_wilcoxon_holm", "p_wilcoxon")):
        for row, value in zip(rows, holm([row[column] for row in rows])):
            row[name] = value
    return rows, pd.DataFrame(long)


def main() -> None:
    planned = pd.read_csv(TABLES / "decoding_scores.csv")
    planned = planned[planned["decoded"] & planned["version"].isin(["ica", "gedai"])]
    paired, across, participants = [], [], []

    def add(wide: dict[str, pd.DataFrame], analysis: str, score: str, seeds: list[int]) -> None:
        rows, long = block(wide, analysis, score, seeds)
        paired.extend(rows)
        participants.extend(values.reset_index().assign(analysis=analysis, score=score, experiment=experiment) for experiment, values in wide.items())
        if len(rows) > 1:
            across.append({"analysis": analysis, "score": score, "n_seeds": max(len(seeds), 1), "n_experiments_gedai_higher": sum(row["mean_difference"] > 0 for row in rows), "n_experiments": len(rows), **mixed_model(long, "experiment")})

    for score, column in (("eegnet", "eegnet_balanced_accuracy"), ("sliding", "sliding_mean_after_baseline")):
        wide = {experiment: planned[planned["experiment"] == experiment].pivot(index="subject", columns="version", values=column).dropna() for experiment in study.EXPERIMENTS}
        add(wide, "one seed" if score == "eegnet" else "no seed", score, [decoding.EEGNET_SEED] if score == "eegnet" else [])

    seeds_file = TABLES / "decoding_scores_seeds.csv"
    if seeds_file.exists():
        seeds = pd.read_csv(seeds_file)
        # a seed is used when it has every case of the planned analysis, in both arms
        cases = set(map(tuple, planned[["subject", "experiment", "version"]].to_numpy()))
        complete = [seed for seed in decoding.EEGNET_SEEDS if set(map(tuple, seeds.loc[seeds["seed"] == seed, ["subject", "experiment", "version"]].to_numpy())) >= cases]
        print(f"seeds with every case in both arms: {complete}")
        if len(complete) > 1:
            part = seeds[seeds["seed"].isin(complete)]
            means = part.groupby(["subject", "experiment", "version"])["eegnet_balanced_accuracy"].agg(["mean", "size"]).reset_index()
            means = means[means["size"] == len(complete)]
            wide = {experiment: means[means["experiment"] == experiment].pivot(index="subject", columns="version", values="mean").dropna() for experiment in study.EXPERIMENTS}
            add(wide, "five seeds" if len(complete) == len(decoding.EEGNET_SEEDS) else f"{len(complete)} seeds", "eegnet", complete)
            # how much the score of one participant moves from one seed to the next
            spread = part.groupby(["subject", "experiment", "version"])["eegnet_balanced_accuracy"].std(ddof=1).groupby("experiment").mean()
            difference = part.pivot(index=["subject", "experiment", "seed"], columns="version", values="eegnet_balanced_accuracy")
            difference = (difference["gedai"] - difference["ica"]).groupby(["subject", "experiment"]).std(ddof=1).groupby("experiment").mean()
            pd.DataFrame({"sd_over_seeds_of_a_score": spread, "sd_over_seeds_of_a_difference": difference, "n_seeds": len(complete)}).reindex(list(study.EXPERIMENTS)).to_csv(
                TABLES / "stats_revision_seeds.csv", index_label="experiment", float_format="%.6g"
            )
    else:
        print("no decoding_scores_seeds.csv: the planned seed only")

    # Holm correction of the Wilcoxon tests of the planned tables (controlled comparison),
    # over the experiments or the types of recording of each outcome, as for the t tests
    tests = pd.read_csv(TABLES / "stats_paired.csv")
    tests = tests[tests["comparison"] == "controlled"]
    ranks = [part[["outcome", "group", "n", "p_wilcoxon"]].assign(p_wilcoxon_holm=holm(part["p_wilcoxon"].tolist())) for _, part in tests.groupby("outcome", sort=False)]
    pd.concat(ranks).to_csv(TABLES / "stats_revision_wilcoxon.csv", index=False, float_format="%.6g")

    pd.DataFrame(paired).to_csv(TABLES / "stats_revision_paired.csv", index=False, float_format="%.6g")
    # the values of each participant behind these rows (for the figure)
    pd.concat(participants)[["analysis", "score", "experiment", "subject", "ica", "gedai"]].to_csv(TABLES / "stats_revision_participants.csv", index=False, float_format="%.6g")
    pd.DataFrame(across).to_csv(TABLES / "stats_revision_across.csv", index=False, float_format="%.6g")
    table = pd.DataFrame(paired)
    print(table[["analysis", "score", "experiment", "n", "mean_a", "mean_b", "mean_difference", "ci_low", "ci_high", "margin", "p_t", "p_holm", "p_wilcoxon", "verdict"]].to_string(index=False, float_format=lambda value: f"{value:.4f}"))
    print(f"{len(paired)} rows, {len(across)} mixed models")
    print("PAIRED_REVISION_DONE")


if __name__ == "__main__":
    main()
