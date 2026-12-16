# Parameters of the study

**Status: frozen on November 26, 2026.** The values below were read in the sources
themselves (file and line in `docs/source_readings/`), before any EEG sample was
processed and before any outcome existed. The hash of the freeze commit is recorded in
`docs/progress.md`. The GEDAI preprint could only be read the day after the freeze
(bioRxiv does not serve it to a script, a browser was needed). It changed no value.
What it added is marked "preprint" below and dated in `docs/decisions.md`.
After the freeze, a change is a dated entry in `docs/decisions.md` with its reason, and
never follows from an outcome.

Three rules decide between sources that disagree. First, the senior author's instructions and
amendments (`docs/instructions.md`). Second, the published pipeline when a default
differs between versions, with the current default written next to it. Third, when a
paper and its own code disagree, the choice and its reason are in `docs/decisions.md`.

## 1. Sources and pinned versions

| Source | Version read | Credibility (0 to 10) |
|---|---|---|
| Kessler, Enge and Skeide (2025), Communications Biology 8:1039, doi 10.1038/s42003-025-08464-3 (main text, the Supplement is not on disk) | `material/` | 9, peer reviewed |
| Their code `kesslerr/m4d` | commit `c1afce437a912a8c4381da2b6e888be2c2407277` (July 11, 2025) | 8, what was run, not peer reviewed |
| Delorme (2023), Scientific Reports 13:2372, doi 10.1038/s41598-023-27528-0 | publisher PDF and Supplement | 9, peer reviewed |
| Its public code `sccn/eeg_pipelines` | commit `d456aa4e4789546d47ab2e1c8eefcfcff65770fb` (July 24, 2023) | 7 |
| Kappenman et al. (2021), NeuroImage 225:117465, and the scripts `lucklab/ERP_CORE` | commit `c18b43d70d791ca914d90410afe4ff06d6f7f429` (August 13, 2020) | 9 for the paper, 8 for the scripts |
| EEGLAB `sccn/eeglab` | commit `16cc13212f189403fea4f49f41635027a2327259` (November 25, 2026, 55 commits after tag 2026.0.0, version string `dev`) | 10 for what the code does |
| clean_rawdata | 2.11, commit `85eab7d22f00f1ed36392c96eb0774752d62bd11` | 10 |
| firfilt | 2.8, commit `ff8227f85816364e5cd26d9d22665091be4ead17` | 10 |
| ICLabel | 1.7, commit `644578bd34c77262ab5563ae4af5fb7269ccc81c` | 10 |
| EEG-BIDS | 10.5, commit `ea4df87b18634128ba6c315d9d54c85a3dac5dfb` | 10 |
| Picard `pierreablin/picard` (MATLAB code in `matlab_octave/`) | 0.8.2, commit `24a9523d1935edbf65b265ee3e513b0481437e60` (November 14, 2026) | 10 |
| GEDAI `neurotuning/GEDAI-master` (MATLAB, taken as the official implementation) | v1.8 plus two commits, `ebe71d67347b078004903a6ccee0b8df54bb2043` (November 10, 2026) | 10 for the code |
| GEDAI documentation: `README.md` and `Instructions_for_use.txt` of that commit, and the wiki `neurotuning/GEDAI-master.wiki` | wiki commit `13118003a48a738d19d0263c317714eb55df86be` (June 5, 2026, older than the code: it still gives 0.5 Hz as the default low-cut) | 6, authors' documentation |
| GEDAI in Python `neurotuning/gedai` (used only for its bundled test data, section 9.4) | 0.8.0, commit `ab0e0727aa218064803ea26e0cb98b5243a6f519` | 8 |
| Ros et al. (2025), "Return of the GEDAI", bioRxiv, doi 10.1101/2025.10.04.680449 | preprint, version 1 of October 7, 2025, full text read on November 27, 2026 | 5, not peer reviewed |
| Raw data, NEMAR `nm000132` (ERP CORE in BIDS), doi 10.82901/nemar.nm000132 | version 1.1.1, commit `289b03612d5fa32856ecfb2b38860be6ca4888fa` | 9 |

These are the commits installed on the compute server in `software/`. The analysis runs at exactly
these commits. If phase 2 pins another one, every default of the affected section is
read again first. The versions of the Delorme (2023) paper were EEGLAB 2022.1, firfilt
2.6, clean_rawdata 2.7, Picard plugin 1.0 and ICLabel 1.4. They are not reinstalled:
the published numerical settings are passed explicitly instead (sections 4 and 5).

Python for the decoding follows the environment file of m4d (`env/conda_environment.yml`):
Python 3.11.6, MNE 1.6.1, scikit-learn 1.3.1, braindecode 0.8.1, skorch 0.15.0, PyTorch
2.0.0, numpy 1.26.3. The paper prints braindecode "0.81", the environment file says 0.8.1.

