"""Paired statistics of the study (docs/parameters.md section 13).

Reads the tables of results/tables/ written by run_decoding.py --collect, run_erp.py
and run_artifacts.py, and writes:
    stats_paired.csv        per outcome and experiment (or recording type): arm B (GEDAI)
                            minus arm A (ICA and ICLabel), bootstrap interval, Cohen's
                            dz, paired t-test, Wilcoxon test, Holm inside each primary
                            outcome
    stats_timecourse.csv    per experiment: T-sum of each arm, bootstrap interval of
                            their difference, cluster test of the difference
    stats_across.csv        per outcome: mixed model across the experiments
    stats_morphology.csv    per experiment: correlation and root mean square difference
                            of the grand-average difference waves of two versions
    stats_leakage.csv       leakage test on N170 (after run_leakage.py --collect)
    stats_correlation.csv   per experiment: across participants, the decoding difference
                            of the two arms against the difference of their residual
                            artifact measures (control of section 8.5)

Comparisons: "controlled" (gedai against ica, same trials) and "native" (nativegedai
against ica_native for the decoding, nativegedai against ica for the ERP measure and
for the artifact levels after cleaning, each on its own kept data).

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python group_stats.py --jobs 8
    python group_stats.py --skip-timecourses   # everything but the time courses, in seconds

It runs on the tables that exist: without decoding_scores.csv the decoding outcomes,
the time courses and the correlations are left out and the run says so.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from joblib import Parallel, delayed
from scipy import ndimage, stats
from statsmodels.stats.multitest import multipletests

import study

TABLES = study.TABLES
N_BOOTSTRAP = 20000  # draws over participants, section 13
N_BOOTSTRAP_TSUM = 2000
N_PERMUTATIONS = 1024
NEGATIVE_COMPONENTS = ["ERN", "LRP", "MMN", "N170", "N2pc", "N400"]  # docs/decisions.md, November 27, entry 11
TASK_OF = {name: spec["task"] for name, spec in study.EXPERIMENTS.items()}


def participant_draws(n: int, n_draws: int) -> np.ndarray:
    """Bootstrap indices over n participants. One seed per sample size, so every
    outcome with the same participants uses the same draws."""
    return np.random.default_rng([study.SEED, n, n_draws]).integers(0, n, size=(n_draws, n))


def paired_row(a: np.ndarray, b: np.ndarray) -> dict:
    """Arm B minus arm A across participants."""
    difference = b - a
    n = len(difference)
    means = difference[participant_draws(n, N_BOOTSTRAP)].mean(axis=1)
    spread = difference.std(ddof=1)
    row = {
        "n": n,
        "mean_a": a.mean(),
        "mean_b": b.mean(),
        "mean_difference": difference.mean(),
        "ci_low": np.percentile(means, 2.5),
        "ci_high": np.percentile(means, 97.5),
        "cohen_dz": difference.mean() / spread if spread > 0 else np.nan,
        "n_b_higher": int((difference > 0).sum()),
        "n_a_higher": int((difference < 0).sum()),
    }
    if spread > 0:
        test = stats.ttest_rel(b, a)
        row.update(t=test.statistic, p_t=test.pvalue, p_wilcoxon=stats.wilcoxon(difference).pvalue)
    else:  # all differences equal: no test
        row.update(t=np.nan, p_t=np.nan, p_wilcoxon=np.nan)
    return row


def paired_values(table: pd.DataFrame, key: str, group: str, column: str, version_a: str, version_b: str) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Values of the two versions for the participants that have both."""
    part = table[table[key] == group]
    wide = part[part["version"].isin([version_a, version_b])].pivot(index="subject", columns="version", values=column).dropna()
    if version_a not in wide or version_b not in wide:
        return np.array([]), np.array([]), []
    return wide[version_a].to_numpy(float), wide[version_b].to_numpy(float), list(wide.index)


