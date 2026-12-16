"""Artifact and ERP measures of the study (docs/parameters.md sections 9.2 and 9.3).

All functions take arrays, so that the same code measures both arms, the common stream
before the branch and the native pipelines. Continuous data are channels by samples,
with `starts` the first sample of each kept segment that follows a removed one
(study.segment_starts). No measure is computed across such a boundary.

Choices that section 9 leaves open are written in docs/decisions.md (November 27,
2026, measures): the 1 to 10 Hz filter of the blink search, the sign of the VEOG
channel, the smallest number of blinks, the band of the line-noise measure.
"""

from __future__ import annotations

import numpy as np
from scipy import signal

import study

PERIPHERAL = ["FP1", "FP2", "F7", "F8", "C5", "C6", "P7", "P8", "P9", "P10", "O1", "O2"]
BLINK_BAND = (1.0, 10.0)  # Hz
BLINK_THRESHOLD = 5.0  # robust standard deviations above the median
BLINK_DISTANCE = 0.5  # s, smallest distance between two blinks
BLINK_HALF_WINDOW = 0.5  # s, the blink-locked average runs from -0.5 to 0.5 s
BLINK_MIN_SEGMENT = 2.0  # s, shorter kept segments are not searched
BLINK_MIN_COUNT = 10  # fewer blinks: the blink measure of the recording is not defined
HF_BAND = (70.0, 110.0)  # Hz
LINE_BAND = (59.0, 61.0)  # Hz
LINE_FLANKS = ((54.0, 57.0), (63.0, 66.0))  # Hz


def segments(n_times: int, starts: np.ndarray) -> list[tuple[int, int]]:
    """Kept segments as (first sample, one past the last sample)."""
    edges = np.r_[0, np.asarray(starts, dtype=int), n_times]
    return [(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:]) if b > a]


def find_blinks(veog: np.ndarray, sfreq: float, starts: np.ndarray) -> np.ndarray:
    """Samples of the blinks of one recording, found on the bipolar VEOG channel.

    veog is VEOG_lower minus FP2, in which a blink is negative. The search is done on
    FP2 minus VEOG_lower, band-passed at 1 to 10 Hz (Butterworth of order 4, forward
    and backward) inside each kept segment of 2 s or more: local maxima above the
    median plus 5 robust standard deviations, at least 0.5 s apart.
    """
    sos = signal.butter(4, BLINK_BAND, btype="bandpass", fs=sfreq, output="sos")
    filtered = np.zeros(len(veog))
    searched = np.zeros(len(veog), dtype=bool)
    for first, stop in segments(len(veog), starts):
        if stop - first >= int(BLINK_MIN_SEGMENT * sfreq):
            filtered[first:stop] = signal.sosfiltfilt(sos, -veog[first:stop])
            searched[first:stop] = True
    if not searched.any():
        return np.array([], dtype=int)
    center = np.median(filtered[searched])
    spread = 1.4826 * np.median(np.abs(filtered[searched] - center))
    filtered[~searched] = center
    peaks, _ = signal.find_peaks(filtered, height=center + BLINK_THRESHOLD * spread, distance=int(round(BLINK_DISTANCE * sfreq)))
    return peaks


def blink_locked_average(data: np.ndarray, blinks: np.ndarray, sfreq: float, starts: np.ndarray) -> tuple[np.ndarray | None, int]:
    """Average of the data from -0.5 to 0.5 s around the blinks, channels by samples.

    Blinks whose window crosses a removed segment or an end of the recording are left
    out. Returns None when fewer than 10 blinks are left, and the number of blinks used.
    """
    half = int(round(BLINK_HALF_WINDOW * sfreq))
    blinks = np.asarray(blinks, dtype=int)
    keep = study.continuous_span(blinks - half, blinks + half, starts, data.shape[1])
    used = blinks[keep]
    if len(used) < BLINK_MIN_COUNT:
        return None, int(len(used))
    offsets = np.arange(-half, half + 1)
    return data[:, used[:, np.newaxis] + offsets].mean(axis=1), int(len(used))


def blink_amplitude(average: np.ndarray | None, ch_names: list[str]) -> float:
    """Peak-to-peak amplitude of the blink-locked average, mean of FP1 and FP2."""
    if average is None:
        return float("nan")
    picks = [ch_names.index(name) for name in ("FP1", "FP2")]
    return float(np.ptp(average[picks], axis=1).mean())


