"""Definitions of the seven experiments and epoching, as in Kessler et al. (m4d).

Everything here follows docs/parameters.md sections 3 and 7. The trial definitions are
those of m4d (src/config.py, src/multiverse.py, src/utils.py at commit c1afce4). The one
addition is the rule that an epoch must lie inside one continuous kept segment, because
clean_rawdata has removed segments of the recording (m4d removed none).

Since December 11, 2026 the files are read and the epochs are cut with EEGPrep
(pop_loadset, pop_epoch, pop_rmbase) and no longer with MNE-Python (docs/decisions.md,
entries of December 11 and 13, 2026). The definitions did not change: the time-locking
sample, the class numbers, the epoch window with both ends and the baseline samples are
computed here exactly as before, and EEGPrep is given latencies and windows that make
it cut these samples. EEGPrep needs Python 3.12, so the functions that read a recording
(load_clean, make_epochs) run in its environment (software/envs/eegprep, see
export_epochs.py), which writes the epochs to files. The decoders and the ERP measures
read these files (load_epochs) in the environment of Kessler et al., which has no EEGPrep.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("GEDAI_ROOT", "/mnt/v1/arno/project_gedai"))
REPO = Path(__file__).resolve().parents[2]
# GEDAI_VARIANT chooses the controlled pipeline, as in code/matlab/study_setup.m:
# "written" (default) or "noreference" (no average reference before clean_rawdata).
# The native GEDAI pipeline does not depend on it and lives in derivatives/.
VARIANT = os.environ.get("GEDAI_VARIANT", "written")
if VARIANT not in ("written", "noreference"):
    raise ValueError(f"Unknown GEDAI_VARIANT {VARIANT!r}")
SUFFIX = "" if VARIANT == "written" else f"_{VARIANT}"
NATIVE_DERIVATIVES = ROOT / "derivatives"
DERIVATIVES = ROOT / f"derivatives{SUFFIX}"
TABLES = REPO / "results" / f"tables{SUFFIX}"
QC = REPO / "results" / f"qc{SUFFIX}"
# GEDAI_OUT: where the epochs files and the outcome files are written and read. By
# default the work folder itself, as before. Another folder leaves the cleaned
# recordings and the earlier outcome files untouched (used for the rerun of December
# 2026, docs/decisions.md, December 13).
OUT = Path(os.environ.get("GEDAI_OUT", ROOT))
OUT_DERIVATIVES = OUT / f"derivatives{SUFFIX}"
OUT_NATIVE_DERIVATIVES = OUT / "derivatives"


def result_files(folder: Path, earlier: Path) -> tuple[list[Path], int]:
    """Result files (sub-*_*.json) of an outcome folder. While a rerun writes its
    outcomes elsewhere than the work folder (GEDAI_OUT), a task that it has not computed
    yet is read from the work folder (earlier), so that the tables stay complete.
    Returns the files and how many come from the earlier run."""
    files = {file.name: file for file in sorted(folder.glob("sub-*_*.json"))}
    borrowed = 0
    if earlier != folder:
        for file in sorted(earlier.glob("sub-*_*.json")):
            if file.name not in files:
                files[file.name] = file
                borrowed += 1
    return [files[name] for name in sorted(files)], borrowed


SEED = 20261126
MICROVOLT = 1e-6  # the files hold microvolts, every measure and decoder of the study takes volts

# labels and codes: m4d/src/config.py lines 28 to 59. windows: lines 68 to 74.
# baselines ("200ms" level): lines 80 to 86. after_baseline: lines 101 to 102.
# erp: channel of m4d/src/config.py lines 129 to 135 and measurement window of the
# ERP CORE scripts (docs/parameters.md section 9.2), difference = second minus first.
P3_STANDARDS = [f"{block}{letter}" for block in range(1, 6) for letter in range(1, 6) if block != letter]
EXPERIMENTS: dict[str, dict] = {
    "ERN": {
        "task": "flankers",
        "labels": {
            "correct": ["111", "121", "212", "222"],
            "incorrect": ["112", "122", "211", "221"],
            "stimulus": ["11", "12", "21", "22"],
        },
        "classes": ["correct", "incorrect"],
        "window": (-0.6, 0.6),
        "baseline": "previous_event_51_samples",
        "after_baseline": -0.2,
        "erp": {"channels": ["FCz"], "window": (0.0, 0.1), "difference": ("incorrect", "correct")},
    },
    "LRP": {
        "task": "flankers",
        "labels": {
            "response_left": ["111", "112", "121", "122"],
            "response_right": ["211", "212", "221", "222"],
        },
        "classes": ["response_left", "response_right"],
        "window": (-0.8, 0.4),
        "baseline": (-0.6, -0.4),
        "after_baseline": -0.4,
        "erp": {"channels": ["C3", "C4"], "window": (-0.1, 0.0), "difference": "contra_minus_ipsi"},
    },
    "MMN": {
        "task": "MMN",
        "labels": {"standards": ["80"], "deviants": ["70"]},
        "classes": ["standards", "deviants"],
        "window": (-0.4, 0.8),
        "baseline": (-0.2, 0.0),
        "after_baseline": 0.0,
        "erp": {"channels": ["FCz"], "window": (0.125, 0.225), "difference": ("deviants", "standards")},
    },
    "N170": {
        "task": "N170",
        "labels": {
            "faces": [str(code) for code in range(1, 41)],
            "cars": [str(code) for code in range(41, 81)],
        },
        "classes": ["faces", "cars"],
        "window": (-0.4, 0.8),
        "baseline": (-0.2, 0.0),
        "after_baseline": 0.0,
        "erp": {"channels": ["PO8"], "window": (0.110, 0.150), "difference": ("faces", "cars")},
    },
    "N2pc": {
        "task": "N2pc",
        "labels": {
            "target_left": ["111", "211", "112", "212"],
            "target_right": ["121", "122", "221", "222"],
        },
        "classes": ["target_left", "target_right"],
        "window": (-0.4, 0.8),
        "baseline": (-0.2, 0.0),
        "after_baseline": 0.0,
        "erp": {"channels": ["PO7", "PO8"], "window": (0.200, 0.275), "difference": "contra_minus_ipsi"},
    },
    "N400": {
        "task": "N400",
        "labels": {"related": ["211", "212"], "unrelated": ["221", "222"]},
        "classes": ["related", "unrelated"],
        "window": (-0.4, 0.8),
        "baseline": (-0.2, 0.0),
        "after_baseline": 0.0,
        "erp": {"channels": ["CPz"], "window": (0.300, 0.500), "difference": ("unrelated", "related")},
    },
    "P3": {
        "task": "P3",
        "labels": {"standards": P3_STANDARDS, "deviants": ["11", "22", "33", "44", "55"]},
        "classes": ["standards", "deviants"],
        "window": (-0.4, 0.8),
        "baseline": (-0.2, 0.0),
        "after_baseline": 0.0,
        "erp": {"channels": ["Pz"], "window": (0.300, 0.600), "difference": ("deviants", "standards")},
    },
}
ERN_BASELINE_SAMPLES = 51  # m4d/src/utils.py line 302


def clean_file(subject: str, task: str, desc: str) -> Path:
    """Path of one continuous dataset written by run_recording.m, run_native_gedai.m
    or run_leakage.m (desc "icasealed<k>" and "gedaisealed<k>")."""
    if desc.startswith("native"):
        folder = NATIVE_DERIVATIVES
    elif "sealed" in desc:
        folder = DERIVATIVES / "leakage"
    else:
        folder = DERIVATIVES
    return folder / subject / f"{subject}_task-{task}_desc-{desc}_eeg.set"


@dataclass
class Recording:
    """One continuous dataset as EEGPrep reads it (pop_loadset)."""

    eeg: dict  # the EEGPrep dataset: data in microvolts, single precision, as stored
    sfreq: float
    ch_names: list[str]
    n_times: int
    latency: np.ndarray  # latency of every event, in samples counted from 1 (EEGLAB)
    duration: np.ndarray  # duration of every event in samples (not a number when empty)
    types: list[str]  # type of every event

    def get_data(self) -> np.ndarray:
        """Channels by samples, in volts, double precision, one channel after the
        other in memory (the order of a sum over samples depends on it)."""
        return np.ascontiguousarray(np.asarray(self.eeg["data"]).astype(np.float64) * MICROVOLT)


@dataclass
class Epochs:
    """Epochs of one experiment and one version of a recording."""

    data: np.ndarray  # trials by channels by samples, in volts
    events: np.ndarray  # one row per trial: time-locking sample (from 0), 0, class number
    event_id: dict[str, int]  # class number of each class name
    times: np.ndarray  # s
    ch_names: list[str]
    sfreq: float

    def __len__(self) -> int:
        return len(self.events)

    def get_data(self, copy: bool = True) -> np.ndarray:
        return self.data.copy() if copy else self.data


def load_clean(subject: str, task: str, desc: str) -> Recording:
    """Read one continuous dataset (30 channels, average reference, or the EOG pair)."""
    from eegprep import pop_loadset  # only the environment of EEGPrep has it

    eeg = pop_loadset(str(clean_file(subject, task, desc)))
    data = np.asarray(eeg["data"])
    if data.ndim != 2 or int(eeg["trials"]) != 1:
        raise RuntimeError(f"{subject} {task} {desc}: not a continuous dataset")
    events = list(eeg["event"]) if len(eeg["event"]) else []

    def number(value) -> float:  # an empty field is an empty array
        value = np.asarray(value, dtype=float).ravel()
        return float(value[0]) if value.size else float("nan")

    return Recording(
        eeg=eeg,
        sfreq=float(eeg["srate"]),
        ch_names=[str(channel["labels"]) for channel in eeg["chanlocs"]],
        n_times=int(data.shape[1]),
        latency=np.array([number(event["latency"]) for event in events], dtype=float),
        duration=np.array([number(event.get("duration", 0.0)) for event in events], dtype=float),
        types=[event_type(event["type"]) for event in events],
    )


def event_type(value) -> str:
    """Type of an event as text: a whole number is written without decimals."""
    if isinstance(value, str):
        return value
    number = float(np.asarray(value).ravel()[0])
    return str(int(number)) if number == int(number) else str(number)


def load_qc(subject: str, task: str, native: bool = False) -> dict:
    """Quality numbers of one recording, written by run_recording.m or run_native_gedai.m."""
    if native:
        return json.loads((NATIVE_DERIVATIVES / subject / f"{subject}_task-{task}_desc-nativegedai_qc.json").read_text())
    return json.loads((DERIVATIVES / subject / f"{subject}_task-{task}_qc.json").read_text())


def original_samples(qc: dict) -> np.ndarray:
    """Sample of the recording before the rejection of segments (0-based, 256 Hz) of
    each sample of the cleaned data. qc["common"]["kept_intervals"] holds the first and
    last kept sample of each kept segment, 1-based, as common_stream.m wrote them.
    """
    intervals = np.atleast_2d(np.asarray(qc["common"]["kept_intervals"], dtype=int))
    return np.concatenate([np.arange(first - 1, last) for first, last in intervals])


def segment_starts(recording: Recording) -> np.ndarray:
    """First sample (0-based) of each kept segment that follows a removed one.

    EEGLAB writes a boundary event at latency k + 0.5 (1-based) between samples k and
    k + 1, so the first sample after it is k (0-based). A boundary before the first
    sample gives 0, which excludes nothing.
    """
    latencies = [latency for latency, name in zip(recording.latency, recording.types) if "boundary" in name]
    return np.unique(np.ceil(np.array(latencies) - 1 - 1e-6).astype(int)) if latencies else np.array([], dtype=int)


def event_samples(recording: Recording) -> tuple[np.ndarray, np.ndarray]:
    """Time-locking sample (0-based) of every event that lies in the recording, and
    the place of these events in the event list, in the order of time.

    The rule is the one the study has used from the start (docs/parameters.md section
    7, item 4): the onset in seconds, (latency - 1) / sampling rate, is first rounded
    to the microsecond and then to the nearest sample. A latency halfway between two
    samples therefore goes to the sample that the microsecond rounding points to, and
    not always to the even one. Events are ordered by onset, then duration, then place
    in the file. An event that starts after the end of the recording, or that ends
    before its start, is left out.
    """
    sfreq = recording.sfreq
    onset = (recording.latency - 1) / sfreq
    duration = recording.duration / sfreq
    order = [index for _, _, index in sorted(zip(onset, duration, range(len(onset))))]
    end = timedelta(seconds=(recording.n_times - 1) / sfreq + 1.0 / sfreq)
    samples, places = [], []
    for index in order:
        start = timedelta(seconds=float(onset[index]))
        length = 0.0 if np.isnan(duration[index]) else float(duration[index])
        if start > end or start + timedelta(seconds=length) < timedelta(0):
            continue
        start = max(start, timedelta(0))
        samples.append(int(np.round(start.total_seconds() * sfreq)))
        places.append(index)
    return np.array(samples, dtype=int), np.array(places, dtype=int)


def make_events(recording: Recording, experiment: str, subject: str) -> tuple[np.ndarray, dict[str, int]]:
    """Events of one experiment, renamed and numbered as in m4d.

    As m4d does: the triggers that are not trials are left out, the others are renamed
    to their label, and the labels present are numbered from 1 in alphabetical order.
    One row per event: sample (0-based), 0, number of the label.
    """
    spec = EXPERIMENTS[experiment]
    label_of = {code: label for label, codes in spec["labels"].items() for code in codes}
    if experiment == "N2pc" and subject == "sub-008":
        label_of["-99"] = "target_left"  # m4d/src/exceptions.py lines 7 to 10
    samples, places = event_samples(recording)
    used = [k for k, place in enumerate(places) if recording.types[place] in label_of]
    labels = [label_of[recording.types[places[k]]] for k in used]
    event_id = {label: number for number, label in enumerate(sorted(set(labels)), start=1)}
    events = np.zeros((len(used), 3), dtype=int)
    events[:, 0] = samples[used]
    events[:, 2] = [event_id[label] for label in labels]
    return events, event_id


def continuous_span(first: np.ndarray, last: np.ndarray, starts: np.ndarray, n_samples: int) -> np.ndarray:
    """True where samples first..last lie in the recording and inside one kept segment."""
    inside = (first >= 0) & (last < n_samples)
    for start in starts:
        inside &= ~((first < start) & (start <= last))
    return inside


def kept_trials(recording: Recording, experiment: str, subject: str, starts: np.ndarray | None = None) -> tuple[np.ndarray, dict[str, int], np.ndarray]:
    """Events of the recording, the event number of each class present, and which
    events are trials whose epoch lies inside one continuous kept segment.

    `starts` are the segment starts of the recording (segment_starts), read from
    `recording` when not given. For the ERN the 51 baseline samples before the
    preceding event (m4d/src/utils.py lines 296 to 335) must lie in the same segment as
    the epoch, so the span runs from the earlier of the two starts to the end of the
    epoch.
    """
    spec = EXPERIMENTS[experiment]
    sfreq = recording.sfreq
    if starts is None:
        starts = segment_starts(recording)
    events, event_id = make_events(recording, experiment, subject)
    class_id = {label: event_id[label] for label in spec["classes"] if label in event_id}
    tmin, tmax = spec["window"]
    first = events[:, 0] + int(round(tmin * sfreq))
    last = events[:, 0] + int(round(tmax * sfreq))
    is_trial = np.isin(events[:, 2], list(class_id.values()))
    if spec["baseline"] != "previous_event_51_samples":
        keep = is_trial & continuous_span(first, last, starts, recording.n_times)
    else:  # the first event has no preceding event
        span_first = np.r_[-1, events[:-1, 0] - ERN_BASELINE_SAMPLES][: len(events)]
        keep = is_trial & (span_first >= 0) & continuous_span(np.minimum(first, span_first), last, starts, recording.n_times)
    return events, class_id, keep


def trial_counts(recording: Recording, experiment: str, subject: str, starts: np.ndarray | None = None) -> dict[str, int]:
    """Number of kept trials of each class of the experiment, 0 for a class without
    any. To call before make_epochs, which needs trials in both classes."""
    events, class_id, keep = kept_trials(recording, experiment, subject, starts)
    return {label: int((events[keep, 2] == class_id[label]).sum()) if label in class_id else 0 for label in EXPERIMENTS[experiment]["classes"]}


def make_epochs(recording: Recording, experiment: str, subject: str, starts: np.ndarray | None = None) -> Epochs:
    """Epochs of one experiment from one continuous dataset, cut with EEGPrep.

    As in m4d/src/multiverse.py lines 154 to 162: no detrending, 200 ms baseline, no
    rejection. Only the epochs that lie inside one continuous kept segment are cut
    (kept_trials). The window holds the samples round(tmin * rate) to round(tmax *
    rate) around the time-locking sample, both ends included, and the baseline is the
    mean of the samples whose time lies in the baseline window, both ends included.

    pop_epoch time-locks on the sample at or before the latency and leaves out the
    last sample of its window. It is therefore given the time-locking samples as
    whole latencies and a window one sample longer, and it is given only the kept
    trials as events, so it has nothing to select or reject. pop_rmbase is given the
    baseline samples by number. The data are converted to volts in double precision
    first, so the baseline is computed on the same numbers as before.

    For the ERN the baseline is that of m4d/src/utils.py lines 296 to 335: the mean
    of the 51 samples before the preceding event of the list (stimulus or response).
    """
    from eegprep import pop_epoch, pop_rmbase  # only the environment of EEGPrep has them

    spec = EXPERIMENTS[experiment]
    sfreq = recording.sfreq
    events, class_id, keep = kept_trials(recording, experiment, subject, starts)
    kept = events[keep]
    if len(kept) == 0:
        raise RuntimeError(f"{experiment}: no kept trial")
    if len(np.unique(kept[:, 0])) != len(kept):
        raise RuntimeError(f"{experiment}: two kept trials share their time-locking sample")
    first_offset, last_offset = int(round(spec["window"][0] * sfreq)), int(round(spec["window"][1] * sfreq))
    offsets = np.arange(first_offset, last_offset + 1)
    times = offsets / sfreq
    name_of = {number: label for label, number in class_id.items()}
    continuous = recording.get_data()
    eeg = {key: value for key, value in recording.eeg.items() if key not in ("data", "event", "urevent", "epoch", "icaact")}
    eeg.update(
        data=continuous,
        event=[{"type": name_of[int(number)], "latency": float(sample + 1), "duration": 0.0} for sample, _, number in kept],
        urevent=np.array([]),
        epoch=[],
        icaact=np.array([]),
    )
    window = [first_offset / sfreq, (last_offset + 1) / sfreq]
    if window[0] * sfreq != first_offset or window[1] * sfreq != last_offset + 1:
        raise RuntimeError(f"{experiment}: the window is not a whole number of samples at {sfreq} Hz")
    epoched, accepted = pop_epoch(eeg, [], window, gui=False)
    if list(accepted) != list(range(len(kept))) or int(epoched["trials"]) != len(kept) or int(epoched["pnts"]) != len(offsets):
        raise RuntimeError(f"{experiment}: pop_epoch did not cut the epochs that the kept-segment rule accepted")
    ern = spec["baseline"] == "previous_event_51_samples"
    if not ern:
        baseline = np.flatnonzero((times >= spec["baseline"][0]) & (times <= spec["baseline"][1]))
        epoched = pop_rmbase(epoched, None, (baseline + 1).tolist(), gui=False)
    data = np.ascontiguousarray(np.asarray(epoched["data"]).reshape(len(recording.ch_names), len(offsets), len(kept)).transpose(2, 0, 1))
    if ern:
        baselines = np.stack([continuous[:, events[i - 1, 0] - ERN_BASELINE_SAMPLES : events[i - 1, 0]].mean(axis=1) for i in np.flatnonzero(keep)])
        data -= baselines[:, :, np.newaxis]
    return Epochs(data=data, events=kept, event_id=class_id, times=times, ch_names=list(recording.ch_names), sfreq=sfreq)


# ------------------------------------------------------------------ epochs files


def epochs_file(subject: str, experiment: str, desc: str) -> Path:
    """File of the epochs of one participant, experiment and version, written by
    export_epochs.py in the environment of EEGPrep."""
    if desc.startswith("native"):
        folder = OUT_NATIVE_DERIVATIVES / "epochs"
    elif "sealed" in desc:
        folder = OUT_DERIVATIVES / "epochs_leakage"
    else:
        folder = OUT_DERIVATIVES / "epochs"
    return folder / subject / f"{subject}_{experiment}_{desc}_epochs.npz"


def save_epochs(file: Path, epochs: Epochs | None, counts: dict[str, int]) -> None:
    """Write the epochs of one version, or only its trial counts when a class has
    too few trials for the experiment to be analysed (epochs None)."""
    file.parent.mkdir(parents=True, exist_ok=True)
    content = {"counts": json.dumps(counts)}
    if epochs is not None:
        content.update(
            data=epochs.data,
            events=epochs.events,
            event_id=json.dumps(epochs.event_id),
            times=epochs.times,
            ch_names=json.dumps(epochs.ch_names),
            sfreq=epochs.sfreq,
        )
    temporary = file.with_name(file.name + ".part.npz")  # np.savez adds .npz to other names
    np.savez(temporary, **content)
    temporary.replace(file)


def load_epochs(subject: str, experiment: str, desc: str) -> tuple[Epochs | None, dict[str, int]]:
    """Epochs of one version and the number of kept trials of each class. The epochs
    are None when a class has fewer trials than the analysis needs."""
    with np.load(epochs_file(subject, experiment, desc)) as content:
        counts = json.loads(str(content["counts"]))
        if "data" not in content:
            return None, counts
        epochs = Epochs(
            data=content["data"],
            events=content["events"],
            event_id=json.loads(str(content["event_id"])),
            times=content["times"],
            ch_names=json.loads(str(content["ch_names"])),
            sfreq=float(content["sfreq"]),
        )
    return epochs, counts


def time_columns(frame) -> list[str]:
    """Columns of a time-course table that hold the time points, in the order of time.
    The tables of several experiments are built together, and the columns of an epoch
    window that starts earlier than the first one (LRP) would otherwise come last."""
    names = [column for column in frame.columns if column not in ("subject", "experiment", "pipeline", "version")]
    return sorted(names, key=float)


def labels_of(epochs: Epochs) -> np.ndarray:
    """Class labels 0 and 1 as in m4d: the event number minus one."""
    return epochs.events[:, -1] - 1


def class_of_label(epochs: Epochs) -> dict[int, str]:
    """Class name of each label value of labels_of (the names are numbered in
    alphabetical order, so label 0 is not always the first class of EXPERIMENTS)."""
    return {number - 1: name for name, number in epochs.event_id.items()}