def sign_flips(n: int, n_permutations: int, tail: int, generator: np.random.RandomState) -> np.ndarray:
    """Sign flips of the permutations after the first one (the data as they are):
    permutations by participants, 1 keeps the sign and 0 flips it.

    The draws are those the study has used from the start (docs/parameters.md section
    8.2: 1,024 permutations, seed of the study), so that the p values do not change:
    all the flips when they are fewer than the number asked, distinct flips drawn as
    whole numbers up to 20 participants, and distinct flips drawn one participant at
    a time above 20. With a two-sided test a flip and its opposite are the same
    permutation: the last participant is left out of the draw, and the whole flip is
    inverted half of the time.
    """
    largest = 2 ** (n - (tail == 0)) - 1
    if largest < n_permutations:
        return np.array([[int(digit) for digit in np.binary_repr(number, n)] for number in range(1, largest + 1)])
    if n <= 20:
        numbers = generator.choice(largest, n_permutations - 1, replace=False)
        return np.array([[int(digit) for digit in np.binary_repr(number + 1, n)] for number in numbers])
    flips = np.zeros((n_permutations - 1, n), int)
    seen = set()
    used = n - (tail == 0)
    count = 0
    while count < n_permutations - 1:
        signs = tuple((generator.uniform(size=used) < 0.5).astype(int))
        if signs not in seen:
            flips[count, :used] = signs
            if tail == 0 and generator.uniform() < 0.5:
                flips[count] = 1 - flips[count]
            seen.add(signs)
            count += 1
    return flips


def cluster_sums(t_values: np.ndarray, threshold: float, tail: int) -> tuple[list[slice], np.ndarray]:
    """Runs of neighbouring time points beyond the threshold and the sum of their t
    values: above it (tail 1), or above it and below its opposite (tail 0)."""
    clusters, sums = [], []
    for beyond in [t_values > threshold] + ([t_values < -threshold] if tail == 0 else []):
        if beyond.any():
            labels, n_labels = ndimage.label(beyond)
            clusters += [found[0] for found in ndimage.find_objects(labels, n_labels)]
            sums.append(ndimage.sum(t_values, labels, index=list(range(1, n_labels + 1))))
    return clusters, np.concatenate(sums) if sums else np.array([])


def cluster_test(x: np.ndarray, tail: int) -> tuple[np.ndarray, list[slice], np.ndarray]:
    """Cluster permutation test of the mean of x against zero over time (Maris and
    Oostenveld, 2007), participants by time points.

    One-sample t value at each time point. Clusters are runs of neighbouring time
    points beyond the t value of p = 0.05 (one-sided for tail 1, two-sided for tail
    0), and the statistic of a cluster is the sum of its t values. The null
    distribution is the largest cluster sum (by size, with its sign) of 1,024
    permutations that flip the sign of whole participants, the data as they are
    being the first. The p value of a cluster is the share of permutations whose
    statistic reaches its own. Returns the t values, the clusters and their p values.
    """

    def t_statistic(values: np.ndarray) -> np.ndarray:
        return np.mean(values, axis=0) / np.sqrt(np.var(values, axis=0, ddof=1) / values.shape[0])

    x = np.array(x, dtype=float)
    n = x.shape[0]
    threshold = float(-stats.t.ppf(0.05 / (1 + (tail == 0)), n - 1))
    t_values = t_statistic(x)
    clusters, sums = cluster_sums(t_values, threshold, tail)
    if not clusters:
        return t_values, [], np.array([])
    null = [sums.max() if tail == 1 else np.abs(sums).max()]
    for flip in sign_flips(n, N_PERMUTATIONS, tail, np.random.RandomState(study.SEED)):
        _, permuted = cluster_sums(t_statistic(x * (2 * flip[:, np.newaxis] - 1)), threshold, tail)
        null.append(permuted[np.argmax(np.abs(permuted))] if len(permuted) else 0.0)
    null = np.array(null)
    if tail == 1:
        p_values = np.array([np.mean(null >= value) for value in sums])
    else:
        p_values = np.array([np.mean(np.abs(null) >= abs(value)) for value in sums])
    return t_values, clusters, p_values


def tsum(x: np.ndarray, tail: int = 1) -> float:
    """Sum of the t values over the clusters with p at or below 0.05 (0 when none)."""
    t_values, clusters, p_values = cluster_test(x, tail)
    return float(sum(t_values[cluster].sum() for cluster, p in zip(clusters, p_values) if p <= 0.05))


