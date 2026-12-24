"""Numbers and tables of the paper, written as LaTeX from the tables of results/.

Every number of the manuscript is read by LaTeX from paper/numbers.tex, which this
script writes, so no number is typed by hand. It computes nothing on the EEG: it
formats the statistics of group_stats.py, posthoc_review.py and paired_revision.py and
the summaries of make_tables.py and qc_table.py, for the variant with an average
reference before clean_rawdata (the pipeline as written, key prefix "w.") and for the
variant without it (key prefix "n.").

Writes:
    paper/numbers.tex                  one \\setnum{key}{value} per number
    paper/tables/experiment_<name>.tex one table per experiment (first variant)
    paper/tables/paired_decoding.tex   the two decoders per experiment, both variants,
                                       with the margin and the verdict (post hoc)
    paper/tables/primary.tex           the planned EEGNet score (one seed) and the ERP
                                       effect over its error, both variants
    paper/tables/artifacts.tex         blink, high-frequency power and signal removed
                                       per type of recording, both variants

In the manuscript, \\num{w.c.eegnet.ERN.diff} prints a value and shows the key in bold
when it does not exist.

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python make_paper_numbers.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import study

RESULTS = study.REPO / "results"
PAPER = study.REPO / "paper"
EXPERIMENTS = list(study.EXPERIMENTS)
TASKS = ["flankers", "MMN", "N170", "N2pc", "N400", "P3"]
SUFFIX = {"w": "", "n": "_noreference"}
# outcome of the statistics tables, short name in the keys, digits after the point
OUTCOMES = {
    "EEGNet balanced accuracy": ("eegnet", 3),
    "time-resolved accuracy after the baseline": ("sliding", 3),
    "ERP effect over its measurement error": ("erpsme", 2),
    "ERP effect (microvolts)": ("erpuv", 2),
    "ERP measurement error (microvolts)": ("sme", 2),
    "residual blink ratio": ("blink", 2),
    "residual horizontal eye movement ratio": ("heog", 2),
    "residual high-frequency power (dB)": ("hf", 2),
    "signal removed": ("removed", 2),
    "signal removed, median over channels": ("removedmedian", 2),
    "blink amplitude after cleaning (microvolts)": ("blinkuv", 1),
    "high-frequency power after cleaning (dB)": ("hfafter", 1),
    "line noise at 60 Hz after cleaning (dB)": ("line", 2),
    "EEGNet accuracy from the removed signal": ("removedeegnet", 3),
    "time-resolved accuracy from the removed signal": ("removedsliding", 3),
}
COMPARISON = {"controlled": "c", "native": "nat"}
# comparisons of the post hoc arm without rejection of data (run_nativeica.py), short name
NOREJECTION = {"norejection": "m", "icanorejection_filtered": "icaf", "gedainative_filtered": "gedaif"}
# the two variants of the shared preprocessing, as the tables name them
VARIANT_TITLE = {"w": "With the early average reference (before clean\\_rawdata)", "n": "Without the early average reference (recording reference before clean\\_rawdata)"}
# analyses of paired_revision.py: key, and the verdicts against the margin
VERDICTS = {"not substantially different": "same", "substantially lower": "lower", "substantially higher": "higher", "undetermined": "open"}
VERDICT_IN_TABLE = {"not substantially different": "not different", "substantially lower": "GEDAI lower", "substantially higher": "GEDAI higher", "undetermined": "undetermined"}
NUMBER_WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
# channels of the high-frequency measure (docs/parameters.md section 9.3)
PERIPHERAL = {"FP1", "FP2", "F7", "F8", "C5", "C6", "P7", "P8", "P9", "P10", "O1", "O2"}


def number(value: float, digits: int, sign: bool = False) -> str:
    """A number with a fixed count of decimals, with a true minus sign in LaTeX."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "n/a"
    text = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    if float(text) == 0:
        text = text.replace("-", "").replace("+", "")
    return text.replace("-", "$-$")


def p_value(value: float) -> str:
    if value is None or np.isnan(value):
        return "n/a"
    return "< 0.001" if value < 0.001 else f"{value:.3f}"


def p_text(value: float) -> str:
    """A p value with its sign of relation, to follow the letter p in a sentence."""
    if value is None or np.isnan(value):
        return "not available"
    return "< 0.001" if value < 0.001 else f"= {value:.3f}"


def name_list(names: list[str]) -> str:
    """Names in a sentence: "A", "A and B", "A, B and C", or "no experiment"."""
    names = [str(name) for name in names]
    if not names:
        return "no experiment"
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def unsigned(out: dict[str, str], key: str, difference: float, low: float, high: float, digits: int) -> None:
    """The size of a difference without its sign, for sentences that say the direction
    in words. The interval is given only when it does not cross zero."""
    out[f"{key}.absdiff"] = number(abs(difference), digits)
    crosses = "\\textbf{??interval crosses zero??}"
    out[f"{key}.abslo"] = number(min(abs(low), abs(high)), digits) if low * high > 0 else crosses
    out[f"{key}.abshi"] = number(max(abs(low), abs(high)), digits) if low * high > 0 else crosses


def read(variant: str, name: str, folder: str = "tables") -> pd.DataFrame | None:
    file = RESULTS / f"{folder}{SUFFIX[variant]}" / name
    return pd.read_csv(file) if file.exists() else None


