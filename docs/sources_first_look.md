# First look at the sources (November 26, 2026)

Read directly in the sources on the day the project was created, to give phase 1 a
start. Phase 1 must still verify each line in the source itself and complete it; this
file is not the frozen parameter file.

## Kessler, Enge and Skeide 2025 (Methods of `material/Kessler2025_CommBiol_s42003-025-08464-3.pdf`)

- Data: ERP CORE from https://osf.io/thsqg/, 40 participants, 30 scalp electrodes and
  three EOG channels (two lateral, one below the right eye). ERN and LRP come from the
  same recording, analysed differently. Code: https://github.com/kesslerr/m4d, large
  files at https://zenodo.org/records/14223514.
- Software: MNE 1.6.1, Python 3.11.6, braindecode 0.8.1 (EEGNet v4), scikit-learn 1.3.1,
  autoreject 0.4.3.
- Events: only the relevant triggers kept (their Table 1). ERN and LRP are locked to the
  button press, the others to stimulus onset. ERN uses a pre-stimulus baseline, not a
  pre-response one. LRP is decoded as left versus right response, N2pc as left versus
  right target.
- Stimulus event times shifted forward by 26 ms (LCD delay). Data downsampled from
  1024 Hz to 256 Hz. Bipolar EOG built as HEOG left minus right and VEOG lower minus Fp2.
- Epochs of 1.2 s (their Table S5): 0.2 s added at the end for ERN and LRP, at the
  beginning for the others. Baseline 200 ms (as Kappenman et al., except ERN) or 400 ms,
  or none, depending on the forking path.
- Their ICA: Picard through MNE, 500 iterations at most, 20 components, fitted on a copy
  high-passed at 1 Hz, applied to the unfiltered data; ocular components by
  `find_bads_eog`, muscle components by `find_bads_muscle`.
- EEGNet: exponential moving standardization of the trials, class weights per
  participant, shuffled stratified 5-fold cross-validation, batch size 16, ELU, dropout
  0.25, learning rate 0.01, SGD, negative log-likelihood loss, 200 training epochs at
  most, balanced accuracy averaged over the five test folds (their Tables S7 and S8).
- Time-resolved decoding: each time point and channel standardized across trials,
  logistic regression (liblinear, L2, C = 1, tolerance 0.0001, 100 iterations at most)
  in MNE's SlidingEstimator, class weights, balanced accuracy (their Table S9). The
  remaining lines of that section (cross-validation, group statistics, the leakage
  discussion) were not read yet.
- Decoding uses all scalp electrodes.

## GEDAI, official MATLAB code (https://github.com/neurotuning/GEDAI-master)

- Cloned on the compute server in `software/GEDAI-master`: commit `ebe71d67347b078004903a6ccee0b8df54bb2043`
  (November 10, 2026), two commits after tag `v1.8`; the header of `GEDAI.m` says v 1.8.
- Defaults read in `GEDAI.m`: `artifact_threshold_type = 'auto'`,
  `epoch_size_in_cycles = 12`, `lowcut_frequency = 0.1` Hz, `ref_matrix_type =
  'precomputed'`, `parallelize = true`, `visualize_artifacts = false`,
  `ENOVA_threshold_per_epoch = inf`, `ENOVA_threshold_per_channel = inf`, `signal_type =
  'eeg'`, `smoothing_window_seconds = Inf`.
- **The default internal high-pass is 0.1 Hz, not 0.5 Hz** (a zero-phase Haar wavelet
  high-pass). `lowcut_frequency = 0` switches it off (the channels are then only
  zero-centred). This is the setting to consider for the controlled comparison, where
  the common stream has already filtered at 0.5 Hz; the native pipeline keeps 0.1.
- For `signal_type = 'eeg'` an average reference is applied inside GEDAI. In the
  controlled arm the input is already average-referenced with EEGLAB's procedure that
  interpolates the removed channels for the reference; a plain average over the
  remaining channels is not the same reference when channels were removed. To settle in
  phase 1: read what the code does exactly, and bring GEDAI's output back to the common
  reference (re-referencing is linear, so this is exact).