def timecourse_row(experiment: str, comparison: str, version_a: str, version_b: str, table: pd.DataFrame | None = None) -> dict | None:
    """Group analysis of the time-resolved decoding of one experiment. The time
    courses are read from the table of the experiment, or taken from `table` when it
    is given (run_nativeica.py, which adds the versions of its own table)."""
    if table is None:
        file = TABLES / f"decoding_timecourses_{experiment}.csv"
        if not file.exists():
            return None
        table = pd.read_csv(file)
    times = wave_columns(table)
    a = table[table["version"] == version_a].set_index("subject")[times]
    b = table[table["version"] == version_b].set_index("subject")[times]
    subjects = sorted(set(a.index) & set(b.index))
    if len(subjects) < 3:
        return None
    xa, xb = a.loc[subjects].to_numpy(float), b.loc[subjects].to_numpy(float)
    draws = participant_draws(len(subjects), N_BOOTSTRAP_TSUM)
    differences = np.array([tsum(xb[index] - 0.5) - tsum(xa[index] - 0.5) for index in draws])
    t_values, clusters, p_values = cluster_test(xb - xa, tail=0)
    time_values = np.array([float(value) for value in times])
    significant = [f"{time_values[cluster][0]:.3f} to {time_values[cluster][-1]:.3f} s (p = {p:.4f}, sum of t {t_values[cluster].sum():.1f})" for cluster, p in zip(clusters, p_values) if p <= 0.05]
    tsum_a, tsum_b = tsum(xa - 0.5), tsum(xb - 0.5)
    return {
        "comparison": comparison,
        "experiment": experiment,
        "n": len(subjects),
        "tsum_a": tsum_a,
        "tsum_b": tsum_b,
        "tsum_difference": tsum_b - tsum_a,
        "ci_low": np.percentile(differences, 2.5),
        "ci_high": np.percentile(differences, 97.5),
        "smallest_cluster_p_of_difference": float(np.min(p_values)) if len(p_values) else np.nan,
        "clusters_of_difference": "; ".join(significant),
    }


def checked_reml(design):
    """Check the optimum for the post hoc ICA arm (December 23 decision).

    A convergence flag alone missed a better fit for ERP amplitude. Use the
    restricted log likelihood only, keeping the first fit for numerical ties.
    """
    best = None
    for method in (None, ["powell"]):
        try:
            fit = design.fit(reml=True, method=method)
            if not fit.converged or not np.isfinite(fit.llf):
                continue
        except np.linalg.LinAlgError:
            continue
        if best is None or fit.llf > best.llf + 1e-6:
            best = fit
    if best is None:
        raise RuntimeError("No converged mixed model with finite restricted log likelihood")
    return best


def mixed_model(rows: pd.DataFrame, key: str, *, verify_fit: bool = False) -> dict:
    """Mixed model of the participant differences: random intercept per participant,
    the experiment as a fixed factor with sum-to-zero coding, so that the intercept is
    the mean difference over the experiments."""
    design = smf.mixedlm(f"difference ~ C({key}, Sum)", rows, groups=rows["subject"])
    model = checked_reml(design) if verify_fit else design.fit(reml=True)
    if not model.converged:  # original fallback for the earlier analyses
        model = design.fit(reml=True, method=["powell"])
    names = [name for name in model.params.index if name.startswith(f"C({key}")]
    factor = model.wald_test(np.eye(len(model.params))[[list(model.params.index).index(name) for name in names]], scalar=True)
    return {
        "n_participants": rows["subject"].nunique(),
        "n_values": len(rows),
        "mean_difference": model.params["Intercept"],
        "ci_low": model.conf_int().loc["Intercept", 0],
        "ci_high": model.conf_int().loc["Intercept", 1],
        "p_mean_difference": model.pvalues["Intercept"],
        "p_experiment": float(factor.pvalue),
        "converged": bool(model.converged),
    }


def wave_columns(table: pd.DataFrame) -> list[str]:
    """Columns of a time-course table that hold the time points, in the order of time
    (the cluster test takes neighbouring columns for neighbouring time points)."""
    return study.time_columns(table)


def morphology_rows(experiments: list[str], comparisons: list[tuple[str, str, str]]) -> list[dict]:
    """Grand-average difference wave of two versions over the whole epoch, on the
    participants that have both: correlation over the time points and root mean square
    difference (section 9.2). Descriptive, no test."""
    rows = []
    for experiment in experiments:
        file = TABLES / f"erp_waves_{experiment}.csv"
        if not file.exists():
            continue
        table = pd.read_csv(file)
        times = wave_columns(table)
        for comparison, version_a, version_b in comparisons:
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


