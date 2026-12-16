"""Channels, data and trials removed by the common stream, for three channel thresholds.

Reads the files written by code/matlab/loss_diagnostic.m on the compute server
(derivatives/diagnostic/<subject>_task-<task>_loss.json) and writes three files in
results/qc/:
    loss_recordings.csv  one row per recording and threshold: channels removed,
                         percentage of data rejected, rank, error message if any
    loss_trials.csv      one row per participant, experiment, threshold and class:
                         trials in the raw file, events left after the rejection of
                         segments, epochs that fit inside one kept segment
    loss_summary.txt     medians and ranges per threshold, and per experiment the
                         participants left with fewer than 10 epochs in a class

It counts channels, samples and trials only. No ERP, no decoding, no cleaning arm.
The epoch rule is that of study.make_epochs (rule 5 of section 7 of the parameter
file), applied here to the event latencies instead of the data.

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python loss_table.py
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

import study

SFREQ = 256.0
MIN_TRIALS = 10  # docs/parameters.md section 8.4


def as_list(value: object) -> list:
    """jsonencode writes a one-element array as a scalar: bring it back to a list."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def epochs_kept(types: list[str], latencies: list[float], n_samples: int, experiment: str, subject: str) -> dict[str, int]:
    """Number of epochs of each class that lie inside one kept segment.

    types and latencies are the EEGLAB events of the cleaned data (latencies in samples,
    1-based, a boundary at k + 0.5 between samples k and k + 1). Same arithmetic as
    study.segment_starts and study.make_epochs.
    """
    spec = study.EXPERIMENTS[experiment]
    label_of = {code: label for label, codes in spec["labels"].items() for code in codes}
    if experiment == "N2pc" and subject == "sub-008":
        label_of["-99"] = "target_left"
    latency = np.asarray(latencies, dtype=float)
    kinds = np.asarray(types, dtype=object)
    is_boundary = np.array(["boundary" in kind for kind in kinds], dtype=bool)
    starts = np.unique(np.ceil(latency[is_boundary] - 1 - 1e-6).astype(int))
    in_list = np.array([kind in label_of for kind in kinds], dtype=bool)
    samples = np.round(latency[in_list] - 1).astype(int)
    labels = np.array([label_of[kind] for kind in kinds[in_list]], dtype=object)
    order = np.argsort(samples, kind="stable")
    samples, labels = samples[order], labels[order]

    tmin, tmax = spec["window"]
    first = samples + int(round(tmin * SFREQ))
    last = samples + int(round(tmax * SFREQ))
    if spec["baseline"] != "previous_event_51_samples":
        keep = study.continuous_span(first, last, starts, n_samples)
    else:
        span_first = np.r_[-1, samples[:-1] - study.ERN_BASELINE_SAMPLES]
        keep = (span_first >= 0) & study.continuous_span(span_first, last, starts, n_samples)
    return {name: int((keep & (labels == name)).sum()) for name in spec["classes"]}


def class_counts(counts: list[dict], experiment: str, subject: str) -> dict[str, int]:
    """Events of each class from a list of {code, n}."""
    spec = study.EXPERIMENTS[experiment]
    n_of = {str(item["code"]): int(item["n"]) for item in counts}
    result = {}
    for name in spec["classes"]:
        codes = list(spec["labels"][name])
        if experiment == "N2pc" and subject == "sub-008" and name == "target_left":
            codes.append("-99")
        result[name] = sum(n_of.get(code, 0) for code in codes)
    return result