## 2. Data

All 40 participants (sub-001 to sub-040), six recordings each, 240 recordings, read from
the sidecar files of `nm000132`: 1024 Hz, 30 scalp channels (FP1, F3, F7, FC3, C3, C5,
P3, P7, P9, PO7, PO3, O1, Oz, Pz, CPz, FP2, Fz, F4, F8, FC4, FCz, Cz, C4, C6, P4, P8,
P10, PO8, PO4, O2) and 3 EOG channels (HEOG_left, HEOG_right, VEOG_lower), BioSemi,
reference CMS, mains 60 Hz. Median duration per task: flankers 750 s, MMN 605 s, N170
576 s, N2pc 588 s, N400 421 s, P3 375 s. The EOG channels have no coordinates in
`electrodes.tsv`.

ERN and LRP are two analyses of one recording (`task-flankers`). The cleaning is done
once per recording, so there are 240 cleaned recordings per arm and 280 analyses.
Kessler et al. read the OSF copy (https://osf.io/thsqg/). The event counts of their
stored outputs equal those of the NEMAR copy for all participants and experiments
(checked on the 240 `events.tsv` files).

## 3. The seven experiments

Codes are the `value` column of `events.tsv`. Source: `m4d/src/config.py` lines 11 to
135, checked against the `Levels` of the NEMAR `events.json` files. For the flanker
task, use the codes, never the HED tags of `task-flankers_events.json`, which
contradict the `Levels` for codes 211, 212, 221 and 222.

| Experiment | Recording | Locked to | First class (codes) | Second class (codes) | Epoch (s) | Baseline (s) | Events per participant, first and second class |
|---|---|---|---|---|---|---|---|
| ERN | flankers | response | correct: 111, 121, 212, 222 | incorrect: 112, 122, 211, 221 | -0.6 to 0.6 | 51 samples before the preceding event (see below) | 250 to 398 (median 356), 2 to 138 (median 45) |
| LRP | flankers | response | left hand: 111, 112, 121, 122 | right hand: 211, 212, 221, 222 | -0.8 to 0.4 | -0.6 to -0.4 | 183 to 223, 179 to 219 |
| MMN | MMN | tone onset | standards: 80 | deviants: 70 | -0.4 to 0.8 | -0.2 to 0 | 785, 200 (sub-002: 653, 167) |
| N170 | N170 | stimulus | faces: 1 to 40 | cars: 41 to 80 | -0.4 to 0.8 | -0.2 to 0 | 80, 80 |
| N2pc | N2pc | stimulus | target left: 111, 112, 211, 212 | target right: 121, 122, 221, 222 | -0.4 to 0.8 | -0.2 to 0 | 160, 160 (sub-008: 159, 159. sub-011: 165, 165) |
| N400 | N400 | target word | related: 211, 212 | unrelated: 221, 222 | -0.4 to 0.8 | -0.2 to 0 | 60, 60 |
| P3 | P3 | stimulus | standards: the 20 codes with two different digits | deviants: 11, 22, 33, 44, 55 | -0.4 to 0.8 | -0.2 to 0 | 160, 40 |

Which class gets the label 0 and which the label 1 is decided by MNE when it numbers
the m4d labels (`mne.events_from_annotations`). The rule was not read in MNE itself, so
the pilot records it. It does not change balanced accuracy.

Rules that come with the table, from the m4d code except for the monitor delay:

- No trial is excluded for accuracy or reaction time. LRP pools correct and error
  responses. Scrambled images (N170), prime words (N400), the first 15 standards of the
  MMN (code 180) and the status codes 1 and 4 are not trials.
- N2pc, sub-008: the one event coded -99 is a left-target trial (`m4d/src/exceptions.py`
  lines 7 to 10). This gives 159 and 159.
- ERN baseline (`m4d/src/utils.py` lines 299 to 335): the stimulus events 11, 12, 21, 22
  stay in the event list. For each event, the mean of each channel over the 51 samples
  (199.2 ms at 256 Hz) that end just before its onset is computed on the continuous
  data. The epoch of event i has the baseline of event i-1 subtracted. The first epoch
  of the recording is dropped. Stimulus epochs are then discarded. The windows written
  for ERN in `config.py` are not used by the code. The 78 responses of the dataset that
  have no stimulus just before them are kept, as in m4d.
- Sampling rate: 1024 Hz to 256 Hz, once, on the continuous data, before any filter
  (`m4d/src/1-pre-multiverse.py` line 72). Epochs and decoding stay at 256 Hz.
- Monitor delay: 26 ms added to the onset of the visual stimulus events only (N170,
  N2pc, N400, P3, and the flanker stimuli 11, 12, 21, 22). Responses and the tones of
  the MMN are not shifted. This follows the paper and the ERP CORE scripts, not the m4d
  code, which shifts every event (`docs/decisions.md`, entry 1).
- Channels in the decoding: all 30 scalp channels, removed ones interpolated back
  (section 7). No EOG channel.
- Participants: all 40. A participant is left out of the decoding of one experiment only
  under the rule of section 8.4.

## 4. Common stream, before the branch

One MATLAB function runs these steps in this order on each of the 240 recordings. Every
option is written out in the call, because the command-line defaults of clean_rawdata
are not those of its window (BurstCriterion 5 and no rejection), and a misspelled option
name is silently ignored.

| Step | Call | Values and source |
|---|---|---|
| 1. Import | `load_raw_recording.m` of the study: the `.set` header read with `load`, every number cast to double, event codes turned into text, the `.fdt` data loaded by `eeg_checkset`, channel positions taken from the `electrodes.tsv` of the dataset, events checked against `events.tsv` | 33 channels, 1024 Hz. `pop_loadset` cannot read these files as they are and they hold no channel position (`docs/decisions.md`, November 27, 2026) |
| 2. Monitor delay | `latency + 0.026 * EEG.srate` for the visual stimulus events of section 3 | 26.624 samples at 1024 Hz, latencies stay fractional |
| 3. Resampling | `pop_resample(EEG, 256)` | Default anti-aliasing of `pop_resample.m` lines 94 to 99 and 317 to 318: Kaiser FIR, cutoff `fc = 0.9` and transition width `df = 0.2`, both in pi rad per sample as the help text gives them. The path taken (with or without the Signal Processing Toolbox) is logged |
| 4. EOG set aside | `pop_select(EEG, 'nochannel', {'HEOG_left','HEOG_right','VEOG_lower'})`. The three channels are saved apart, at 256 Hz, unreferenced | The stream continues with the 30 scalp channels. `docs/decisions.md`, entry 3 |
| 5. DC removal | `pop_rmbase(EEG, [], [])` | Mean of each channel over the whole recording (no boundary yet) |
| 6. Average reference | `pop_reref(EEG, [])` | Average of the 30 scalp channels, no channel added, rank 29 |
| 7. High-pass | `pop_eegfiltnew(EEG, 'locutoff', 0.5)` | Hamming windowed sinc FIR, zero phase, one pass with the group delay removed. At 256 Hz: order 1690 (1691 points, 6.6 s), transition band 0.5 Hz, passband edge 0.5 Hz, cutoff at -6 dB 0.25 Hz (`pop_eegfiltnew.m` lines 192 to 260, arithmetic in `docs/source_readings/eeglab_preproc.md`) |
| 8. Bad channels, bad segments, bad windows | `pop_clean_rawdata` with the options below | clean_rawdata 2.11 |
| 9. Average reference again | `pop_reref(EEG, [], 'interpchan', [])` | Removed channels are interpolated (spherical splines), enter the average, and are removed again. With K channels left the rank is K - 1 |
| 10. Rank check | Number of eigenvalues above 1e-7 of the covariance of the whole recording in double precision, and `rank()` of the data | Expected K - 1. Another value stops the recording and is reported |
| 11. Save | The dataset given to both arms, with `EEG.etc.clean_channel_mask`, `EEG.etc.clean_sample_mask` and `EEG.chaninfo.removedchans` | Both arms read this one file |

Options of step 8, all passed explicitly:

| Option | Value | Published pipeline and current default |
|---|---|---|
| `FlatlineCriterion` | 4 | Script of Delorme (2023): 4. The paper gives no value. Current default 5 |
| `ChannelCriterion` | 0.9 | the senior author's instruction and the text of Delorme (2023): 0.9. Its public script: 0.85. Current default 0.8 |
| `LineNoiseCriterion` | 4 | Paper, script and current default: 4 |
| `Highpass` | `'off'` | Script: off (the filter of step 7 was applied before). Command-line default: [0.25 0.75] |
| `BurstCriterion` | 20 | Paper, script and window default: 20. Command-line default: 5 |
| `BurstRejection` | `'on'` | Paper and script: segments are removed, not corrected. Command-line default `'off'` |
| `Distance` | `'Euclidian'` | Script. Any other spelling runs the Riemannian variant |
| `WindowCriterion` | 0.25 | Script and current default. With 27 to 29 channels this is 7 channels, with 30 it is 8 |
| `WindowCriterionTolerances` | [-Inf 7] | Script and current default |
| `ChannelCriterionMaxBadTime` | 0.5 | Current default, not set in the script |
| `NumSamples` | 50 | Current default (RANSAC subsets). The generator is reset inside `clean_channels.m` line 114, so the result is repeatable |
| `BurstCriterionRefMaxBadChns` | 0.075 | Current default |
| `BurstCriterionRefTolerances` | [-Inf 5.5] | Current default |
| `MaxMem` | 64 | Current default. The result of ASR depends on it, so it is fixed |

How segments are rejected: a sample is kept when the summed absolute difference across
channels between the data before and after ASR is below 1e-8, kept runs of 5 samples or
fewer are also removed, and the kept samples are the original ones (`clean_artifacts.m`
lines 280 to 296). Then windows of 1 s with 66% overlap are removed when more than
25% of the channels exceed 7 robust standard deviations of their own RMS
(`clean_windows.m`). After the call the script checks that `clean_sample_mask` exists,
because an error inside ASR is caught silently by clean_rawdata.

Environment of every MATLAB step: R2025b on the compute server, EEGLAB options taken from the
pinned repository and saved with each run (`option_single`, `option_computeica`,
`option_scaleicarms`), the GPU hidden from MATLAB (`CUDA_VISIBLE_DEVICES` empty) so that
no result depends on the card, and 4 computational threads.

## 5. Arm A: Picard ICA and ICLabel

| Step | Call | Values and source |
|---|---|---|
| ICA | `pop_runica(EEG, 'icatype', 'picard', 'mode', 'standard', 'maxiter', 500, 'pca', r)` with r the rank of step 10 | `mode = 'standard'` is the Infomax mode (`pop_runica.m` lines 123 to 124 name it "Infomax picard.m", `picard/README.rst` line 38). Logistic density, `tol = 1e-8`, `m = 7`, `ls_tries = 10`, `lambda_min = 0.01`, `extended = false`, identity start, no random number |
| ICLabel | `pop_iclabel(EEG, 'default')` | Standard classifier of ICLabel 1.7. Classes in order: Brain, Muscle, Eye, Heart, Line Noise, Channel Noise, Other |
| Flag | `EEG.reject.gcompreject = p(:,2) >= 0.9 | p(:,3) >= 0.9` | Muscle or Eye at 0.90 or more. No other class is removed |
| Remove | `pop_subcomp(EEG, [], 0)` | The data become the projection of the kept components |

Three points read in the code decide this arm.

- EEGLAB adds no `maxiter` and no rank reduction for Picard on the command line. Without
  `'maxiter'` Picard stops at 100 iterations, and without `'pca'` it receives data of
  deficient rank and only warns (`pop_runica.m` lines 549 to 571). Both are passed.
- The public script of Delorme (2023) calls Picard without `'mode'`, which is the
  orthogonal mode at this commit. The paper says Infomax and the senior author asks for Infomax, so
  `'mode','standard'` is used (`docs/decisions.md`, entry 5).
- `pop_icflag` tests `> 0.9` and `< 1`, so a probability of exactly 1 would not be
  flagged. The flags are set directly with `>=` (`docs/decisions.md`, entry 6). The
  pilot counts how many components the two rules treat differently.

Recorded per recording: rank, number of components, iterations done and last gradient
norm (from the Picard log, the only trace of convergence), the seven probabilities of
every component, the number of components removed per class, and the time taken.
ICLabel reseeds MATLAB's generator from the clock (`eeg_rpsd.m` line 33), so any later
random step sets its seed after it.

## 6. Arm B: GEDAI

Function `GEDAI.m` of `neurotuning/GEDAI-master` at commit `ebe71d6`, called on the same
file as arm A. Arguments and defaults read in `GEDAI.m` lines 118 to 207:

| Argument | Default | Controlled arm | Native pipeline |
|---|---|---|---|
| `artifact_threshold_type` | `'auto'` | `'auto'` | `'auto'` |
| `epoch_size_in_cycles` | 12 | 12 | 12 |
| `lowcut_frequency` | 0.1 Hz (zero-phase Haar wavelet high-pass) | 0 (high-pass off, each channel only zero-centred, `GEDAI.m` lines 584 to 602) | 0.1 |
| `ref_matrix_type` | `'precomputed'` | `'precomputed'` | `'precomputed'` |
| `parallelize` | true | true | true |
| `visualize_artifacts` | false | false | false |
| `ENOVA_threshold_per_epoch` | Inf (no epoch rejected) | Inf | Inf |
| `ENOVA_threshold_per_channel` | Inf (no channel rejected) | Inf | Inf |
| `signal_type` | `'eeg'` | `'eeg'` | `'eeg'` |
| `smoothing_window_seconds` | Inf | Inf | Inf |

- The window of the plugin (`pop_GEDAI.m` lines 19 to 25, 84, 87 and 116 to 125) has
  the same defaults: `'auto'`, 0.1 Hz, and the two boxes "Reject bad epochs" and "Reject
  bad channels" unchecked, which passes Inf. The value 0.95 shown next to them is used
  only when a box is checked.
- High-pass. The common stream has already filtered at 0.5 Hz, so the internal 0.1 Hz
  wavelet high-pass is switched off in the controlled arm, as the instructions ask. All
  other arguments stay at their defaults. The authors' own guidance names this case:
  0 Hz "when data have already been high-passed" before GEDAI (`README.md`, low-cut
  guidance, written there for a causal filter. The filter of step 7 is zero phase).
- Leadfield. With `'precomputed'` the channel labels are matched to the template of the
  plugin without regard to case (`GEDAI.m` lines 1604 to 1613), and a label that is not
  found stops the run. The pilot confirms that the 30 labels are found.
- Reference. For EEG, GEDAI applies its own average reference once to the channels it
  receives (`GEDAI.m` lines 215 to 221 and 559 to 580), together with the matching
  reference of its leadfield. It is left on: an average reference applied to data that
  are already average-referenced is not a second filtering, and GEDAI needs the data
  and the leadfield in the same reference. The two arms are brought to one identical
  reference in section 7, which is exact because re-referencing is linear.
- No sample and no channel is removed by GEDAI in the controlled arm (both ENOVA
  thresholds at Inf), so both arms keep the same samples and trials. The pilot checks
  that the output has the same number of samples and channels as the input.
- Recorded per recording: the SENSAI score overall and per band, the threshold per band,
  ENOVA (share of variance removed) overall, per band, per epoch and per channel, the
  removed signal (`EEGartifacts`), the time taken. SENSAI is reported and never used to
  rank the methods.

Other points read in the code and the documentation:

- Random numbers. The threshold search draws a subset of epochs from a local stream
  with a fixed seed (`auxiliaries/SENSAI_fminbnd.m` lines 7 to 8), so a run is
  repeatable.
- Parallel computing and the card. With `parallelize = true` GEDAI uses `parfor`, and
  the card for its wavelet high-pass when one is visible (`GEDAI.m` line 611). The card
  is hidden from MATLAB (section 4). The pilot runs the pilot recording with
  `parallelize` true and false and compares the outputs.
- Channels. The wiki FAQ says no montage is required, that GEDAI was tested from 10 to
  256 channels, that 6 is the minimum, and that fewer channels give a weaker cleaning
  of complex noise. Preprint: the authors' own tests used 64 channels (simulated EEG),
  27 channels (resting EEG) and 32 channels (a visual oddball), so the 27 to 30 channels
  of this study are inside the range they tested. The preprint names as its first
  limitation that GEDAI depends on a good match between the leadfield model and the
  true electrode positions. ERP CORE has template positions only.
- Version. The preprint used GEDAI v1.0 with an epoch size of 1 s. The pinned code
  (v1.8) defines the epoch as 12 cycles per wavelet band. The pinned code is what runs.
- Comparison made in the preprint. ICLabel there followed extended Infomax, and for
  mixed noise only the components labelled brain or other were kept. ASR was used to
  correct, not to reject. Both differ from arm A here, which follows the senior author's instructions
  and Delorme (2023). The preprint ran on processors with parallel computing and no
  card, as here.
- Length and rate. The FAQ asks for more than 30 s of data and recommends 200 to 250 Hz.
  The recordings last 328 s or more and are at 256 Hz, the rate of Kessler et al.
- What SENSAI and ENOVA are (FAQ): ENOVA is the variance of the removed signal as a
  share of the variance of the input. SENSAI is the fit between the cleaned data and
  the leadfield model, "higher is better", and "can vary between recordings and
  montages".

## 7. After the branch, identical for both arms

1. Removed channels are interpolated back from the original list of 30 channels:
   `pop_interp(EEG, chanlocs30, 'spherical')`.
2. Average reference over the 30 channels: `pop_reref(EEG, [])`. Both arms are now in
   exactly the same reference, whatever reference the cleaning step used inside.
3. The continuous dataset is saved, with its boundary events, and read in Python with
   MNE. No low-pass filter, no detrending, no autoreject, no amplitude rejection.
4. Epochs with `mne.Epochs` as in `m4d/src/multiverse.py` lines 154 to 162: windows and
   baselines of section 3, `detrend=None`, `proj=False`, `preload=True`. Event times are
   rounded to the nearest sample by MNE.
5. An epoch is kept only if all its samples, and for the ERN the samples of its
   baseline, lie inside one continuous kept segment. The list of kept trials is built
   once from the common stream and applied to both arms. The pilot asserts that the two
   arms have the same trials and the same event samples.

These choices fix one path of the multiverse of Kessler et al.: 0.5 Hz high-pass, no
low-pass, average reference, no detrending, 200 ms baseline, no autoreject
(`docs/decisions.md`, entry 8).

## 8. Decoding

Both decoders follow the m4d code, run with the library versions of its environment
file (section 1). Where the code leaves a library default, the value below was read in
the authors' printed outputs or in a neighbouring library version (braindecode 0.8, MNE
1.6.0, scikit-learn 1.3.2), as marked in `docs/source_readings/m4d_decoding.md`. The
pilot prints the defaults of the exact versions (`net.get_params()`, the optimizer, the
folds) into `env/`. If one differs from what is written here, the default of the m4d
environment is the one used, and the difference is reported.