def heog_r2(data: np.ndarray, ch_names: list[str], heog: np.ndarray) -> float:
    """R squared of the regression of F8 minus F7 on the bipolar HEOG channel."""
    frontal = data[ch_names.index("F8")] - data[ch_names.index("F7")]
    if frontal.std() == 0 or heog.std() == 0:
        return float("nan")
    return float(np.corrcoef(frontal, heog)[0, 1] ** 2)


def welch_spectrum(data: np.ndarray, sfreq: float, starts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Welch power spectrum, 1 s Hamming windows with half overlap, channels by frequencies.

    The windows are taken inside the kept segments, so none crosses a removed segment.
    """
    n_window = int(round(sfreq))
    total, n_total = 0.0, 0
    freqs = np.fft.rfftfreq(n_window, 1 / sfreq)
    for first, stop in segments(data.shape[1], starts):
        if stop - first < n_window:
            continue
        freqs, power = signal.welch(data[:, first:stop], fs=sfreq, window="hamming", nperseg=n_window, noverlap=n_window // 2, detrend="constant", axis=-1)
        n_windows = (stop - first - n_window) // (n_window - n_window // 2) + 1
        total = total + power * n_windows
        n_total += n_windows
    if n_total == 0:
        raise RuntimeError("No kept segment is as long as one window of the spectrum")
    return freqs, total / n_total


def band_power(freqs: np.ndarray, power: np.ndarray, band: tuple[float, float]) -> np.ndarray:
    """Mean power of each channel over the frequencies of a band, ends included."""
    inside = (freqs >= band[0]) & (freqs <= band[1])
    return power[:, inside].mean(axis=1)


def high_frequency_db(freqs: np.ndarray, power: np.ndarray, power_before: np.ndarray, ch_names: list[str]) -> float:
    """Power from 70 to 110 Hz in dB relative to the data before the cleaning step.

    The ratio is taken channel by channel and averaged over the peripheral channels.
    """
    picks = [ch_names.index(name) for name in PERIPHERAL]
    after = band_power(freqs, power, HF_BAND)[picks]
    before = band_power(freqs, power_before, HF_BAND)[picks]
    return float(np.mean(10 * np.log10(after / before)))


def high_frequency_power(freqs: np.ndarray, power: np.ndarray, ch_names: list[str]) -> float:
    """Mean power from 70 to 110 Hz over the peripheral channels, in dB (1 V squared per Hz)."""
    picks = [ch_names.index(name) for name in PERIPHERAL]
    return float(np.mean(10 * np.log10(band_power(freqs, power, HF_BAND)[picks])))


def line_noise_db(freqs: np.ndarray, power: np.ndarray) -> float:
    """Power at 59 to 61 Hz in dB over the mean of its two flanks, mean of all channels."""
    line = band_power(freqs, power, LINE_BAND)
    flanks = np.mean([band_power(freqs, power, flank) for flank in LINE_FLANKS], axis=0)
    return float(np.mean(10 * np.log10(line / flanks)))


def artifact_measures(
    after: np.ndarray, before: np.ndarray, eog: np.ndarray, ch_names: list[str], eog_names: list[str], sfreq: float, starts: np.ndarray
) -> dict[str, float]:
    """Measures of section 9.3 for one cleaned recording against its own input.

    after and before are the 30 channels in average reference (volts), with the same
    samples. eog holds the bipolar HEOG and VEOG channels, same samples.
    """
    veog = eog[eog_names.index("VEOG")]
    heog = eog[eog_names.index("HEOG")]
    blinks = find_blinks(veog, sfreq, starts)
    average_after, n_blinks = blink_locked_average(after, blinks, sfreq, starts)
    average_before, _ = blink_locked_average(before, blinks, sfreq, starts)
    blink_after = blink_amplitude(average_after, ch_names)
    blink_before = blink_amplitude(average_before, ch_names)
    r2_after = heog_r2(after, ch_names, heog)
    r2_before = heog_r2(before, ch_names, heog)
    freqs, power_after = welch_spectrum(after, sfreq, starts)
    _, power_before = welch_spectrum(before, sfreq, starts)
    return {
        "n_blinks_found": int(len(blinks)),
        "n_blinks_used": n_blinks,
        "blink_uV_before": blink_before * 1e6,
        "blink_uV_after": blink_after * 1e6,
        "blink_ratio": blink_after / blink_before,
        "heog_r2_before": r2_before,
        "heog_r2_after": r2_after,
        "heog_r2_ratio": r2_after / r2_before if r2_before > 0 else float("nan"),
        "hf_db_re_before": high_frequency_db(freqs, power_after, power_before, ch_names),
        "hf_power_db_before": high_frequency_power(freqs, power_before, ch_names),
        "hf_power_db_after": high_frequency_power(freqs, power_after, ch_names),
        "line_db_before": line_noise_db(freqs, power_before),
        "line_db_after": line_noise_db(freqs, power_after),
        "signal_removed": float(((before - after) ** 2).sum() / (before**2).sum()),
        # the share above is led by the channels of largest amplitude: the median over
        # channels of the same share, channel by channel, is given next to it
        "signal_removed_median_channel": float(np.median(((before - after) ** 2).sum(axis=1) / (before**2).sum(axis=1))),
    }


# ---------------------------------------------------------------------------- ERP


def trial_scores(data: np.ndarray, labels: np.ndarray, times: np.ndarray, ch_names: list[str], spec: dict, class_of: dict[int, str]) -> dict[str, np.ndarray]:
    """One number per trial whose class means give the ERP measure, in microvolts.

    Difference of two classes (ERN, MMN, N170, N400, P3): the mean of the trial over
    the measurement window at the ERP CORE channel. Lateralized components (LRP,
    N2pc): contralateral minus ipsilateral channel over the window, where the side is
    that of the response hand or of the target. Returns the scores of each class.
    """
    erp = spec["erp"]
    inside = (times >= erp["window"][0]) & (times <= erp["window"][1])
    name_of = np.array([class_of[int(value)] for value in labels], dtype=object)
    if erp["difference"] == "contra_minus_ipsi":
        left_channel, right_channel = (ch_names.index(name) for name in erp["channels"])
        left_class, right_class = spec["classes"]  # response or target on the left, then on the right
        right_minus_left = (data[:, right_channel, :] - data[:, left_channel, :])[:, inside].mean(axis=1) * 1e6
        return {left_class: right_minus_left[name_of == left_class], right_class: -right_minus_left[name_of == right_class]}
    picks = [ch_names.index(name) for name in erp["channels"]]
    score = data[:, picks, :].mean(axis=1)[:, inside].mean(axis=1) * 1e6
    return {name: score[name_of == name] for name in spec["classes"]}


def combine_scores(means: dict[str, float] | dict[str, np.ndarray], spec: dict) -> float | np.ndarray:
    """ERP measure from the class means of trial_scores."""
    erp = spec["erp"]
    if erp["difference"] == "contra_minus_ipsi":
        first, second = spec["classes"]
        return (means[first] + means[second]) / 2
    plus, minus = erp["difference"]
    return means[plus] - means[minus]


def erp_amplitude_and_sme(scores: dict[str, np.ndarray], spec: dict, draws: dict[str, np.ndarray]) -> tuple[float, float]:
    """Mean amplitude of the difference wave in the window and its standardized
    measurement error by bootstrap over trials (Luck et al., 2021).

    draws[class] holds the resampled trial indices, bootstrap draws by trials of the
    class. The same draws are used for every version of the recording.
    """
    amplitude = combine_scores({name: float(values.mean()) for name, values in scores.items()}, spec)
    resampled = combine_scores({name: scores[name][draws[name]].mean(axis=1) for name in scores}, spec)
    return float(amplitude), float(np.std(resampled, ddof=1))


def bootstrap_draws(n_per_class: dict[str, int], seed: list[int], n_draws: int = 1000) -> dict[str, np.ndarray]:
    """Resampled trial indices of each class, drawn with replacement inside the class."""
    generator = np.random.default_rng(seed)
    return {name: generator.integers(0, n, size=(n_draws, n)) for name, n in sorted(n_per_class.items())}


def difference_wave(data: np.ndarray, labels: np.ndarray, ch_names: list[str], spec: dict, class_of: dict[int, str]) -> np.ndarray:
    """Difference wave of the component over the whole epoch, in microvolts."""
    erp = spec["erp"]
    name_of = np.array([class_of[int(value)] for value in labels], dtype=object)
    if erp["difference"] == "contra_minus_ipsi":
        left_channel, right_channel = (ch_names.index(name) for name in erp["channels"])
        left_class, right_class = spec["classes"]
        right_minus_left = (data[:, right_channel, :] - data[:, left_channel, :]) * 1e6
        return (right_minus_left[name_of == left_class].mean(axis=0) - right_minus_left[name_of == right_class].mean(axis=0)) / 2
    picks = [ch_names.index(name) for name in erp["channels"]]
    wave = data[:, picks, :].mean(axis=1) * 1e6
    plus, minus = erp["difference"]
    return wave[name_of == plus].mean(axis=0) - wave[name_of == minus].mean(axis=0)