- Outputs include `EEGartifacts` (the removed signal, input = clean + artifacts), the
  SENSAI score overall and per band, and ENOVA (share of variance removed) overall, per
  epoch, per band and per channel. `EEGartifacts` gives the "signal removed" measure and
  the control decoding from the removed signal without extra work.
- Licence: PolyForm Noncommercial 1.0.0, with a pending patent mentioned in the README.
  Academic use is allowed; the paper must state it. The method paper cited by the README
  is a bioRxiv preprint (Ros et al., 2025), not peer reviewed at the time of reading.
- A Python version exists (https://github.com/neurotuning/gedai); the MATLAB plugin is
  taken as the official implementation unless the authors say otherwise.

## Other sources cloned on the compute server (`software/`)

- EEGLAB `sccn/eeglab` with its submodules, commit `16cc13212` (55 commits after tag
  `2026.0.0`). Phase 2 pins a release and the plugin versions.
- `kesslerr/m4d` (shallow clone) and `pierreablin/picard`.

## Raw data

- NEMAR `nm000132` (https://doi.org/10.82901/nemar.nm000132), commit `289b036`, 641
  annexed files, 18.8 GB, fetched by `code/download_data.sh` with SHA256 checks. The
  NEMAR copy merges the ERN and LRP recordings into `task-flankers`.

## Choices the instructions leave open (to write in `docs/decisions.md` before the run)

- Which single forking path of the multiverse is used for the settings the senior author did not
  fix: low-pass filter (none in the EEGLAB pipeline), baseline (200 ms as in Kappenman
  et al., pre-stimulus for ERN), detrending (none), autoreject (none).
- ASR rejects segments of continuous data, so some trials disappear, identically in both
  arms; Kessler et al. kept all trials except with autoreject in reject mode. The trial
  counts are reported against theirs.
- Downsampling to 256 Hz before or after the cleaning step (the same for both arms).
- Whether the EOG channels enter the cleaning step (ICA, GEDAI's leadfield needs scalp
  positions) or are kept aside for the residual ocular measure only.

## Delorme 2023, "EEG is better left alone" (full text read on Europe PMC, PMC9911389)

**November 26, 2026: the senior author dropped this metric from the study** (`docs/decisions.md`). The
notes below are kept for the record and for the pipeline settings of that paper.

- Metric: for each participant, 50 epochs drawn at random with replacement from each
  condition, an unpaired t-test per channel (`ttest_cell` of EEGLAB) on the potential
  averaged over a 100 ms window, p < 0.05, the percentage of significant channels,
  repeated 20,000 times and averaged: one value per participant.
- For methods that remove trials, the paper bootstraps the number of remaining trials
  instead of 50, "since significance is affected by the number of trials". In this
  study both arms keep the same trials, so the 50-trial version applies to both; the
  choice is written in the parameter file.
- Comparison of methods: pairwise difference across participants, confidence interval
  and significance from 20,000 bootstraps. Participants with more than 75% of the trials
  of a condition rejected are left out.
- **The 100 ms window was chosen on the data** in that paper (latency of the maximum
  percentage of significant channels, in 50 ms steps, plus and minus 50 ms, on data
  high-passed at 0.5 Hz, no baseline). Here the window must not be chosen on either
  arm's output. Two defensible choices to settle in phase 1: the same procedure applied
  to the common stream before the branch, or the measurement windows published by
  Kappenman et al. (2021) for each component. Both can be reported.
- The paper's optimized pipelines used no re-referencing and no baseline, and epochs
  from -0.3 to 0.7 s. The senior author's instructions ask for the average reference here.
- Several ERP CORE conditions have fewer than 50 trials (for example the errors of the
  ERN); drawing 50 with replacement is still possible, and the counts are reported.