### 8.1 EEGNet (`m4d/src/eegnet.py`)

| Item | Value |
|---|---|
| Input | All kept trials, 30 channels, whole epoch with its baseline (308 samples for N170 in the authors' notebook), as returned by `epochs.get_data()` (volts in MNE, to confirm in the pilot) |
| Scaling | `exponential_moving_standardize(trial, factor_new=0.001, init_block_size=None, eps=1e-4)`, each trial apart, before the split (line 102) |
| Model | `EEGClassifier("EEGNetv4", criterion__weight=class weights, module__final_conv_length='auto', train_split=None, max_epochs=200, batch_size=16, module__sfreq=256)` (lines 117 to 125) |
| Library defaults at the exact versions (printed on the compute server, `env/python_setup.txt`) | F1 = 8, D = 2, F2 = 16, kernel length 64, average pooling, dropout 0.25. Loss: cross-entropy on the raw outputs (the "negative log-likelihood" of the paper). Optimizer SGD, learning rate 0.01, momentum 0, weight decay 0. Training batches shuffled, last incomplete batch dropped |
| Class weights | `compute_class_weight('balanced')` on the labels of all trials (line 111) |
| Cross-validation | Stratified 5-fold, shuffled. m4d leaves `random_state=None` after a global seed of 108. Here `StratifiedKFold(5, shuffle=True, random_state=108)`, computed once per participant and experiment and saved |
| Seed | `set_random_seeds(108, cuda=False)` before the cross-validation of each participant, experiment and arm (line 105) |
| Device | CPU, one thread per process, as in m4d (lines 23 and 105) |
| Score | Balanced accuracy on each test fold, mean of the 5 folds: one value per participant, experiment and arm |

### 8.2 Time-resolved logistic regression (`m4d/src/sliding.py`)

`make_pipeline(StandardScaler(), LogisticRegression(solver="liblinear",
class_weight='balanced'))` (L2 penalty, C = 1, tolerance 0.0001, 100 iterations at
most), in `SlidingEstimator(..., scoring="balanced_accuracy")`, scored with
`cross_val_multiscore(..., cv=10)`: stratified 10-fold without shuffling, at every
sample of the epoch at 256 Hz, mean over folds. One time course per participant,
experiment and arm. The folds are saved and are the same for both arms.

### 8.3 Group level, as in the paper

Per experiment and arm: `mne.stats.permutation_cluster_1samp_test(X - 0.5,
threshold=None, n_permutations=1024, tail=1, seed=20261126)` across participants, where
`threshold=None` is the t value of p = 0.05, one tail. The T-sum is the sum of the t
values over all clusters with p at or below 0.05, and 0 when there is none. The paper
reports this fixed threshold. The committed m4d code runs a later TFCE variant
(`m4d/src/utils.py` lines 628 to 629), which is not used. m4d sets no seed here.

Second summary of the paper, per participant: mean accuracy over the time points at or
after the end of the baseline (ERN -0.2 s, LRP -0.4 s, others 0 s, `m4d/src/config.py`
lines 101 to 102).

### 8.4 Trials needed

A participant enters the decoding of an experiment only with at least 10 kept trials in
each class, the smallest number that allows the stratified 10-fold split. The rule
applies to both decoders and both arms alike (the trials are the same). In the raw
events, ERN has 2 error trials for sub-005 and 9 for sub-009. Kessler et al. state no
number. Left-out participants are listed in the results.

### 8.5 Controls on the decoding

- Decoding from the eyes alone: the same two decoders, same trials and folds, on the two
  bipolar EOG channels (HEOG_left minus HEOG_right, VEOG_lower minus FP2 before any
  reference, as in `m4d/src/utils.py` lines 112 to 113), high-passed at 0.5 Hz with the
  filter of step 7. One value per participant and experiment, the same for both arms.
- Decoding from what each method removed: the same decoders on the removed signal (input
  of the branch minus output, in the reference of section 7).
- Across participants, the correlation between the decoding difference of the two arms
  and the difference of their residual ocular and muscle measures (section 9.3).

## 9. Other outcomes

### 9.1 No percentage of significant channels

The senior author dropped this outcome on November 26, 2026 (`docs/instructions.md`, amendments).
What was read about it is kept in `docs/source_readings/delorme2023.md`.

### 9.2 ERP effect and morphology (accepted by the senior author on November 26, 2026, `docs/decisions.md`)

Channels and windows come from the ERP CORE, never from the data of an arm. Channels:
`m4d/src/config.py` lines 129 to 135. Windows: line 29 of the script
`Measurement_Window_Noise.m` of each component in `lucklab/ERP_CORE`.

| Component | Channel | Window (ms) | Difference wave |
|---|---|---|---|
| ERN | FCz | 0 to 100 | incorrect minus correct |
| LRP | C3 and C4 | -100 to 0 | contralateral minus ipsilateral to the responding hand |
| MMN | FCz | 125 to 225 | deviant minus standard |
| N170 | PO8 | 110 to 150 | face minus car |
| N2pc | PO7 and PO8 | 200 to 275 | contralateral minus ipsilateral to the target |
| N400 | CPz | 300 to 500 | unrelated minus related |
| P3 | Pz | 300 to 600 | deviant minus standard |

Per participant and arm: the mean amplitude of the difference wave in the window, from
the epochs of section 7. Reported per arm: the mean, Cohen's dz across participants,
and per participant the amplitude divided by its standardized measurement error
(bootstrap over trials, Luck et al., 2021, Psychophysiology 58:e13793). Morphology: the
correlation between the two arms of the grand-average difference wave over the whole
epoch, and their root mean square difference. The grand averages of both arms and of
the common stream before the branch are plotted for the pilot check.

### 9.3 Artifacts and signal loss, independent of the task

All are computed on the continuous data of section 7 (30 channels, same samples in both
arms), and also on the common stream before the branch, which is the reference level.

| Measure | Definition |
|---|---|
| Residual blink | Blinks are found once per recording on the bipolar VEOG (band 1 to 10 Hz): local maxima above the median plus 5 robust standard deviations (1.4826 times the median absolute deviation), at least 0.5 s apart. Blink-locked average from -0.5 to 0.5 s. Measure: peak-to-peak amplitude of that average, mean of FP1 and FP2, divided by the same value before the branch |
| Residual horizontal eye movement | R squared of the regression of F8 minus F7 on the bipolar HEOG, over the whole kept recording, divided by the same value before the branch |
| Residual high-frequency (muscle) activity | Welch spectrum (1 s Hamming windows, half overlap). Mean power from 70 to 110 Hz, in dB relative to the value before the branch, averaged over the peripheral channels FP1, FP2, F7, F8, C5, C6, P7, P8, P9, P10, O1, O2. The band avoids 60 Hz and stays below the anti-aliasing edge |
| Signal removed | Sum of squares of (input minus output) divided by the sum of squares of the input, over channels and samples. For GEDAI its own ENOVA is reported next to it |
| Data and trials rejected | Percentage of samples removed by clean_rawdata and of trials lost per class (identical in both arms of the controlled comparison, different in the native pipelines) |
| Channels | Number and names of channels removed and interpolated |
| Runtime and failures | Wall-clock time of the cleaning step alone per recording, same machine and threads, and every failure with its message |

### 9.4 Data with a known clean signal

The Python package of the GEDAI authors bundles one pair of files
(`gedai/data/__init__.py` lines 20 to 29): `simulated_clean_EEG_2.set`, a simulated
clean EEG, and `SNR=0.35481 contamination=25 clean_EEG_dataset_2.set +
EOG_EMG_NOISE_dataset_1.set`, the same signal with recorded ocular and muscle noise
added. The MATLAB repository holds three example files without a clean counterpart
(`example data/`). Preprint: its full set of simulated and semi-synthetic data "will
be released as a standalone resource upon publication" under the name BEAR, so it is
not available yet.

Validation on that pair, descriptive only (one recording): both cleaning steps are
applied to the contaminated file with the settings of sections 5 and 6, without any
change, after the same 0.5 Hz filter and average reference. Reported per method:
correlation with the clean signal per channel, relative root mean square error, and the
same two values for the contaminated file before cleaning. Two cautions go with it in
the paper: the clean signal was simulated by the GEDAI authors from dipoles in a head
model (SEREEGA with the New York head, 64 channels, 256 Hz, 100 s in the preprint),
which fits GEDAI's own assumption about brain signals better than real EEG does, and
one recording supports no statistical test. The number of channels and the duration of the pair are read in
the pilot.

## 10. Secondary analysis: the native pipelines

- EEGLAB: the common stream and arm A as written above. This already is the published
  EEGLAB pipeline, with the average reference the senior author asks for.
- GEDAI: as its authors recommend in the wiki FAQ ("Where does GEDAI fit into a
  standard EEG preprocessing pipeline?"): channel labels, non-brain channels removed,
  downsampling, band-pass filter with line-noise removal "if needed", GEDAI, epochs.
  They add that bad channels need not be removed first. So: steps 1 to 4 of section 4
  (same events, 256 Hz, the 30 scalp channels), the 0.5 Hz high-pass of step 7, no
  low-pass and no line-noise step (as in the EEGLAB pipeline), no clean_rawdata, then
  `GEDAI(EEG)` with every default of section 6 (0.1 Hz low-cut, `'auto'`, no epoch or
  channel rejected), then section 7. Preprint: for its own ERP test the authors
  band-passed at 1 to 40 Hz, average-referenced, then ran GEDAI with defaults, with no
  bad-channel and no bad-epoch rejection, which agrees with this definition except for
  the filter band. Power at 60 Hz is reported for both pipelines
  (`docs/decisions.md`, entry 16).
- The two native pipelines can keep different samples and trials. Each is scored on its
  own kept trials. The folds are drawn once on the complete trial list of the recording
  and each pipeline uses its kept trials inside them. Data loss is reported next to
  every score.

## 11. Leakage (section 8 of the instructions)

The main analysis follows Kessler et al.: the cleaning step sees the whole recording.
Sensitivity analysis, on N170 with all participants, as in `m4d/src/latent_leak/`: the
continuous recording is cut into 5 contiguous segments of equal duration, which are the
5 folds. Leaky: the cleaning is fitted on the whole recording. Sealed: for each fold,
ICA and the ICLabel flags are fitted on the 4 training segments and applied to the test
segment, and GEDAI is run apart on the training segments and on the test segment.
EEGNet as in 8.1 on these folds. Reported per arm: leaky minus sealed, and whether the
difference between arms changes.

## 12. Seeds and shared draws

One number, 20261126, seeds everything that is not fixed by a source. Folds (8.1, 8.2)
are computed once per participant and experiment from the common trial list and saved.
The EEGNet seed 108 is that of m4d. Bootstrap indices over participants (20,000 draws)
and over trials (standardized measurement error, 1,000 draws) are generated once, saved,
and used for both arms. MATLAB sets `rng(20261126, 'twister')` at the start of each
recording and again after ICLabel. Picard starts from the identity and uses no random
number. Every seed and every saved index file is listed in `env/`.

## 13. Statistics

- Unit: the participant. Every comparison is paired, arm B (GEDAI) minus arm A (ICA and
  ICLabel), within experiment.
- Primary outcome of each family, per experiment: (1) EEGNet balanced accuracy, (2)
  time-resolved decoding, mean accuracy after the baseline per participant, (3) the
  ERP difference amplitude divided by its standardized measurement error (9.2), (4)
  residual blink ratio, (5) residual high-frequency power. Everything else is secondary
  and labelled so.
- Per experiment and outcome: the mean difference, its 95% confidence interval by
  percentile bootstrap over participants (20,000 draws, shared indices), Cohen's dz
  (mean difference divided by the standard deviation of the differences), a two-sided
  paired t-test, and the Wilcoxon signed-rank test as a check of robustness.
- Correction: Holm over the seven experiments within each primary outcome, family-wise
  alpha 0.05. ERN and LRP share a recording, so the seven tests are not independent.
  Holm stays valid under dependence.
- Time-resolved decoding at the group level: the T-sum of each arm (8.3) with a
  bootstrap interval of the difference of T-sums over participants (2,000 draws, the
  cluster test recomputed in each), and a two-tailed cluster permutation test on the
  difference of the two time courses (same function, `tail=0`, 1024 permutations).
- Across experiments: the sign and size of the difference in each of the seven, and a
  linear mixed model of the participant differences with a random intercept per
  participant and the experiment as a fixed factor. No single winner is declared from
  one paradigm.
- An equal result is a result. No outcome is added, dropped or redefined after the
  freeze without a dated entry in `docs/decisions.md`.

## 14. What the pilot must confirm (issue 4)

One participant and one experiment, end to end: event counts against section 3, 30 and
3 channels, duration, percentage of data rejected, rank K - 1, Picard convergence, the
count of components for which `>= 0.9` and `pop_icflag` differ, the path ICLabel ran
(compiled or not), identical samples and trials in both arms, that GEDAI finds the 30
channel labels in its template, that its output has the size of its input and does not
depend on `parallelize`, the channels and duration of the pair of files of section 9.4, the library defaults of 8.1, the unit of the data given to
EEGNet (the scaling uses `eps = 1e-4` on values in volts), and the ERP shape against
the published ERP CORE waveforms.
