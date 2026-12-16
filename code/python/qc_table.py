"""Quality numbers of every recording in one table per pipeline, and the check of a batch.

Reads the files written on the compute server by run_recording.m (<subject>_task-<task>_qc.json)
and by run_native_gedai.m (<subject>_task-<task>_desc-nativegedai_qc.json), checks that
every recording is there with its output files, and writes in results/qc/:
    recordings_controlled.csv   common stream and both arms, one row per recording
    ic_labels.csv               one row per independent component, with its ICLabel
                                probabilities and whether it was removed
    recordings_native.csv       native GEDAI pipeline, one row per recording

Run on the compute server with the Python of software/envs/m4d, from code/python:
    python qc_table.py native
    python qc_table.py controlled
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import study

TASKS = ["flankers", "MMN", "N170", "N2pc", "N400", "P3"]
SUBJECTS = [f"sub-{number:03d}" for number in range(1, 41)]
OUTPUTS = {
    "controlled": ["desc-branch_eeg", "desc-common_eeg", "desc-ica_eeg", "desc-gedai_eeg", "desc-eog_eeg"],
    "native": ["desc-nativeinput_eeg", "desc-nativegedai_eeg", "desc-nativeeog_eeg"],
}


def as_list(value: object) -> list:
    """jsonencode writes a one-element array as a scalar: bring it back to a list."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def gedai_columns(gedai: dict) -> dict:
    """Columns of the GEDAI numbers of one recording."""
    row = {
        "gedai_lowcut_hz": gedai["lowcut_frequency"],
        "gedai_seconds": gedai["seconds_total"],
        "gedai_sensai": gedai["sensai_score"],
        "gedai_mean_enova": gedai["mean_enova"],
        "gedai_signal_removed": gedai["signal_removed"],
        "gedai_enova_epoch_median": gedai["enova_per_epoch_median"],
        "gedai_enova_epoch_max": gedai["enova_per_epoch_max"],
        "gedai_enova_channel_max": float(np.max(as_list(gedai["enova_per_channel"]))),
    }
    for index, (threshold, enova, sensai) in enumerate(
        zip(as_list(gedai["artifact_threshold_per_band"]), as_list(gedai["enova_per_band"]), as_list(gedai["sensai_score_per_band"]))
    ):
        row[f"gedai_threshold_band{index}"] = threshold
        row[f"gedai_enova_band{index}"] = enova
        row[f"gedai_sensai_band{index}"] = sensai
    return row


