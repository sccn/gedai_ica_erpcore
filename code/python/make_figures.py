"""Figures of the paper, drawn from the tables of results/ (no computation on the EEG).

Reads results/tables/ and results/qc/ (variant with an average reference before
clean_rawdata, the pipeline as written) and, when they exist, results/tables_noreference/
and results/qc_noreference/ (variant without it), and writes
each figure as PDF and PNG in results/figures/:
    figure_data_kept        channels and data removed, participants kept, blinks left
    figure_decoding         accuracy of both arms and their paired difference
    figure_timecourses      time-resolved decoding of both arms, seven experiments
    figure_erp              grand-average difference waves and the ERP measure
    figure_artifacts        residual artifact measures and signal removed, per recording
    figure_native           the two native pipelines
    figure_controls         decoding from the eyes and from the removed signal, leakage
    figure_paired           one point per participant, arm A against arm B (accuracy as
                            the mean over the EEGNet seeds when it exists, ERP)
    figure_artifacts_noreference   the artifact figure for the second variant

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python make_figures.py

Statistics shown are those of group_stats.py (stats_paired.csv) and, for the paired
differences of the two decoders with their margin, of paired_revision.py
(stats_revision_paired.csv, post hoc). The intervals of the
single arms are percentile bootstrap intervals of the mean over participants (5,000
draws), computed here for display only.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import study  # noqa: E402

RESULTS = study.REPO / "results"
FIGURES = RESULTS / "figures"
EXPERIMENTS = list(study.EXPERIMENTS)
TASKS = ["flankers", "MMN", "N170", "N2pc", "N400", "P3"]
SUFFIX = {"written": "", "noreference": "_noreference"}
# the reference of the data when they enter clean_rawdata (average, or that of the recording)
VARIANT_NAME = {"written": "with the early average reference", "noreference": "without it"}
# Okabe and Ito palette (Wong, 2011, Nature Methods), safe for colour-blind readers
BLUE, VERMILION, ORANGE, GREEN, PURPLE, GREY, BLACK = "#0072B2", "#D55E00", "#E69F00", "#009E73", "#CC79A7", "#777777", "#000000"
COLOR = {"ica": BLUE, "gedai": VERMILION, "common": GREY, "nativegedai": ORANGE, "nativeinput": GREY, "ica_native": BLUE, "eog": PURPLE, "removed_ica": BLUE, "removed_gedai": VERMILION}
LABEL = {"ica": "ICA + ICLabel", "gedai": "GEDAI", "common": "before cleaning"}
WIDTH = 7.0  # inches, two columns

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "font.size": 8,
        "axes.titlesize": 8,
        "axes.labelsize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "lines.linewidth": 1.0,
        "legend.frameon": False,
        "pdf.fonttype": 42,
        "savefig.dpi": 300,
    }
)


def table(variant: str, name: str, folder: str = "tables") -> pd.DataFrame | None:
    """One table of a variant, or None when it does not exist."""
    file = RESULTS / f"{folder}{SUFFIX[variant]}" / name
    return pd.read_csv(file) if file.exists() else None


def variants() -> list[str]:
    """The variants whose decoding table exists."""
    return [variant for variant in SUFFIX if (RESULTS / f"tables{SUFFIX[variant]}" / "decoding_scores.csv").exists()]


def mean_interval(values: np.ndarray) -> tuple[float, float, float]:
    """Mean and its 95% percentile bootstrap interval over participants."""
    values = np.asarray(values, dtype=float)
    draws = np.random.default_rng([study.SEED, len(values)]).integers(0, len(values), size=(5000, len(values)))
    means = values[draws].mean(axis=1)
    return values.mean(), np.percentile(means, 2.5), np.percentile(means, 97.5)


def wide(frame: pd.DataFrame, key: str, group: str, column: str, versions: list[str]) -> pd.DataFrame:
    """Values of several versions for the participants that have all of them."""
    part = frame[(frame[key] == group) & frame["version"].isin(versions)]
    return part.pivot(index="subject", columns="version", values=column).reindex(columns=versions).dropna()


def panel_label(axis: plt.Axes, letter: str) -> None:
    axis.text(-0.16, 1.06, letter, transform=axis.transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")


def headroom(axis: plt.Axes, fraction: float) -> None:
    """Room above the data for a legend: the upper limit is raised by a fraction of the range."""
    low, high = axis.get_ylim()
    axis.set_ylim(low, high + fraction * (high - low))


def save(figure: plt.Figure, name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURES / f"{name}.pdf", bbox_inches="tight")
    figure.savefig(FIGURES / f"{name}.png", bbox_inches="tight")
    plt.close(figure)
    print(f"written {name}")


def arms_panel(axis: plt.Axes, scores: pd.DataFrame, column: str, versions: list[str], labels: dict[str, str], markers: dict[str, str]) -> None:
    """Mean and interval of each version per experiment."""
    offsets = np.linspace(-0.22, 0.22, len(versions))
    for offset, version in zip(offsets, versions):
        label = labels[version]
        for position, experiment in enumerate(EXPERIMENTS):
            values = wide(scores, "experiment", experiment, column, versions)
            if len(values) < 3:
                continue
            mean, low, high = mean_interval(values[version].to_numpy())
            axis.errorbar(position + offset, mean, yerr=[[mean - low], [high - mean]], fmt=markers[version], color=COLOR[version], markersize=3.5, capsize=0, elinewidth=0.8, label=label)
            label = None
    axis.axhline(0.5, color=BLACK, linewidth=0.5, linestyle=":")
    axis.set_xticks(range(len(EXPERIMENTS)), EXPERIMENTS)
    axis.set_xlim(-0.6, len(EXPERIMENTS) - 0.4)


def difference_panel(axis: plt.Axes, outcome: str, comparison: str, groups: list[str], show: list[str]) -> None:
    """Paired difference (version B minus version A) with its bootstrap interval, one
    marker per variant. A filled marker is the pipeline as written."""
    offsets = np.linspace(-0.15, 0.15, len(show)) if len(show) > 1 else [0.0]
    for offset, variant in zip(offsets, show):
        stats = table(variant, "stats_paired.csv")
        rows = stats[(stats["outcome"] == outcome) & (stats["comparison"] == comparison)].set_index("group")
        label = VARIANT_NAME[variant]
        for position, group in enumerate(groups):
            if group not in rows.index:
                continue
            row = rows.loc[group]
            axis.errorbar(position + offset, row["mean_difference"], yerr=[[row["mean_difference"] - row["ci_low"]], [row["ci_high"] - row["mean_difference"]]], fmt="o", color=BLACK, markerfacecolor=BLACK if variant == "written" else "white", markersize=3.5, capsize=0, elinewidth=0.8, label=label)
            label = None
    axis.axhline(0, color=BLACK, linewidth=0.5, linestyle=":")
    axis.set_xticks(range(len(groups)), groups)
    axis.set_xlim(-0.6, len(groups) - 0.4)


def revision_rows(variant: str, score: str) -> pd.DataFrame | None:
    """Rows of paired_revision.py for one decoder ("eegnet" or "sliding"), by experiment:
    for EEGNet the analysis with the most seeds."""
    stats = table(variant, "stats_revision_paired.csv")
    if stats is None:
        return None
    rows = stats[stats["score"] == score]
    return rows[rows["n_seeds"] == rows["n_seeds"].max()].set_index("experiment")


def margin_panel(axis: plt.Axes, score: str, show: list[str]) -> None:
    """Paired difference (GEDAI minus ICA + ICLabel) of paired_revision.py with its
    bootstrap interval, one marker per variant, on a grey bar that spans plus or minus
    the margin of that experiment and variant."""
    offsets = np.linspace(-0.17, 0.17, len(show)) if len(show) > 1 else [0.0]
    for offset, variant in zip(offsets, show):
        rows = revision_rows(variant, score)
        label = VARIANT_NAME[variant]
        for position, experiment in enumerate(EXPERIMENTS):
            if experiment not in rows.index:
                continue
            row = rows.loc[experiment]
            axis.bar(position + offset, 2 * row["margin"], bottom=-row["margin"], width=0.3, color=GREY, alpha=0.3, linewidth=0)
            axis.errorbar(position + offset, row["mean_difference"], yerr=[[row["mean_difference"] - row["ci_low"]], [row["ci_high"] - row["mean_difference"]]], fmt="o", color=BLACK, markerfacecolor=BLACK if variant == "written" else "white", markersize=3.5, capsize=0, elinewidth=0.8, label=label)
            label = None
    axis.axhline(0, color=BLACK, linewidth=0.5, linestyle=":")
    axis.set_xticks(range(len(EXPERIMENTS)), EXPERIMENTS)
    axis.set_xlim(-0.6, len(EXPERIMENTS) - 0.4)


def figure_data_kept() -> None:
    """What clean_rawdata removed before the branch, in both variants."""
    figure, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.6))
    shade = {"written": BLACK, "noreference": GREEN}
    present = [variant for variant in SUFFIX if table(variant, "recordings_controlled.csv", "qc") is not None]
    for variant in present:
        quality = table(variant, "recordings_controlled.csv", "qc")
        axes[0, 0].hist(quality["n_channels_removed"], bins=np.arange(-0.5, 20.5), histtype="step", color=shade[variant], label=VARIANT_NAME[variant])
        axes[0, 1].hist(quality["percent_data_rejected"], bins=np.arange(0, 101, 5), histtype="step", color=shade[variant], label=VARIANT_NAME[variant])
    axes[0, 0].set(xlabel="channels removed, of 30", ylabel="recordings", xticks=range(0, 21, 5))
    axes[0, 0].legend()
    axes[0, 1].set(xlabel="data rejected (%)", ylabel="recordings")
    # participants with at least 10 trials in each class
    width = 0.8 / (len(present) + 1)
    for index, variant in enumerate(present):
        erp = table(variant, "erp_measures.csv")
        kept = erp[(erp["version"] == "common") & erp["enough_trials"]].groupby("experiment").size().reindex(EXPERIMENTS, fill_value=0)
        axes[1, 0].bar(np.arange(len(EXPERIMENTS)) + (index - len(present) / 2) * width + width / 2, kept, width=width, color=shade[variant], label=VARIANT_NAME[variant])
    erp = table("written", "erp_measures.csv")
    kept = erp[(erp["version"] == "nativeinput") & erp["enough_trials"]].groupby("experiment").size().reindex(EXPERIMENTS, fill_value=0)
    axes[1, 0].bar(np.arange(len(EXPERIMENTS)) + (len(present) / 2) * width + width / 2, kept, width=width, color=ORANGE, label="all trials (no segment rejected)")
    axes[1, 0].set_xticks(range(len(EXPERIMENTS)), EXPERIMENTS)
    axes[1, 0].set(ylabel="participants with at least\n10 trials in each class, of 40", ylim=(0, 62), yticks=range(0, 41, 10))
    axes[1, 0].legend(ncol=1, loc="upper left", fontsize=6)
    # blinks per minute left in the kept data, against the whole recording
    boxes, names, colors = [], [], []
    for variant in present:
        artifacts = table(variant, "artifact_measures.csv")
        part = artifacts[artifacts["version"] == "gedai"]
        boxes.append(part["n_blinks_found"] / (part["n_samples"] / 256 / 60))
        names.append("kept data,\n" + ("with the early\naverage reference" if variant == "written" else "without it"))
        colors.append(shade[variant])
    part = table("written", "artifact_measures.csv")
    part = part[part["version"] == "nativegedai"]
    boxes.append(part["n_blinks_found"] / (part["n_samples"] / 256 / 60))
    names.append("whole\nrecording")
    colors.append(ORANGE)
    drawn = axes[1, 1].boxplot(boxes, widths=0.5, showfliers=False, patch_artist=True, medianprops={"color": BLACK})
    for patch, color in zip(drawn["boxes"], colors):
        patch.set(facecolor="white", edgecolor=color)
    axes[1, 1].set_xticks(range(1, len(names) + 1), names)
    axes[1, 1].set(ylabel="blinks found per minute")
    for axis, letter in zip(axes.ravel(), "ABCD"):
        panel_label(axis, letter)
    figure.tight_layout()
    save(figure, "figure_data_kept")


def figure_decoding() -> None:
    """Both decoders: the two arms and the common stream (planned seed), and the paired
    difference of the two arms with its margin (paired_revision.py: for EEGNet the mean
    over the seeds when it exists), or the planned difference when that table is absent."""
    show = variants()
    with_margin = all(table(variant, "stats_revision_paired.csv") is not None for variant in show)
    scores = table("written", "decoding_scores.csv")
    scores = scores[scores["decoded"]]
    figure, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.8))
    versions = ["common", "ica", "gedai"]
    markers = {"common": "s", "ica": "o", "gedai": "^"}
    for row, (column, outcome, name, score) in enumerate(
        [
            ("eegnet_balanced_accuracy", "EEGNet balanced accuracy", "EEGNet balanced accuracy", "eegnet"),
            ("sliding_mean_after_baseline", "time-resolved accuracy after the baseline", "time-resolved accuracy\n(mean after the baseline)", "sliding"),
        ]
    ):
        arms_panel(axes[row, 0], scores, column, versions, LABEL, markers)
        axes[row, 0].set(ylabel=name)
        if with_margin:
            margin_panel(axes[row, 1], score, show)
        else:
            difference_panel(axes[row, 1], outcome, "controlled", EXPERIMENTS, show)
        axes[row, 1].set(ylabel="GEDAI minus ICA + ICLabel")
    axes[0, 0].legend(loc="upper right")
    axes[0, 1].set_ylim(-0.06, 0.06)
    axes[1, 1].set_ylim(-0.02, 0.02)
    axes[0, 1].legend(loc="upper left")
    for axis, letter in zip(axes.ravel(), "ABCD"):
        panel_label(axis, letter)
    figure.tight_layout()
    save(figure, "figure_decoding")


def course_panels(kind: str, versions: list[str], name: str, ylabel: str) -> None:
    """Seven panels of group-mean time courses (decoding accuracy or difference wave)."""
    figure, axes = plt.subplots(2, 4, figsize=(WIDTH, 3.6))
    for axis, experiment in zip(axes.ravel(), EXPERIMENTS):
        courses = table("written", f"{kind}_{experiment}.csv")
        times = study.time_columns(courses)
        seconds = np.array([float(value) for value in times])
        subjects = None
        for version in versions:
            part = set(courses.loc[courses["version"] == version, "subject"])
            subjects = part if subjects is None else subjects & part
        subjects = sorted(subjects)
        for version in versions:
            values = courses[courses["version"] == version].set_index("subject").loc[subjects, times].to_numpy(float)
            mean = values.mean(axis=0)
            error = values.std(axis=0, ddof=1) / np.sqrt(len(subjects))
            axis.fill_between(seconds, mean - error, mean + error, color=COLOR[version], alpha=0.2, linewidth=0)
            axis.plot(seconds, mean, color=COLOR[version], linewidth=0.9, label=LABEL[version])
        axis.axvline(0, color=BLACK, linewidth=0.4)
        if kind == "decoding_timecourses":
            axis.axhline(0.5, color=BLACK, linewidth=0.4, linestyle=":")
        else:
            axis.axhline(0, color=BLACK, linewidth=0.4)
            window = study.EXPERIMENTS[experiment]["erp"]["window"]
            axis.axvspan(window[0], window[1], color=GREY, alpha=0.15, linewidth=0)
        axis.set_title(f"{experiment} (n = {len(subjects)})")
        axis.set_xlim(seconds[0], seconds[-1])
    for axis in axes[1]:
        axis.set_xlabel("time (s)")
    axes[0, 3].set_xlabel("time (s)")
    for axis in axes[:, 0]:
        axis.set_ylabel(ylabel)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    axes[1, 3].axis("off")
    axes[1, 3].legend(handles, labels, loc="center")
    figure.tight_layout()
    save(figure, name)


def figure_timecourses() -> None:
    course_panels("decoding_timecourses", ["ica", "gedai"], "figure_timecourses", "balanced accuracy")


def figure_erp() -> None:
    course_panels("erp_waves", ["common", "ica", "gedai"], "figure_erp", "difference wave (µV)")


def side_colors(horizontal: pd.Series, vertical: pd.Series) -> np.ndarray:
    """Colour of each point by its side of the diagonal: the colour of GEDAI above it
    (GEDAI has the larger value), that of ICA + ICLabel below it, grey on it."""
    return np.where(vertical > horizontal, VERMILION, np.where(vertical < horizontal, BLUE, GREY))


def side_counts(axis: plt.Axes, horizontal: pd.Series, vertical: pd.Series, fontsize: float) -> None:
    """Number of points above the diagonal (top left) and below it (bottom right)."""
    axis.text(0.04, 0.97, str(int((vertical > horizontal).sum())), transform=axis.transAxes, color=VERMILION, fontsize=fontsize, va="top", ha="left")
    axis.text(0.96, 0.03, str(int((vertical < horizontal).sum())), transform=axis.transAxes, color=BLUE, fontsize=fontsize, va="bottom", ha="right")


def side_legend(figure: plt.Figure, fontsize: float) -> None:
    """Legend of the two colours, under the panels."""
    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=3, color=color) for color in (VERMILION, BLUE)]
    labels = ["above the diagonal: larger value with GEDAI (count at top left)", "below the diagonal: larger value with ICA + ICLabel (count at bottom right)"]
    figure.legend(handles, labels, loc="lower center", ncol=1, fontsize=fontsize, handletextpad=0.3, borderaxespad=0.2)


def scatter_panel(axis: plt.Axes, artifacts: pd.DataFrame, column: str, name: str, limits: tuple[float, float] | None = None) -> None:
    """One point per recording: arm A on the horizontal axis, arm B on the vertical one.
    The colour and the two counts say on which side of the diagonal a recording lies
    (read on the values themselves, before they are drawn on the border)."""
    values = artifacts[artifacts["version"].isin(["ica", "gedai"])].pivot(index=["subject", "task"], columns="version", values=column).dropna()
    if limits is None:
        both = values.to_numpy().ravel()
        limits = (min(0.0, np.percentile(both, 0.5)), np.percentile(both, 99.5))
    axis.plot(limits, limits, color=BLACK, linewidth=0.5, linestyle=":")
    axis.scatter(values["ica"].clip(*limits), values["gedai"].clip(*limits), s=5, c=side_colors(values["ica"], values["gedai"]), alpha=0.6, linewidth=0)
    side_counts(axis, values["ica"], values["gedai"], 7)
    axis.set(xlim=limits, ylim=limits, xlabel=f"ICA + ICLabel ({len(values)} recordings)", ylabel="GEDAI", title=name)
    axis.set_aspect("equal")


def figure_artifacts(variant: str = "written") -> None:
    """Residual artifacts and signal removed, one point per recording. Each title says
    what a lower or a higher value means, so the reader knows which side to look at."""
    artifacts = table(variant, "artifact_measures.csv")
    figure, axes = plt.subplots(2, 2, figsize=(5.2, 5.9))
    axes = axes.ravel()
    scatter_panel(axes[0], artifacts, "blink_ratio", "residual blink ratio\n(lower: less blink left)", (0, 1.5))
    scatter_panel(axes[1], artifacts, "heog_r2_ratio", "residual horizontal eye movement ratio\n(lower: less left)", (0, 2.0))
    scatter_panel(axes[2], artifacts, "hf_db_re_before", "70 to 110 Hz power, dB relative to before\n(lower: more removed)")
    scatter_panel(axes[3], artifacts, "signal_removed_median_channel", "share of the signal removed\n(higher: more removed)", (0, 1))
    for axis, letter in zip(axes, "ABCD"):
        axis.text(-0.28, 1.06, letter, transform=axis.transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")
    figure.tight_layout(rect=(0, 0.07, 1, 1))
    side_legend(figure, 7)
    save(figure, "figure_artifacts" + SUFFIX[variant])


def figure_native() -> None:
    """The two native pipelines: accuracy, their paired difference, trials kept."""
    scores = table("written", "decoding_scores.csv")
    scores = scores[scores["decoded"]]
    figure, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.7))
    versions = ["nativeinput", "ica_native", "nativegedai"]
    labels = {"nativeinput": "no cleaning, all trials", "ica_native": "EEGLAB pipeline", "nativegedai": "GEDAI pipeline"}
    arms_panel(axes[0], scores, "eegnet_balanced_accuracy", versions, labels, {"nativeinput": "s", "ica_native": "o", "nativegedai": "^"})
    axes[0].set(ylabel="EEGNet balanced accuracy")
    headroom(axes[0], 0.3)
    axes[0].legend(loc="upper right", fontsize=6)
    difference_panel(axes[1], "EEGNet balanced accuracy", "native", EXPERIMENTS, variants())
    axes[1].set(ylabel="GEDAI minus EEGLAB pipeline")
    headroom(axes[1], 0.3)
    axes[1].legend(loc="upper left", fontsize=6)
    # share of the trials that the EEGLAB pipeline keeps
    all_scores = table("written", "decoding_scores.csv")
    for index, variant in enumerate(variants()):
        own = table(variant, "decoding_scores.csv")
        total = all_scores[all_scores["version"] == "nativeinput"].set_index(["subject", "experiment"])[["n_first_class", "n_second_class"]].sum(axis=1)
        kept = own[own["version"] == "common"].set_index(["subject", "experiment"])[["n_first_class", "n_second_class"]].sum(axis=1)
        share = (100 * kept / total).dropna().reset_index(name="share")
        data = [share.loc[share["experiment"] == experiment, "share"] for experiment in EXPERIMENTS]
        drawn = axes[2].boxplot(data, positions=np.arange(len(EXPERIMENTS)) + (index - 0.5) * 0.36, widths=0.3, showfliers=False, patch_artist=True, medianprops={"color": BLACK})
        for patch in drawn["boxes"]:
            patch.set(facecolor="white", edgecolor=BLACK if variant == "written" else GREEN)
        axes[2].plot([], [], color=BLACK if variant == "written" else GREEN, label=VARIANT_NAME[variant])
    axes[2].set_xticks(range(len(EXPERIMENTS)), EXPERIMENTS)
    axes[2].set(ylabel="trials kept by the EEGLAB pipeline (%)", ylim=(0, 125), yticks=range(0, 101, 25))
    axes[2].legend(loc="upper left", fontsize=6)
    for axis in axes:
        axis.tick_params(axis="x", labelsize=6)
    for axis, letter in zip(axes, "ABC"):
        axis.text(-0.25, 1.06, letter, transform=axis.transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")
    figure.tight_layout()
    save(figure, "figure_native")


def figure_controls() -> None:
    """Decoding from the eyes alone and from what each method removed, and the leakage test."""
    scores = table("written", "decoding_scores.csv")
    scores = scores[scores["decoded"]]
    figure, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.5), gridspec_kw={"width_ratios": [2.2, 1]})
    versions = ["eog", "removed_ica", "removed_gedai"]
    labels = {"eog": "two EOG channels alone", "removed_ica": "removed by ICA + ICLabel", "removed_gedai": "removed by GEDAI"}
    arms_panel(axes[0], scores, "eegnet_balanced_accuracy", versions, labels, {"eog": "s", "removed_ica": "o", "removed_gedai": "^"})
    axes[0].set(ylabel="EEGNet balanced accuracy")
    axes[0].legend(loc="upper right")
    leakage = table("written", "leakage_scores.csv")
    if leakage is not None:
        values = leakage[leakage["decoded"]].pivot(index="subject", columns=["arm", "condition"], values="balanced_accuracy").dropna()
        position = 0
        ticks = []
        for arm in ("ica", "gedai"):
            for condition in ("leaky", "sealed"):
                mean, low, high = mean_interval(values[arm, condition].to_numpy())
                axes[1].errorbar(position, mean, yerr=[[mean - low], [high - mean]], fmt="o", color=COLOR[arm], markerfacecolor=COLOR[arm] if condition == "leaky" else "white", markersize=4, elinewidth=0.8)
                ticks.append(f"{'ICA' if arm == 'ica' else 'GEDAI'}\n{condition}")
                position += 1
        axes[1].set_xticks(range(4), ticks)
        axes[1].set(ylabel="EEGNet balanced accuracy, N170", xlim=(-0.6, 3.6), title=f"leakage test (n = {len(values)})")
    for axis, letter in zip(axes, "AB"):
        panel_label(axis, letter)
    figure.tight_layout()
    save(figure, "figure_controls")


def figure_paired(variant: str = "written") -> None:
    """Participant-level results of the two arms against each other: one point per
    participant, coloured by its side of the diagonal with the count of each side (in both
    rows a larger value is better, so a point below the diagonal favors ICA + ICLabel),
    EEGNet accuracy (top: the mean over the EEGNet seeds of
    paired_revision.py when it exists, with dashed lines at plus and minus the margin of
    the experiment) and ERP effect over its measurement error (bottom, with the sign of
    the component so that larger is a stronger effect)."""
    scores = table(variant, "decoding_scores.csv")
    scores = scores[scores["decoded"]]
    margins = revision_rows(variant, "eegnet")
    if margins is not None:  # the values of each participant behind these rows
        values = table(variant, "stats_revision_participants.csv")
        values = values[(values["score"] == "eegnet") & (values["analysis"] == margins["analysis"].iloc[0])]
        scores = values.melt(id_vars=["subject", "experiment"], value_vars=["ica", "gedai"], var_name="version", value_name="eegnet_balanced_accuracy")
    erp = table(variant, "erp_measures.csv")
    erp = erp[erp["enough_trials"]].copy()
    negative = ["ERN", "LRP", "MMN", "N170", "N2pc", "N400"]  # as in group_stats.py
    erp["effect"] = np.where(erp["experiment"].isin(negative), -1.0, 1.0) * erp["amplitude_over_sme"]
    figure, axes = plt.subplots(2, 7, figsize=(WIDTH, 3.0))
    for row, (frame, column) in enumerate(((scores, "eegnet_balanced_accuracy"), (erp, "effect"))):
        for axis, experiment in zip(axes[row], EXPERIMENTS):
            values = wide(frame, "experiment", experiment, column, ["ica", "gedai"])
            both = values.to_numpy().ravel()
            margin = 0.06 * (both.max() - both.min())
            limits = (both.min() - margin, both.max() + margin)
            axis.plot(limits, limits, color=BLACK, linewidth=0.5, linestyle=":")
            if row == 0 and margins is not None and experiment in margins.index:
                for shift in (-margins.loc[experiment, "margin"], margins.loc[experiment, "margin"]):
                    axis.plot(limits, np.array(limits) + shift, color=BLACK, linewidth=0.4, linestyle="--")
            axis.scatter(values["ica"], values["gedai"], s=6, c=side_colors(values["ica"], values["gedai"]), alpha=0.7, linewidth=0)
            side_counts(axis, values["ica"], values["gedai"], 5)
            axis.set(xlim=limits, ylim=limits)
            axis.set_aspect("equal")
            axis.tick_params(labelsize=5, length=2)
            axis.locator_params(nbins=3)
            if row == 0:
                axis.set_title(f"{experiment} (n = {len(values)})", fontsize=7)
    axes[0, 0].set_ylabel("GEDAI\nEEGNet accuracy", fontsize=7)
    axes[1, 0].set_ylabel("GEDAI\nERP effect / error", fontsize=7)
    for axis in axes[1]:
        axis.set_xlabel("ICA + ICLabel", fontsize=7)
    axes[0, 0].text(-0.75, 1.12, "A", transform=axes[0, 0].transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")
    axes[1, 0].text(-0.75, 1.12, "B", transform=axes[1, 0].transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")
    figure.tight_layout(w_pad=0.3, rect=(0, 0.11, 1, 1))
    side_legend(figure, 6)
    save(figure, "figure_paired" + SUFFIX[variant])


def main() -> None:
    figure_data_kept()
    figure_artifacts("written")
    if table("noreference", "artifact_measures.csv") is not None:
        figure_artifacts("noreference")
    figure_erp()
    if table("written", "decoding_scores.csv") is None:
        print("no decoding table: the decoding figures are left out")
        return
    figure_decoding()
    for variant in variants():
        figure_paired(variant)
    figure_timecourses()
    figure_native()
    figure_controls()
    print("MAKE_FIGURES_DONE")


if __name__ == "__main__":
    main()