def variant_numbers(variant: str) -> dict[str, str]:
    """All the numbers of one variant."""
    out: dict[str, str] = {}
    paired = read(variant, "stats_paired.csv")
    across = read(variant, "stats_across.csv")
    if paired is None:
        return out
    for _, row in paired.iterrows():
        if row["outcome"] not in OUTCOMES or row["comparison"] not in COMPARISON:
            continue
        short, digits = OUTCOMES[row["outcome"]]
        key = f"{variant}.{COMPARISON[row['comparison']]}.{short}.{row['group']}"
        out[f"{key}.n"] = str(int(row["n"]))
        out[f"{key}.a"] = number(row["mean_a"], digits)
        out[f"{key}.b"] = number(row["mean_b"], digits)
        out[f"{key}.diff"] = number(row["mean_difference"], digits, sign=True)
        out[f"{key}.lo"] = number(row["ci_low"], digits, sign=True)
        out[f"{key}.hi"] = number(row["ci_high"], digits, sign=True)
        out[f"{key}.dz"] = number(row["cohen_dz"], 2, sign=True)
        out[f"{key}.p"] = p_value(row["p_t"])
        out[f"{key}.pt"] = p_text(row["p_t"])
        unsigned(out, key, row["mean_difference"], row["ci_low"], row["ci_high"], digits)
        out[f"{key}.pw"] = p_value(row["p_wilcoxon"])
        out[f"{key}.ph"] = p_value(row["p_holm"])
        out[f"{key}.nbh"] = str(int(row["n_b_higher"]))
        out[f"{key}.nah"] = str(int(row["n_a_higher"]))
        if short in ("erpuv", "sme") and row["mean_a"] != 0:  # size of the change relative to arm A, in percent
            out[f"{key}.relpct"] = number(100 * abs(row["mean_difference"]) / abs(row["mean_a"]), 0)
    # per outcome and comparison: the range of the differences, the count after Holm
    for (outcome, comparison), part in paired.groupby(["outcome", "comparison"]):
        if outcome not in OUTCOMES or comparison not in COMPARISON:
            continue
        short, digits = OUTCOMES[outcome]
        key = f"{variant}.{COMPARISON[comparison]}.{short}"
        out[f"{key}.mindiff"] = number(part["mean_difference"].min(), digits, sign=True)
        out[f"{key}.maxdiff"] = number(part["mean_difference"].max(), digits, sign=True)
        out[f"{key}.nsig"] = str(int((part["p_holm"] < 0.05).sum()))
        significant = part[part["p_holm"] < 0.05]
        out[f"{key}.siglower"] = name_list(significant.loc[significant["mean_difference"] < 0, "group"])
        out[f"{key}.sighigher"] = name_list(significant.loc[significant["mean_difference"] > 0, "group"])
        out[f"{key}.largestdrop"] = number(abs(part["mean_difference"].min()), digits) if part["mean_difference"].min() < 0 else "\\textbf{??no drop??}"
        out[f"{key}.ngroups"] = str(len(part))
        out[f"{key}.mina"] = number(part["mean_a"].min(), digits)
        out[f"{key}.maxa"] = number(part["mean_a"].max(), digits)
        out[f"{key}.minb"] = number(part["mean_b"].min(), digits)
        out[f"{key}.maxb"] = number(part["mean_b"].max(), digits)
        # without correction: counts by test, and the groups whose interval excludes zero
        out[f"{key}.nsigt"] = str(int((part["p_t"] < 0.05).sum()))
        out[f"{key}.nsigw"] = str(int((part["p_wilcoxon"] < 0.05).sum()))
        out[f"{key}.pwmin"] = p_value(part["p_wilcoxon"].min())
        out[f"{key}.pwmax"] = p_value(part["p_wilcoxon"].max())
        out[f"{key}.cilower"] = name_list(part.loc[part["ci_high"] < 0, "group"])
        out[f"{key}.cihigher"] = name_list(part.loc[part["ci_low"] > 0, "group"])
        out[f"{key}.ncilower"] = str(int((part["ci_high"] < 0).sum()))
        out[f"{key}.ncihigher"] = str(int((part["ci_low"] > 0).sum()))
        out[f"{key}.nlower"] = str(int((part["mean_difference"] < 0).sum()))
        out[f"{key}.minlo"] = number(part["ci_low"].min(), digits, sign=True)
        out[f"{key}.maxhi"] = number(part["ci_high"].max(), digits, sign=True)
        # mean of each arm over the experiments (or the types of recording): the mean of their means
        out[f"{key}.all.a"] = number(part["mean_a"].mean(), digits)
        out[f"{key}.all.b"] = number(part["mean_b"].mean(), digits)
        if short in ("removed", "removedmedian"):  # shares, in percent
            out[f"{key}.all.apct"] = number(100 * part["mean_a"].mean(), 0)
            out[f"{key}.all.bpct"] = number(100 * part["mean_b"].mean(), 0)
    ranks = read(variant, "stats_revision_wilcoxon.csv")
    if ranks is not None:  # Holm correction of the Wilcoxon tests (paired_revision.py, post hoc)
        for outcome, part in ranks.groupby("outcome"):
            if outcome not in OUTCOMES:
                continue
            key = f"{variant}.c.{OUTCOMES[outcome][0]}"
            for _, row in part.iterrows():
                out[f"{key}.{row['group']}.pwh"] = p_value(row["p_wilcoxon_holm"])
            out[f"{key}.nsigwh"] = str(int((part["p_wilcoxon_holm"] < 0.05).sum()))
    for _, row in across.iterrows():
        if row["outcome"] not in OUTCOMES or row["comparison"] not in COMPARISON:
            continue
        short, digits = OUTCOMES[row["outcome"]]
        key = f"{variant}.{COMPARISON[row['comparison']]}.{short}.all"
        out[f"{key}.diff"] = number(row["mean_difference"], digits, sign=True)
        out[f"{key}.lo"] = number(row["ci_low"], digits, sign=True)
        out[f"{key}.hi"] = number(row["ci_high"], digits, sign=True)
        out[f"{key}.p"] = p_value(row["p_mean_difference"])
        out[f"{key}.pt"] = p_text(row["p_mean_difference"])
        unsigned(out, key, row["mean_difference"], row["ci_low"], row["ci_high"], digits)
        out[f"{key}.pexp"] = p_value(row["p_experiment"])
        out[f"{key}.pexpt"] = p_text(row["p_experiment"])
        for field, column in (("diff3", "mean_difference"), ("lo3", "ci_low"), ("hi3", "ci_high")):
            out[f"{key}.{field}"] = number(row[column], 3, sign=True)
        if short in ("removed", "removedmedian"):  # shares, in percentage points
            for field, column in (("diffpct", "mean_difference"), ("lopct", "ci_low"), ("hipct", "ci_high")):
                out[f"{key}.{field}"] = number(100 * row[column], 1, sign=True)
        out[f"{key}.nbh"] = str(int(row["n_groups_b_higher"]))
        out[f"{key}.ngroups"] = str(int(row["n_groups"]))
        out[f"{key}.nvalues"] = str(int(row["n_values"]))

    # quality of the preprocessing
    quality = read(variant, "recordings_controlled.csv", "qc")
    out[f"{variant}.qc.channels.median"] = number(quality["n_channels_removed"].median(), 0)
    out[f"{variant}.qc.channels.max"] = str(int(quality["n_channels_removed"].max()))
    out[f"{variant}.qc.channels.n8"] = str(int((quality["n_channels_removed"] >= 8).sum()))
    out[f"{variant}.qc.channels.minkept"] = str(int(30 - quality["n_channels_removed"].max()))
    out[f"{variant}.qc.channels.mediankept"] = number(30 - quality["n_channels_removed"].median(), 0)
    names = quality["channels_removed"].fillna("").astype(str).str.split()
    out[f"{variant}.qc.channels.fp"] = str(int(names.apply(lambda found: bool({"FP1", "FP2"} & set(found))).sum()))
    out[f"{variant}.qc.channels.peripheral"] = str(int(names.apply(lambda found: bool(PERIPHERAL & set(found))).sum()))
    out[f"{variant}.qc.rejected.median"] = number(quality["percent_data_rejected"].median(), 0)
    # means next to the medians (asked on December 17, 2026)
    out[f"{variant}.qc.channels.mean"] = number(quality["n_channels_removed"].mean(), 1)
    out[f"{variant}.qc.rejected.mean"] = number(quality["percent_data_rejected"].mean(), 0)
    out[f"{variant}.qc.rejected.min"] = number(quality["percent_data_rejected"].min(), 0)
    out[f"{variant}.qc.rejected.max"] = number(quality["percent_data_rejected"].max(), 0)
    out[f"{variant}.qc.components.total"] = str(int(quality["ica_n_removed"].sum()))
    out[f"{variant}.qc.components.eye"] = str(int(quality["ica_n_removed_eye"].sum()))
    out[f"{variant}.qc.components.muscle"] = str(int(quality["ica_n_removed_muscle"].sum()))
    out[f"{variant}.qc.components.all"] = str(int(quality["ica_n_components"].sum()))
    out[f"{variant}.qc.ica.none"] = str(int((quality["ica_n_removed"] == 0).sum()))
    out[f"{variant}.qc.gedai.broadbandnone"] = str(int((quality["gedai_enova_band0"] == 0).sum()))
    out[f"{variant}.qc.gedai.enova"] = number(quality["gedai_mean_enova"].median(), 2)
    out[f"{variant}.qc.runtime.ica"] = number(quality["ica_seconds"].median(), 1)
    out[f"{variant}.qc.runtime.gedai"] = number(quality["gedai_seconds"].median(), 1)
    out[f"{variant}.qc.picard.max"] = str(int(quality["picard_iterations"].max()))

    artifacts = read(variant, "artifact_measures.csv")
    controlled = artifacts[artifacts["version"] == "gedai"]
    out[f"{variant}.blinks.kept"] = number((controlled["n_blinks_found"] / (controlled["n_samples"] / 256 / 60)).median(), 0)
    out[f"{variant}.blink.undefined"] = str(int(controlled["blink_ratio"].isna().sum()))
    out[f"{variant}.blink.defined"] = str(int(controlled["blink_ratio"].notna().sum()))
    native = artifacts[artifacts["version"] == "nativegedai"]
    out["nat.blinks"] = number((native["n_blinks_found"] / (native["n_samples"] / 256 / 60)).median(), 0)
    out["nat.removed.median"] = number(native["signal_removed"].median(), 2)
    wide = artifacts[artifacts["version"].isin(["ica", "gedai"])].pivot(index=["subject", "task"], columns="version", values="blink_ratio").dropna()
    out[f"{variant}.blink.icabelowhalf"] = str(int((wide["ica"] < 0.5).sum()))
    out[f"{variant}.blink.gedaibelowhalf"] = str(int((wide["gedai"] < 0.5).sum()))

    summary = read(variant, "summary_table.csv")
    if summary is not None:
        for experiment in EXPERIMENTS:
            part = summary[summary["experiment"] == experiment].set_index("measure")
            out[f"{variant}.kept.{experiment}"] = str(int(part.loc["Participants with at least 10 trials per class, of 40", "ica"]))
            if "Trials kept after clean_rawdata (%), median over participants" in part.index:
                out[f"{variant}.trials.{experiment}"] = number(part.loc["Trials kept after clean_rawdata (%), median over participants", "ica"], 0)
            for name, short in (("EEGNet accuracy before cleaning (common stream)", "common"), ("EEGNet accuracy from the two EOG channels alone", "eog")):
                if name in part.index:
                    out[f"{variant}.{short}.{experiment}"] = number(part.loc[name, "ica"], 3)
        eog = summary[summary["measure"] == "EEGNet accuracy from the two EOG channels alone"]["ica"]
        if len(eog):
            out[f"{variant}.eog.min"] = number(eog.min(), 3)
            out[f"{variant}.eog.max"] = number(eog.max(), 3)
        kept = [int(out[f"{variant}.kept.{experiment}"]) for experiment in EXPERIMENTS]
        out[f"{variant}.kept.min"] = str(min(kept))
        out[f"{variant}.kept.max"] = str(max(kept))
        trials = summary[summary["measure"] == "Trials kept after clean_rawdata (%), median over participants"]["ica"]
        out[f"{variant}.trials.min"] = number(trials.min(), 0)
        out[f"{variant}.trials.max"] = number(trials.max(), 0)

    # participants with at least 10 trials per class when no segment is rejected (all trials)
    every = read("w", "erp_measures.csv")
    every = every[(every["version"] == "nativeinput") & every["enough_trials"]].groupby("experiment").size()
    for experiment in EXPERIMENTS:
        out[f"nat.kept.{experiment}"] = str(int(every.get(experiment, 0)))
    out["nat.kept.nall"] = str(int((every.reindex(EXPERIMENTS, fill_value=0) == 40).sum()))

    courses = read(variant, "stats_timecourse.csv")
    if courses is not None:
        for _, row in courses.iterrows():
            key = f"{variant}.{COMPARISON[row['comparison']]}.tsum.{row['experiment']}"
            out[f"{key}.a"] = number(row["tsum_a"], 0)
            out[f"{key}.b"] = number(row["tsum_b"], 0)
            out[f"{key}.diff"] = number(row["tsum_difference"], 0, sign=True)
            out[f"{key}.lo"] = number(row["ci_low"], 0, sign=True)
            out[f"{key}.hi"] = number(row["ci_high"], 0, sign=True)
            out[f"{key}.p"] = p_value(row["smallest_cluster_p_of_difference"])
        for comparison, part in courses.groupby("comparison"):
            excludes_zero = (part["ci_low"] > 0) | (part["ci_high"] < 0)
            out[f"{variant}.{COMPARISON[comparison]}.tsum.excllower"] = name_list(part.loc[part["ci_high"] < 0, "experiment"])
            out[f"{variant}.{COMPARISON[comparison]}.tsum.exclhigher"] = name_list(part.loc[part["ci_low"] > 0, "experiment"])
            out[f"{variant}.{COMPARISON[comparison]}.tsum.nexcl"] = str(int(excludes_zero.sum()))
            out[f"{variant}.{COMPARISON[comparison]}.tsum.ncluster"] = str(int((part["smallest_cluster_p_of_difference"] <= 0.05).sum()))
            out[f"{variant}.{COMPARISON[comparison]}.tsum.clusternames"] = name_list(part.loc[part["smallest_cluster_p_of_difference"] <= 0.05, "experiment"])
            out[f"{variant}.{COMPARISON[comparison]}.tsum.ngroups"] = str(len(part))

    morphology = read(variant, "stats_morphology.csv")
    arms = morphology[(morphology["version_a"] == "ica") & (morphology["version_b"] == "gedai")]
    out[f"{variant}.morph.minr"] = number(arms["correlation"].min(), 3)
    out[f"{variant}.morph.maxrms"] = number(arms["rms_difference_uV"].max(), 2)
    out[f"{variant}.morph.nsmaller"] = str(int((arms["rms_b_uV"] < arms["rms_a_uV"]).sum()))
    for _, row in arms.iterrows():
        out[f"{variant}.morph.{row['experiment']}.shrink"] = number(100 * (1 - row["rms_b_uV"] / row["rms_a_uV"]), 0)

    # group effect size of the ERP effect in each arm (docs/parameters.md section 9.2): mean over
    # participants divided by their standard deviation, in the expected direction
    erp = read(variant, "erp_measures.csv")
    erp = erp[erp["enough_trials"]]
    lower = 0
    for experiment in EXPERIMENTS:
        part = erp[(erp["experiment"] == experiment) & erp["version"].isin(["ica", "gedai"])]
        wide = part.pivot(index="subject", columns="version", values="amplitude_uV").dropna()
        sign = -1.0 if experiment != "P3" else 1.0  # the six other components are negative (group_stats.py)
        size = {arm: sign * wide[arm].mean() / wide[arm].std(ddof=1) for arm in ("ica", "gedai")}
        for arm in size:
            out[f"{variant}.erpdz.{experiment}.{arm}"] = number(size[arm], 2)
        lower += size["gedai"] < size["ica"]
    out[f"{variant}.erpdz.ngedailower"] = str(int(lower))

    correlations = read(variant, "stats_correlation.csv")
    if correlations is not None:
        out[f"{variant}.corr.n"] = str(len(correlations))
        out[f"{variant}.corr.nsig"] = str(int((correlations["p_spearman"] < 0.05).sum()))
        out[f"{variant}.corr.npositive"] = str(int(((correlations["p_spearman"] < 0.05) & (correlations["spearman"] > 0)).sum()))
        out[f"{variant}.corr.max"] = number(correlations["spearman"].abs().max(), 2)
        flanker_blink = correlations["experiment"].isin(["ERN", "LRP"]) & (correlations["artifact_measure"] == "blink_ratio")
        out[f"{variant}.corr.nflankerblink"] = str(int(((correlations["p_spearman"] < 0.05) & flanker_blink).sum()))
        out[f"{variant}.corr.nother"] = str(int(((correlations["p_spearman"] < 0.05) & ~flanker_blink).sum()))

    # post hoc checks of the round of criticism (posthoc_review.py, docs/decisions.md, December 2, 2026)
    posthoc = read(variant, "stats_posthoc_paired.csv")
    if posthoc is not None:
        for _, row in posthoc.iterrows():
            key = f"{variant}.post.{row['contrast']}.{row['score']}.{row['group']}"
            out[f"{key}.n"] = str(int(row["n"]))
            out[f"{key}.diff"] = number(row["mean_difference"], 3, sign=True)
            out[f"{key}.lo"] = number(row["ci_low"], 3, sign=True)
            out[f"{key}.hi"] = number(row["ci_high"], 3, sign=True)
            out[f"{key}.dz"] = number(row["cohen_dz"], 2, sign=True)
            out[f"{key}.p"] = p_value(row["p_t"])
            out[f"{key}.ph"] = p_value(row["p_holm"])
        for (contrast, score), part in posthoc.groupby(["contrast", "score"]):
            key = f"{variant}.post.{contrast}.{score}"
            out[f"{key}.mindiff"] = number(part["mean_difference"].min(), 3, sign=True)
            out[f"{key}.maxdiff"] = number(part["mean_difference"].max(), 3, sign=True)
            out[f"{key}.nlower"] = str(int((part["mean_difference"] < 0).sum()))
            out[f"{key}.ngroups"] = str(len(part))
            out[f"{key}.nsig"] = str(int((part["p_holm"] < 0.05).sum()))
            significant = part[part["p_holm"] < 0.05]
            out[f"{key}.siglower"] = name_list(significant.loc[significant["mean_difference"] < 0, "group"])
            out[f"{key}.sighigher"] = name_list(significant.loc[significant["mean_difference"] > 0, "group"])
        for _, row in read(variant, "stats_posthoc_across.csv").iterrows():
            key = f"{variant}.post.{row['contrast']}.{row['score']}.all"
            out[f"{key}.diff"] = number(row["mean_difference"], 3, sign=True)
            out[f"{key}.lo"] = number(row["ci_low"], 3, sign=True)
            out[f"{key}.hi"] = number(row["ci_high"], 3, sign=True)
            out[f"{key}.pt"] = p_text(row["p_mean_difference"])
            out[f"{key}.pexpt"] = p_text(row["p_experiment"])
            unsigned(out, key, row["mean_difference"], row["ci_low"], row["ci_high"], 3)

    scores = read(variant, "decoding_scores.csv")
    if scores is not None:
        removed = scores[scores["decoded"] & (scores["removed_nothing"] == True)]  # noqa: E712
        out[f"{variant}.removednothing.ica"] = str(int((removed["version"] == "removed_ica").sum()))
        out[f"{variant}.removednothing.gedai"] = str(int((removed["version"] == "removed_gedai").sum()))
        decoded = scores[scores["decoded"]]
        for version in ("nativeinput", "nativegedai", "ica_native", "nativeeog"):
            means = decoded[decoded["version"] == version].groupby("experiment")["eegnet_balanced_accuracy"].mean()
            for experiment, value in means.items():
                out[f"{variant}.{version}.{experiment}"] = number(value, 3)

    leakage = read(variant, "stats_leakage.csv")
    if leakage is not None:
        names = {"ica: leaky minus sealed": "ica", "gedai: leaky minus sealed": "gedai", "leaky: gedai minus ica": "leaky", "sealed: gedai minus ica": "sealed", "leak of gedai minus leak of ica": "both"}
        for _, row in leakage.iterrows():
            key = f"leak.{names[row['contrast']]}"
            out[f"{key}.diff"] = number(row["mean_difference"], 3, sign=True)
            out[f"{key}.lo"] = number(row["ci_low"], 3, sign=True)
            out[f"{key}.hi"] = number(row["ci_high"], 3, sign=True)
            out[f"{key}.p"] = p_value(row["p_t"])
            out[f"{key}.a"] = number(row["mean_a"], 3)
            out[f"{key}.b"] = number(row["mean_b"], 3)
            out["leak.n"] = str(int(row["n"]))
    return out