def main() -> None:
    files = sorted((study.NATIVE_DERIVATIVES / "diagnostic").glob("sub-*_task-*_loss*.json"))
    recordings, trials = [], []
    for file in files:
        res = json.loads(file.read_text())
        subject, task = res["subject"], res["task"]
        experiments = [name for name, spec in study.EXPERIMENTS.items() if spec["task"] == task]
        for one in as_list(res["criterion"]):
            # the frozen pipeline has an average reference before clean_rawdata
            variant = f"{one['channel_criterion']}" if res.get("first_reference", True) else f"{one['channel_criterion']} without the first reference"
            row = {"subject": subject, "task": task, "channel_criterion": variant, "error": one.get("error", "")}
            if not row["error"]:
                removed = as_list(one.get("channels_removed"))
                row.update(
                    n_channels_removed=one["n_channels_removed"],
                    channels_removed=" ".join(removed),
                    percent_data_rejected=one["percent_data_rejected"],
                    duration_kept_s=one["duration_kept_s"],
                    n_kept_segments=one["n_kept_segments"],
                    rank=one["rank"],
                )
            recordings.append(row)
            for experiment in experiments:
                raw = class_counts(as_list(res["events_raw"]), experiment, subject)
                if row["error"]:
                    left = {name: np.nan for name in raw}
                    kept = dict(left)
                else:
                    left = class_counts(as_list(one["events_kept"]), experiment, subject)
                    kept = epochs_kept(as_list(one["event_type"]), as_list(one["event_latency"]), one["pnts"], experiment, subject)
                for name in raw:
                    trials.append(
                        {
                            "subject": subject,
                            "experiment": experiment,
                            "channel_criterion": variant,
                            "class": name,
                            "n_raw": raw[name],
                            "n_events_left": left[name],
                            "n_epochs_kept": kept[name],
                        }
                    )

    recordings = pd.DataFrame(recordings)
    trials = pd.DataFrame(trials)
    outdir = study.REPO / "results" / "qc"
    outdir.mkdir(parents=True, exist_ok=True)
    recordings.to_csv(outdir / "loss_recordings.csv", index=False, float_format="%.4f")
    trials.to_csv(outdir / "loss_trials.csv", index=False)

    lines = [f"Files read: {len(files)} (240 recordings: 40 participants, 6 tasks)", ""]
    stopped = recordings[recordings["error"] != ""]
    lines.append(f"Recordings and thresholds where the common stream stopped: {len(stopped)}")
    for _, row in stopped.iterrows():
        lines.append(f"  {row['subject']} {row['task']} at {row['channel_criterion']}: {row['error']}")
    lines.append("")
    ok = recordings[recordings["error"] == ""]
    for criterion, group in ok.groupby("channel_criterion", sort=False):
        channels, data = group["n_channels_removed"], group["percent_data_rejected"]
        lines.append(f"Channel correlation {criterion}: {len(group)} recordings")
        lines.append(
            f"  channels removed of 30: median {channels.median():.0f}, mean {channels.mean():.1f}, "
            f"quartiles {channels.quantile(0.25):.0f} to {channels.quantile(0.75):.0f}, range {channels.min():.0f} to {channels.max():.0f}"
        )
        lines.append(
            f"  recordings that lose 8 channels or more: {(channels >= 8).sum()}, 10 or more: {(channels >= 10).sum()}, "
            f"15 or more: {(channels >= 15).sum()}"
        )
        lines.append(
            f"  data rejected: median {data.median():.1f}%, mean {data.mean():.1f}%, "
            f"quartiles {data.quantile(0.25):.1f}% to {data.quantile(0.75):.1f}%, range {data.min():.1f}% to {data.max():.1f}%"
        )
        by_task = group.groupby("task")
        lines.append("  per task, median channels removed and median data rejected:")
        for task, part in by_task:
            lines.append(f"    {task}: {part['n_channels_removed'].median():.0f} channels, {part['percent_data_rejected'].median():.1f}%")
        lines.append("")

    lines.append(f"Trials. A participant enters the decoding with at least {MIN_TRIALS} epochs in each class.")
    for (experiment, criterion), group in trials.dropna(subset=["n_epochs_kept"]).groupby(["experiment", "channel_criterion"], sort=False):
        per_class = group.pivot(index="subject", columns="class", values="n_epochs_kept")
        raw_class = group.pivot(index="subject", columns="class", values="n_raw")
        smallest = per_class.min(axis=1)
        out = sorted(smallest.index[smallest < MIN_TRIALS])
        already = sorted(raw_class.index[raw_class.min(axis=1) < MIN_TRIALS])
        share = 100 * per_class.sum(axis=1) / raw_class.sum(axis=1)
        text = ", ".join(f"{name} {per_class[name].median():.0f} of {raw_class[name].median():.0f}" for name in per_class.columns)
        lines.append(
            f"  {experiment} at {criterion}: median epochs kept {text} ({share.median():.0f}% of the trials, lowest participant {share.min():.0f}%). "
            f"Below {MIN_TRIALS} in a class: {len(out)} of {len(per_class)} participants"
            f"{' (' + ', '.join(out) + ')' if out else ''}, of which {len(already)} already in the raw file."
        )
    summary = "\n".join(lines) + "\n"
    (outdir / "loss_summary.txt").write_text(summary)
    print(summary)
    print("LOSS_TABLE_DONE")


if __name__ == "__main__":
    main()