def correlation_rows(decoding_table: pd.DataFrame, artifacts: pd.DataFrame, experiments: list[str]) -> list[dict]:
    """Across participants, per experiment: the decoding difference of the two arms
    (gedai minus ica) against the difference of their residual artifact measures in the
    recording of that experiment (section 8.5). Spearman first, Pearson next to it
    (docs/decisions.md, November 27, statistics code, entry 2). Descriptive: 42
    correlations, no correction."""
    rows = []
    for experiment in experiments:
        for score in ("eegnet_balanced_accuracy", "sliding_mean_after_baseline"):
            a, b, subjects = paired_values(decoding_table, "experiment", experiment, score, "ica", "gedai")
            decoding_difference = pd.Series(b - a, index=subjects, name="decoding")
            for measure in ("blink_ratio", "heog_r2_ratio", "hf_db_re_before"):
                a, b, subjects = paired_values(artifacts, "task", TASK_OF[experiment], measure, "ica", "gedai")
                artifact_difference = pd.Series(b - a, index=subjects, name="artifact")
                both = pd.concat([decoding_difference, artifact_difference], axis=1, join="inner").dropna()
                if len(both) < 5 or both["decoding"].std() == 0 or both["artifact"].std() == 0:
                    continue
                spearman = stats.spearmanr(both["decoding"], both["artifact"])
                pearson = stats.pearsonr(both["decoding"], both["artifact"])
                rows.append(
                    {
                        "experiment": experiment,
                        "decoding_score": score,
                        "artifact_measure": measure,
                        "n": len(both),
                        "spearman": spearman.statistic,
                        "p_spearman": spearman.pvalue,
                        "pearson": pearson.statistic,
                        "p_pearson": pearson.pvalue,
                    }
                )
    return rows