def revision_numbers(variant: str) -> dict[str, str]:
    """Numbers of paired_revision.py (post hoc, docs/decisions.md, December 11, 2026):
    key r1 for EEGNet with the planned seed, r5 for the mean over the EEGNet seeds, rs
    for the time-resolved decoder."""
    out: dict[str, str] = {}
    paired = read(variant, "stats_revision_paired.csv")
    if paired is None:
        return out
    short = lambda analysis: {"one seed": "r1", "no seed": "rs"}.get(analysis, "r5")  # noqa: E731
    for analysis, part in paired.groupby("analysis", sort=False):
        key = f"{variant}.{short(analysis)}"
        # "108 109": the seeds of the analysis (a single seed is read by pandas as a number)
        seeds = [int(float(seed)) for seed in str(part["seeds"].iloc[0]).split()] if part["seeds"].notna().iloc[0] else []
        out[f"{key}.nseeds"] = NUMBER_WORD.get(max(len(seeds), 1), str(len(seeds)))
        # "109 to 112": the seeds added to the planned one
        added = [seed for seed in seeds if seed != 108]
        out[f"{key}.addedseeds"] = name_list(added) if len(added) < 3 else f"{added[0]} to {added[-1]}"
        out[f"{key}.nadded"] = NUMBER_WORD.get(len(added), str(len(added))) if added else "no"
        for _, row in part.iterrows():
            one = f"{key}.{row['experiment']}"
            out[f"{one}.n"] = str(int(row["n"]))
            out[f"{one}.a"] = number(row["mean_a"], 3)
            out[f"{one}.b"] = number(row["mean_b"], 3)
            out[f"{one}.diff"] = number(row["mean_difference"], 3, sign=True)
            out[f"{one}.lo"] = number(row["ci_low"], 3, sign=True)
            out[f"{one}.hi"] = number(row["ci_high"], 3, sign=True)
            out[f"{one}.dz"] = number(row["cohen_dz"], 2, sign=True)
            out[f"{one}.p"] = p_value(row["p_t"])
            out[f"{one}.ph"] = p_value(row["p_holm"])
            out[f"{one}.pw"] = p_value(row["p_wilcoxon"])
            out[f"{one}.pwh"] = p_value(row["p_wilcoxon_holm"])
            out[f"{one}.margin"] = number(row["margin"], 3)
            out[f"{one}.verdict"] = VERDICT_IN_TABLE[row["verdict"]]
        for verdict, name in VERDICTS.items():
            names = part.loc[part["verdict"] == verdict, "experiment"].tolist()
            out[f"{key}.{name}"] = name_list(names)
            out[f"{key}.n{name}"] = str(len(names))
        out[f"{key}.nsig"] = str(int((part["p_holm"] < 0.05).sum()))
        out[f"{key}.nsigw"] = str(int((part["p_wilcoxon_holm"] < 0.05).sum()))
        out[f"{key}.nsigraw"] = str(int((part["p_t"] < 0.05).sum()))
        out[f"{key}.siglower"] = name_list(part.loc[(part["p_holm"] < 0.05) & (part["mean_difference"] < 0), "experiment"])
        out[f"{key}.sighigher"] = name_list(part.loc[(part["p_holm"] < 0.05) & (part["mean_difference"] > 0), "experiment"])
        out[f"{key}.wsiglower"] = name_list(part.loc[(part["p_wilcoxon_holm"] < 0.05) & (part["mean_difference"] < 0), "experiment"])
        out[f"{key}.wsighigher"] = name_list(part.loc[(part["p_wilcoxon_holm"] < 0.05) & (part["mean_difference"] > 0), "experiment"])
        out[f"{key}.rawlower"] = name_list(part.loc[(part["p_t"] < 0.05) & (part["mean_difference"] < 0), "experiment"])
        out[f"{key}.rawhigher"] = name_list(part.loc[(part["p_t"] < 0.05) & (part["mean_difference"] > 0), "experiment"])
        out[f"{key}.nnegative"] = str(int((part["mean_difference"] < 0).sum()))  # GEDAI below ICA + ICLabel, any size
        out[f"{key}.mindiff"] = number(part["mean_difference"].min(), 3, sign=True)
        out[f"{key}.maxdiff"] = number(part["mean_difference"].max(), 3, sign=True)
        out[f"{key}.minlo"] = number(part["ci_low"].min(), 3, sign=True)
        out[f"{key}.maxhi"] = number(part["ci_high"].max(), 3, sign=True)
        out[f"{key}.minmargin"] = number(part["margin"].min(), 3)
        out[f"{key}.maxmargin"] = number(part["margin"].max(), 3)
        out[f"{key}.all.a"] = number(part["mean_a"].mean(), 3)
        out[f"{key}.all.b"] = number(part["mean_b"].mean(), 3)
    for _, row in read(variant, "stats_revision_across.csv").iterrows():
        key = f"{variant}.{short(row['analysis'])}.all"
        out[f"{key}.diff"] = number(row["mean_difference"], 3, sign=True)
        out[f"{key}.lo"] = number(row["ci_low"], 3, sign=True)
        out[f"{key}.hi"] = number(row["ci_high"], 3, sign=True)
        out[f"{key}.pt"] = p_text(row["p_mean_difference"])
        out[f"{key}.pexpt"] = p_text(row["p_experiment"])
    if not any(key.startswith(f"{variant}.r5.") for key in out):
        # no score with more than one seed yet: the keys of the mean over the seeds hold the planned seed
        out.update({key.replace(f"{variant}.r1.", f"{variant}.r5.", 1): value for key, value in out.items() if key.startswith(f"{variant}.r1.")})
    spread = read(variant, "stats_revision_seeds.csv")
    if spread is not None:  # how much a score moves from one seed to the next
        out[f"{variant}.seedsd.score.min"] = number(spread["sd_over_seeds_of_a_score"].min(), 3)
        out[f"{variant}.seedsd.score.max"] = number(spread["sd_over_seeds_of_a_score"].max(), 3)
        out[f"{variant}.seedsd.diff.min"] = number(spread["sd_over_seeds_of_a_difference"].min(), 3)
        out[f"{variant}.seedsd.diff.max"] = number(spread["sd_over_seeds_of_a_difference"].max(), 3)
    return out