def main(pipeline: str) -> None:
    rows, components, problems = [], [], []
    for subject in SUBJECTS:
        for task in TASKS:
            base = f"{subject}_task-{task}"
            folder = (study.NATIVE_DERIVATIVES if pipeline == "native" else study.DERIVATIVES) / subject
            missing = [name for name in OUTPUTS[pipeline] for extension in (".set", ".fdt") if not (folder / f"{base}_{name}{extension}").exists()]
            try:
                qc = study.load_qc(subject, task, native=pipeline == "native")
            except FileNotFoundError:
                problems.append(f"{base}: no quality file")
                continue
            if missing:
                problems.append(f"{base}: missing {', '.join(missing)}")
            common = qc["common"]
            row = {"subject": subject, "task": task, "started": qc["started"], "seconds_all": qc["seconds_all"], "threads": qc["threads"]}
            row["raw_duration_s"] = common["raw"]["duration_s"]
            row["raw_n_events"] = common["raw"]["n_events"]
            row["n_events_shifted"] = common["n_events_shifted"]
            row["highpass_order"] = common["highpass_order"]
            row["n_events_kept"] = common["n_events_kept"]
            if pipeline == "controlled":
                removed = as_list(common["channels_removed"])
                ica = qc["ica"]
                # the batch of the pipeline as written ran before the field "variant"
                # existed (commit e712c12): the variant is then read from the step itself
                variant = qc.get("variant") or ("written" if common["first_reference"] else "noreference")
                row.update(
                    variant=variant,
                    first_reference=common["first_reference"],
                    channel_criterion=common["channel_criterion"],
                    n_channels_removed=len(removed),
                    channels_removed=" ".join(removed),
                    percent_data_rejected=common["percent_data_rejected"],
                    duration_kept_s=common["duration_kept_s"],
                    n_kept_segments=common["n_kept_segments"],
                    rank=common["rank"],
                    rank_eig=common["rank_eig"],
                    rank_svd=common["rank_svd"],
                    ica_n_components=ica["n_components"],
                    picard_iterations=ica["picard_iterations"],
                    picard_gradient_norm=ica["picard_gradient_norm"],
                    picard_reached_limit=ica["picard_reached_limit"],
                    iclabel_compiled=ica["iclabel_compiled"],
                    ica_n_removed=ica["n_removed"],
                    ica_n_removed_muscle=ica["n_removed_muscle"],
                    ica_n_removed_eye=ica["n_removed_eye"],
                    ica_n_flag_rules_differ=ica["n_flag_rules_differ"],
                    ica_seconds_decomposition=ica["seconds_ica"],
                    ica_seconds_iclabel=ica["seconds_iclabel"],
                    ica_seconds=ica["seconds_total"],
                    ica_signal_removed=ica["signal_removed"],
                )
                probabilities = np.atleast_2d(np.asarray(ica["iclabel_probabilities"], dtype=float))
                for index, values in enumerate(probabilities):
                    components.append(
                        {"subject": subject, "task": task, "component": index + 1}
                        | {name: value for name, value in zip(ica["iclabel_classes"], values)}
                        | {"removed": bool(values[1] >= 0.9 or values[2] >= 0.9)}
                    )
            else:
                row["duration_s"] = common["duration_s"]
            row.update(gedai_columns(qc["gedai"]))
            rows.append(row)

    table = pd.DataFrame(rows)
    outdir = study.QC if pipeline == "controlled" else study.REPO / "results" / "qc"
    outdir.mkdir(parents=True, exist_ok=True)
    table.to_csv(outdir / f"recordings_{pipeline}.csv", index=False, float_format="%.6g")
    print(f"{pipeline}: {len(table)} of 240 recordings with a quality file, {len(problems)} problems")
    for problem in problems:
        print("  " + problem)
    failed = sorted((study.ROOT / "logs" / "failed").glob(f"*_{pipeline}{study.SUFFIX if pipeline == 'controlled' else ''}.txt"))
    print(f"failure files of the batch: {len(failed)}")
    for file in failed:
        print(f"  {file.name}: {file.read_text().strip().splitlines()[0]}")
    if pipeline == "controlled":
        pd.DataFrame(components).to_csv(outdir / "ic_labels.csv", index=False, float_format="%.5f")
        removed_total = int(table["ica_n_removed"].sum())
        print(f"variant {sorted(table['variant'].unique())}, reference before clean_rawdata {sorted(table['first_reference'].unique())}, channel criterion {sorted(table['channel_criterion'].unique())}")
        print(f"channels removed: median {table['n_channels_removed'].median():.0f}, range {table['n_channels_removed'].min()} to {table['n_channels_removed'].max()}")
        print(f"data rejected: median {table['percent_data_rejected'].median():.1f}%, range {table['percent_data_rejected'].min():.1f}% to {table['percent_data_rejected'].max():.1f}%")
        print(f"components removed: {removed_total} in all, recordings with none: {int((table['ica_n_removed'] == 0).sum())}")
        print(f"Picard reached its limit of iterations in {int(table['picard_reached_limit'].sum())} recordings")
        components_sum = int(table["ica_n_components"].sum())
        if len(components) != components_sum:
            raise RuntimeError(f"{len(components)} component rows for {components_sum} components")
    print(
        f"GEDAI: mean ENOVA median {table['gedai_mean_enova'].median():.3f}, range {table['gedai_mean_enova'].min():.3f} to {table['gedai_mean_enova'].max():.3f}. "
        f"Signal removed median {table['gedai_signal_removed'].median():.3f}. Seconds median {table['gedai_seconds'].median():.1f}, total run {table['seconds_all'].sum() / 60:.0f} min"
    )
    print(f"events: shifted {int(table['n_events_shifted'].sum())}, kept {int(table['n_events_kept'].sum())} of {int(table['raw_n_events'].sum())}")
    print("QC_TABLE_DONE")


if __name__ == "__main__":
    main(sys.argv[1])