def leakage_rows() -> list[dict]:
    """Leakage test on N170 (section 11): leaky minus sealed in each arm, the difference
    between the arms in each condition, and the difference of the two leaks."""
    file = TABLES / "leakage_scores.csv"
    if not file.exists():
        return []
    table = pd.read_csv(file)
    wide = table[table["decoded"]].pivot(index="subject", columns=["arm", "condition"], values="balanced_accuracy").dropna()
    if len(wide) < 3:
        return []
    score = {key: wide[key].to_numpy(float) for key in wide.columns}
    rows = [{"contrast": f"{arm}: leaky minus sealed", **paired_row(score[arm, "sealed"], score[arm, "leaky"])} for arm in ("ica", "gedai")]
    rows += [{"contrast": f"{condition}: gedai minus ica", **paired_row(score["ica", condition], score["gedai", condition])} for condition in ("leaky", "sealed")]
    leak = {arm: score[arm, "leaky"] - score[arm, "sealed"] for arm in ("ica", "gedai")}
    rows.append({"contrast": "leak of gedai minus leak of ica", **paired_row(leak["ica"], leak["gedai"])})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--skip-timecourses", action="store_true", help="leave out the group analysis of the time courses, which takes about an hour")
    arguments = parser.parse_args()

    decoding_table = None
    if (TABLES / "decoding_scores.csv").exists():
        decoding_table = pd.read_csv(TABLES / "decoding_scores.csv")
        decoding_table = decoding_table[decoding_table["decoded"]]
    else:
        print("no decoding_scores.csv: decoding outcomes, time courses and correlations left out")
    erp = pd.read_csv(TABLES / "erp_measures.csv")
    erp = erp[erp["enough_trials"]].copy()
    sign = np.where(erp["experiment"].isin(NEGATIVE_COMPONENTS), -1.0, 1.0)
    erp["effect_over_sme"] = sign * erp["amplitude_over_sme"]
    erp["effect_uV"] = sign * erp["amplitude_uV"]
    artifacts = pd.read_csv(TABLES / "artifact_measures.csv")
    experiments = list(study.EXPERIMENTS)
    tasks = list(dict.fromkeys(TASK_OF.values()))

    # outcome, primary or secondary, table, key column, groups, value column, comparisons (name, version A, version B)
    controlled = [("controlled", "ica", "gedai")]
    native_levels = controlled + [("native", "ica", "nativegedai")]  # each pipeline on its own kept data
    outcomes = [
        ("EEGNet balanced accuracy", "primary", decoding_table, "experiment", experiments, "eegnet_balanced_accuracy", controlled + [("native", "ica_native", "nativegedai")]),
        ("time-resolved accuracy after the baseline", "primary", decoding_table, "experiment", experiments, "sliding_mean_after_baseline", controlled + [("native", "ica_native", "nativegedai")]),
        ("ERP effect over its measurement error", "primary", erp, "experiment", experiments, "effect_over_sme", controlled + [("native", "ica", "nativegedai")]),
        ("residual blink ratio", "primary", artifacts, "task", tasks, "blink_ratio", controlled),
        ("residual high-frequency power (dB)", "primary", artifacts, "task", tasks, "hf_db_re_before", controlled),
        ("ERP effect (microvolts)", "secondary", erp, "experiment", experiments, "effect_uV", controlled + [("native", "ica", "nativegedai")]),
        ("ERP measurement error (microvolts)", "secondary", erp, "experiment", experiments, "sme_uV", controlled + [("native", "ica", "nativegedai")]),
        ("residual horizontal eye movement ratio", "secondary", artifacts, "task", tasks, "heog_r2_ratio", controlled),
        ("signal removed", "secondary", artifacts, "task", tasks, "signal_removed", controlled),
        ("signal removed, median over channels", "secondary", artifacts, "task", tasks, "signal_removed_median_channel", controlled),
        ("blink amplitude after cleaning (microvolts)", "secondary", artifacts, "task", tasks, "blink_uV_after", native_levels),
        ("high-frequency power after cleaning (dB)", "secondary", artifacts, "task", tasks, "hf_power_db_after", native_levels),
        ("line noise at 60 Hz after cleaning (dB)", "secondary", artifacts, "task", tasks, "line_db_after", native_levels),
        ("EEGNet accuracy from the removed signal", "control", decoding_table, "experiment", experiments, "eegnet_balanced_accuracy", [("controlled", "removed_ica", "removed_gedai")]),
        ("time-resolved accuracy from the removed signal", "control", decoding_table, "experiment", experiments, "sliding_mean_after_baseline", [("controlled", "removed_ica", "removed_gedai")]),
    ]
    paired, across = [], []
    for outcome, family, table, key, groups, column, comparisons in outcomes:
        if table is None:
            continue
        for comparison, version_a, version_b in comparisons:
            block, long = [], []
            for group in groups:
                a, b, subjects = paired_values(table, key, group, column, version_a, version_b)
                if len(subjects) < 3:
                    continue
                block.append({"outcome": outcome, "family": family, "comparison": comparison, key: group, "version_a": version_a, "version_b": version_b, **paired_row(a, b)})
                long.extend({"subject": subject, key: group, "difference": value} for subject, value in zip(subjects, b - a))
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
            if len(block) > 1:
                across.append({"outcome": outcome, "family": family, "comparison": comparison, "n_groups_b_higher": sum(row["mean_difference"] > 0 for row in block), "n_groups": len(block), **mixed_model(pd.DataFrame(long), key)})

    paired = pd.DataFrame(paired)
    paired.insert(3, "group", paired["experiment"].fillna(paired["task"]) if "task" in paired else paired["experiment"])
    paired.drop(columns=[column for column in ("experiment", "task") if column in paired]).to_csv(TABLES / "stats_paired.csv", index=False, float_format="%.6g")
    pd.DataFrame(across).to_csv(TABLES / "stats_across.csv", index=False, float_format="%.6g")

    morphology = morphology_rows(experiments, controlled + [("controlled", "common", "ica"), ("controlled", "common", "gedai"), ("native", "ica", "nativegedai")])
    pd.DataFrame(morphology).to_csv(TABLES / "stats_morphology.csv", index=False, float_format="%.6g")
    leakage = leakage_rows()
    if leakage:
        pd.DataFrame(leakage).to_csv(TABLES / "stats_leakage.csv", index=False, float_format="%.6g")
    print(f"{len(paired)} paired comparisons, {len(across)} mixed models, {len(morphology)} morphology rows, {len(leakage)} leakage rows")
    if decoding_table is None:
        print("GROUP_STATS_DONE")
        return

    correlations = correlation_rows(decoding_table, artifacts, experiments)
    pd.DataFrame(correlations).to_csv(TABLES / "stats_correlation.csv", index=False, float_format="%.6g")
    if arguments.skip_timecourses:
        print(f"{len(correlations)} correlations, time courses left out")
        print("GROUP_STATS_DONE")
        return
    jobs = [(experiment, *comparison) for experiment in experiments for comparison in controlled + [("native", "ica_native", "nativegedai")]]
    rows = Parallel(n_jobs=arguments.jobs)(delayed(timecourse_row)(*job) for job in jobs)
    pd.DataFrame([row for row in rows if row is not None]).to_csv(TABLES / "stats_timecourse.csv", index=False, float_format="%.6g")
    print(f"{len(correlations)} correlations, {sum(row is not None for row in rows)} time-course analyses")
    print("GROUP_STATS_DONE")


if __name__ == "__main__":
    main()