def nativeica_numbers() -> dict[str, str]:
    """Numbers of the post hoc arm ICA + ICLabel without rejection of data (decision entry
    of December 17, 2026), key prefix "nr.": GEDAI minus ICA + ICLabel on the same
    filtered-only data and trials ("nr.m."), and each of the two against these data
    ("nr.icaf.", "nr.gedaif."). Empty as long as the tables of run_nativeica.py do not
    exist. The arm has no clean_rawdata, so it is the same for both variants."""
    out: dict[str, str] = {}
    file = RESULTS / "tables" / "nativeica_stats_paired.csv"
    if not file.exists():
        return out
    paired = pd.read_csv(file)
    for _, row in paired.iterrows():
        short, digits = OUTCOMES[row["outcome"]]
        key = f"nr.{NOREJECTION[row['comparison']]}.{short}.{row['group']}"
        out[f"{key}.n"] = str(int(row["n"]))
        out[f"{key}.a"] = number(row["mean_a"], digits)
        out[f"{key}.b"] = number(row["mean_b"], digits)
        out[f"{key}.diff"] = number(row["mean_difference"], digits, sign=True)
        out[f"{key}.lo"] = number(row["ci_low"], digits, sign=True)
        out[f"{key}.hi"] = number(row["ci_high"], digits, sign=True)
        out[f"{key}.p"] = p_value(row["p_t"])
        out[f"{key}.ph"] = p_value(row["p_holm"])
        if "margin" in row and not pd.isna(row["margin"]):
            out[f"{key}.margin"] = number(row["margin"], 3)
    for (comparison, outcome), part in paired.groupby(["comparison", "outcome"]):
        short, digits = OUTCOMES[outcome]
        key = f"nr.{NOREJECTION[comparison]}.{short}"
        out[f"{key}.ngroups"] = str(len(part))
        out[f"{key}.nlower"] = str(int((part["mean_difference"] < 0).sum()))
        out[f"{key}.nhigher"] = str(int((part["mean_difference"] > 0).sum()))
        out[f"{key}.mindiff"] = number(part["mean_difference"].min(), digits, sign=True)
        out[f"{key}.maxdiff"] = number(part["mean_difference"].max(), digits, sign=True)
        for name, column in (("sig", "p_holm"), ("wsig", "p_wilcoxon_holm")):
            significant = part[part[column] < 0.05]
            out[f"{key}.{name}lower"] = name_list(significant.loc[significant["mean_difference"] < 0, "group"])
            out[f"{key}.{name}higher"] = name_list(significant.loc[significant["mean_difference"] > 0, "group"])
        if "verdict" in part and part["verdict"].notna().any():
            for verdict, name in VERDICTS.items():
                groups = list(part.loc[part["verdict"] == verdict, "group"])
                out[f"{key}.n{name}"] = str(len(groups))
                out[f"{key}.{name}"] = name_list(groups)
            out[f"{key}.minmargin"] = number(part["margin"].min(), 3)
            out[f"{key}.maxmargin"] = number(part["margin"].max(), 3)
    for _, row in pd.read_csv(RESULTS / "tables" / "nativeica_stats_across.csv").iterrows():
        short, digits = OUTCOMES[row["outcome"]]
        key = f"nr.{NOREJECTION[row['comparison']]}.{short}.all"
        out[f"{key}.nvalues"] = str(int(row["n_values"]))
        out[f"{key}.nparticipants"] = str(int(row["n_participants"]))
        out[f"{key}.diff"] = number(row["mean_difference"], digits, sign=True)
        out[f"{key}.lo"] = number(row["ci_low"], digits, sign=True)
        out[f"{key}.hi"] = number(row["ci_high"], digits, sign=True)
        out[f"{key}.pt"] = p_text(row["p_mean_difference"])
        out[f"{key}.pexpt"] = p_text(row["p_experiment"])
        out[f"{key}.nbh"] = str(int(row["n_groups_b_higher"]))
        out[f"{key}.ngroups"] = str(int(row["n_groups"]))
        unsigned(out, key, row["mean_difference"], row["ci_low"], row["ci_high"], digits)
    # means over the groups of each side, and shares of the signal as percentages
    for (comparison, outcome), part in paired.groupby(["comparison", "outcome"]):
        short, digits = OUTCOMES[outcome]
        key = f"nr.{NOREJECTION[comparison]}.{short}.all"
        out[f"{key}.a"] = number(part["mean_a"].mean(), digits)
        out[f"{key}.b"] = number(part["mean_b"].mean(), digits)
        if short in ("removed", "removedmedian"):
            out[f"{key}.apct"] = number(100 * part["mean_a"].mean(), 0)
            out[f"{key}.bpct"] = number(100 * part["mean_b"].mean(), 0)
    quality = RESULTS / "qc" / "recordings_nativeica.csv"
    if quality.exists():
        table = pd.read_csv(quality)
        out["nr.qc.n"] = str(len(table))
        out["nr.qc.capped"] = str(int(table["rank_capped"].sum()))
        out["nr.qc.rank"] = name_list(sorted(table["rank"].unique()))
        out["nr.qc.components"] = str(int(table["n_components"].sum()))
        out["nr.qc.flagged"] = str(int(table["n_removed"].sum()))
        out["nr.qc.eye"] = str(int(table["n_removed_eye"].sum()))
        out["nr.qc.muscle"] = str(int(table["n_removed_muscle"].sum()))
        out["nr.qc.none"] = str(int((table["n_removed"] == 0).sum()))
        out["nr.qc.flagged.median"] = number(table["n_removed"].median(), 0)
        out["nr.qc.removed.median"] = number(table["signal_removed"].median(), 2)
        out["nr.qc.runtime"] = number(table["seconds_total"].median(), 1)
    return out


