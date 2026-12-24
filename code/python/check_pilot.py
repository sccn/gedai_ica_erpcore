"""Compare the current EEGPrep P3 pilot with the archived pilot, without writing data.

Run with the m4d interpreter after the pilot commands in README.md. The
reference is the November report. The new MATLAB pilot writes a separate QC file.
"""

import json

import numpy as np

import decoding
import study
from run_decoding import result_file
from run_erp import one_case


def check_pilot():
    if study.VARIANT != "written":
        raise ValueError("The pilot used GEDAI_VARIANT=written")
    subject, experiment = "sub-001", "P3"
    ref = json.loads((study.QC / "pilot" / "sub-001_P3_pilot.json").read_text())
    base, _ = study.load_epochs(subject, experiment, "common")
    versions = ("common", "ica", "gedai", "eog")
    folds = set()
    for version in versions:
        epochs, counts = study.load_epochs(subject, experiment, version)
        path = result_file(subject, experiment, version)
        if result_file(subject, experiment, version, failed=True).exists():
            raise ValueError(f"Decoding failure for {version}")
        row = json.loads(path.read_text())
        shape = (sum(counts.values()), ref["n_channels"][version], ref["epoch_samples"])
        if (row["subject"], row["experiment"], row["version"], row["seed"]) != (
            subject, experiment, version, decoding.EEGNET_SEED
        ) or not row["decoded"] or counts != ref["epochs_kept"] or counts != row["n_trials"]:
            raise ValueError(f"Unexpected recording, seed or trials in {path}")
        if epochs.data.shape != shape or epochs.sfreq != ref["sfreq"]:
            raise ValueError(f"Unexpected epoch dimensions for {version}")
        np.testing.assert_array_equal(epochs.events, base.events)
        np.testing.assert_array_equal(epochs.times, row["times"])
        np.testing.assert_array_equal(epochs.times[[0, -1]], ref["epoch_times"])
        folds.add((row["folds_eegnet"], row["folds_sliding"]))
        expected = ref["decoding"][version]
        for key in ("eegnet_folds", "eegnet_balanced_accuracy", "sliding_mean_after_baseline"):
            np.testing.assert_array_equal(row[key], expected[key], err_msg=f"{version} {key}")
        course = np.asarray(row["sliding_timecourse"])
        np.testing.assert_array_equal(course.max(), expected["sliding_max"])
        np.testing.assert_array_equal(course[epochs.times >= study.EXPERIMENTS[experiment]["after_baseline"]].mean(),
                                      row["sliding_mean_after_baseline"])
        print(version, counts, row["eegnet_balanced_accuracy"], row["sliding_mean_after_baseline"])
    if len(folds) != 1:
        raise ValueError("The four versions did not share folds")
    rows, _ = one_case(subject, experiment)
    erps = {row["version"]: row["amplitude_uV"] for row in rows if row["pipeline"] == "controlled"}
    if set(erps) != set(ref["erp"]):
        raise ValueError("Incomplete ERP results")
    for version, value in erps.items():
        np.testing.assert_allclose(value, ref["erp"][version]["difference"], rtol=0, atol=1e-12)
    print("PILOT_CHECK_PASSED", erps)


if __name__ == "__main__":
    check_pilot()