def experiment_table(experiment: str) -> str:
    """LaTeX table of one experiment, variant with the early average reference."""
    summary = read("w", "summary_table.csv")
    part = summary[summary["experiment"] == experiment]
    digits = {"decoding": 3, "control": 3, "signal detection": 2, "artifacts": 2, "signal loss": 2, "data loss": 0, "runtime": 1}
    lines = [
        "\\begin{table}[p]",
        "\\centering\\scriptsize\\setlength{\\tabcolsep}{4pt}",
        f"\\caption{{\\textbf{{{experiment}: all measures for both methods, with the early average reference.}} Values are means over participants (or over recordings for the artifact, signal loss and runtime rows). The difference is GEDAI minus ICA + ICLabel with its 95\\% bootstrap interval. $d_z$ is Cohen's effect size for paired values. $p$ is from the paired $t$-test, with the Holm-corrected value in parentheses. The T-sum row is a group statistic, so it has no $d_z$. One value in the middle of the two method columns is the same for both methods.}}",
        f"\\label{{tab:{experiment}}}",
        "\\begin{tabular}{p{6.3cm}rrrlrl}",
        "\\toprule",
        "Measure & $n$ & ICA & GEDAI & Difference [95\\% CI] & $d_z$ & $p$ (Holm) \\\\",
        "\\midrule",
    ]
    order = ["decoding", "signal detection", "artifacts", "signal loss", "data loss", "runtime", "control"]
    part = part.assign(rank=part["kind"].map(order.index)).sort_values("rank", kind="stable")
    kind = None
    for _, row in part.iterrows():
        if row["kind"] != kind:
            kind = row["kind"]
            lines.append(f"\\multicolumn{{7}}{{l}}{{\\textit{{{kind.capitalize()}}}}} \\\\")
        d = digits[row["kind"]]
        if "T-sum" in row["measure"] or row["measure"].startswith("Recordings in which"):
            d = 0
        name = row["measure"].replace("%", "\\%").replace("_", "\\_")
        has_difference = not np.isnan(row.get("difference", np.nan)) and not np.isnan(row.get("ci_low", np.nan))
        if row["ica"] == row["gedai"] and not has_difference:
            values = f"\\multicolumn{{2}}{{c}}{{{number(row['ica'], d)}}}"
        else:
            values = f"{number(row['ica'], d)} & {number(row['gedai'], d)}"
        difference = f"{number(row['difference'], d, sign=True)} [{number(row['ci_low'], d, sign=True)}, {number(row['ci_high'], d, sign=True)}]" if has_difference else ""
        dz = number(row["cohen_dz"], 2, sign=True) if not np.isnan(row.get("cohen_dz", np.nan)) else ""
        p = f"{p_value(row['p'])} ({p_value(row['p_holm'])})" if not np.isnan(row.get("p", np.nan)) else ""
        lines.append(f"{name} & {int(row['n'])} & {values} & {difference} & {dz} & {p} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def paired_table(numbers: dict[str, str], blocks: list[tuple[str, str]], groups: list[str], group_title: str, verdict: bool = False) -> str:
    """LaTeX table of paired comparisons, both variants: one block per outcome (key
    after the variant, name), one row per experiment or type of recording, with the
    paired t-test and the Wilcoxon test (Holm-corrected values in parentheses) and,
    for the decoders, the margin and the verdict of paired_revision.py."""
    columns = 10 if verdict else 8
    head = f"{group_title} & $n$ & ICA & GEDAI & Difference [95\\% CI] & $d_z$ & $p$, $t$-test (Holm) & $p$, Wilcoxon (Holm)"
    lines = [
        "\\begin{tabular}{lrrrlrll" + ("rl" if verdict else "") + "}",
        "\\toprule",
        head + (" & Margin & Verdict" if verdict else "") + " \\\\",
        "\\midrule",
    ]
    for variant, title in VARIANT_TITLE.items():
        if not any(f"{variant}.{key}.{groups[-1]}.n" in numbers for key, _ in blocks):
            continue
        lines.append(f"\\multicolumn{{{columns}}}{{l}}{{\\textbf{{{title}}}}} \\\\")
        for block, name in blocks:
            lines.append(f"\\multicolumn{{{columns}}}{{l}}{{\\textit{{{name}}}}} \\\\")
            for group in groups:
                key = f"{variant}.{block}.{group}"
                if f"{key}.n" not in numbers:
                    continue
                g = lambda field: numbers.get(f"{key}.{field}", "n/a")  # noqa: E731
                line = f"{group} & {g('n')} & {g('a')} & {g('b')} & {g('diff')} [{g('lo')}, {g('hi')}] & {g('dz')} & {g('p')} ({g('ph')}) & {g('pw')} ({g('pwh')})"
                lines.append(line + (f" & {g('margin')} & {g('verdict')}" if verdict else "") + " \\\\")
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


def main() -> None:
    numbers: dict[str, str] = {}
    for variant in SUFFIX:
        numbers.update(variant_numbers(variant))
        numbers.update(revision_numbers(variant))
    numbers.update(nativeica_numbers())
    # Fixed bibliographic snapshot, independent of the EEG results.
    citations = pd.read_csv(study.REPO / "env" / "gedai_citations_20261223.csv")
    numbers["gedai.citations"] = str(citations["citing_work"].nunique())
    (PAPER / "tables").mkdir(parents=True, exist_ok=True)
    lines = ["% Written by code/python/make_paper_numbers.py from the tables of results/. Do not edit."]
    lines += [f"\\setnum{{{key}}}{{{value}}}" for key, value in sorted(numbers.items())]
    (PAPER / "numbers.tex").write_text("\n".join(lines) + "\n")
    for experiment in EXPERIMENTS:
        (PAPER / "tables" / f"experiment_{experiment}.tex").write_text(experiment_table(experiment))
    several = numbers.get("w.r5.nseeds", "one") != "one"
    decoders = [("r5", f"EEGNet balanced accuracy, mean of {numbers.get('w.r5.nseeds', 'one')} training seed{'s' if several else ''}"), ("rs", "Time-resolved accuracy, mean after the baseline")]
    (PAPER / "tables" / "paired_decoding.tex").write_text(paired_table(numbers, decoders, EXPERIMENTS, "Experiment", verdict=True))
    planned = [("c.eegnet", "EEGNet balanced accuracy, planned training seed"), ("c.erpsme", "ERP effect divided by its measurement error"), ("c.erpuv", "ERP effect ($\\mu$V)")]
    (PAPER / "tables" / "primary.tex").write_text(paired_table(numbers, planned, EXPERIMENTS, "Experiment"))
    artifacts = [("c.removedmedian", "Share of the signal removed, median channel"), ("c.blink", "Residual blink ratio"), ("c.hf", "Power between 70 and 110 Hz (dB relative to before cleaning)")]
    (PAPER / "tables" / "artifacts.tex").write_text(paired_table(numbers, artifacts, TASKS, "Recording"))
    print(f"{len(numbers)} numbers, {len(EXPERIMENTS)} experiment tables, 3 tables of paired comparisons")
    print("MAKE_PAPER_NUMBERS_DONE")


if __name__ == "__main__":
    main()
