# Decisions

One dated entry per choice the instructions do not dictate, with the reason.

Passages between two HTML comments named internal (quotes of emails, notes on machines
and accounts) are left out of the public copy of this repository by
`code/export_public.sh`, which also writes roles in place of names.


## November 26, 2026: no percentage of significant channels (the senior author)


- The first outcome of section 6 (the signal-detection metric of Delorme 2023) is
  dropped: not computed, not reported. The question of its 100 ms window is void.
- The decoding analyses of Kessler et al. (EEGNet with balanced test accuracy,
  time-resolved logistic regression with the cluster T-sum) are the main measures of
  signal detection.
- The artifact and signal-loss measures of section 6 stay, with the two controls on the
  decoding: decoding from the EOG channels alone, and decoding from the signal each
  method removed (input minus output).
- Section 9 still asks for a column "signal-detection performance" and a conclusion on
  "statistical detection power". Proposed to the senior author the same day, and planned unless he
  says no: the effect size of each ERP component itself, as part of the "changes in ERP
  amplitude/morphology" he asks for. For each component, the condition difference is
  measured at the electrode and in the time window published for ERP CORE (Kappenman et
  al., 2021, NeuroImage 225:117465), so nothing is chosen on the data of either arm.
  Reported per arm: the paired effect size across participants (Cohen's dz, its
  difference between arms with a confidence interval from a bootstrap over participants,
  same draws for both arms), and per participant the difference amplitude divided by its
  standardized measurement error (Luck et al., 2021, Psychophysiology 58:e13793), which
  allows a paired test between arms.
- Delorme (2023) stays the source of the "Delorme-style" EEGLAB settings (bad-channel
  correlation, line-noise criterion, the ICLabel thresholds).


## November 26, 2026, 11:17: ERP effect size accepted, controls on the decoding kept (the senior author)


- The ERP effect size proposed above (Cohen's dz at the ERP CORE electrode and window,
  and the difference amplitude over its standardized measurement error) is accepted. It
  is the second measure of detection power next to decoding.
- The metric he recalls is the control on the decoding: decoding from the signal each
  method removed (input minus output), with decoding from the EOG channels alone. It is
  kept. It is what tells whether a decoding gain comes from brain activity that was
  preserved or from artifact that was left in.
- Agreement across the seven experiments is reported (how many experiments favor each
  arm, with the per-experiment intervals), but it is not taken as proof by itself: an
  ocular confound has the same sign in every task where eye movements follow the
  condition (N2pc and LRP at least, where the target side or the response hand is lateralized), so a method that leaves more ocular signal
  could win consistently for the wrong reason. The two controls above are read before
  any conclusion from consistency.

## November 26, 2026: choices of phase 1 (reading the sources, issue 2)

Each entry is a choice the instructions do not dictate, made before any data was
processed. The values are in `docs/parameters.md`, the evidence with file and line in
`docs/source_readings/`. The senior author can overrule any of them before the full run at no cost.

1. **Monitor delay: visual stimuli only.** The paper of Kessler et al. says "Stimulus
   event times were shifted forward by 26 ms to account for the delay of the LCD
   monitor". Their code adds 26 ms to every event of every experiment
   (`m4d/src/1-pre-multiverse.py` line 69), so also to the button presses of ERN and LRP
   and to the tones of the MMN, which no monitor delays. The ERP CORE scripts shift the
   stimulus codes only (ERN script 1, line 38) and do not shift the MMN at all. This
   study follows the paper and the ERP CORE: 26 ms on visual stimulus onsets only. The
   trials are the same as in m4d. Time zero of ERN, LRP and MMN is 26 ms earlier than in
   their epochs, which matters for the ERP figures and not for the comparison of the
   two arms.
2. **Resampling to 256 Hz first.** As in m4d, on the continuous data before any filter,
   so that every later step (filter, clean_rawdata, ICA, GEDAI, decoding) works at the
   rate of the paper. clean_rawdata's line-noise filter has a fixed number of taps, so
   its result depends on the rate. One rate for everything removes that question.
3. **EOG channels set aside before the common stream.** GEDAI needs scalp positions for
   its leadfield, the average reference of the instructions is a scalp reference, and
   clean_rawdata and the interpolation use every channel that has coordinates. The three
   EOG channels are saved apart and serve only the residual ocular measures and the
   control decoding. Both arms see the same 30 channels.
4. **clean_rawdata options.** Channel correlation 0.9 (the senior author, and the text of Delorme
   2023; its public script says 0.85, the current default is 0.8). Flat-line criterion 4
   s (the public script; the paper gives none; current default 5). Every other option is
   written out with the value of the script or, when the script is silent, of
   clean_rawdata 2.11. MATLAB runs with the GPU hidden, because clean_rawdata and GEDAI
   both try the card first and the last digits could then depend on it.
5. **Picard in Infomax mode means `'mode','standard'`, with `'maxiter', 500` and the
   rank passed as `'pca'`.** The public script of Delorme (2023) passes no mode, which
   at the pinned Picard is the orthogonal mode that EEGLAB itself labels "FastICA". The
   paper says Infomax and so do the instructions. EEGLAB adds neither the 500 iterations
   nor a rank reduction for Picard on the command line, so both are explicit.
6. **Components flagged with `>= 0.90`, set directly.** `pop_icflag` with [0.9 1] tests
   strictly above 0.9 and strictly below 1, so a component with probability exactly 1
   would stay in the data. The instructions say 0.90 or more. The pilot reports how many
   components the two rules treat differently.
7. **GEDAI in the controlled arm: defaults, with its 0.1 Hz high-pass switched off
   (`lowcut_frequency = 0`).** Its internal average reference stays on: it is needed for
   the leadfield, applying it to average-referenced data filters nothing twice, and both
   arms are put in one identical reference afterwards (next entry).
8. **After the branch, the same steps for both arms:** removed channels interpolated
   back from the original 30, average reference over the 30, then one path of the
   multiverse of Kessler et al.: no low-pass, no detrending, 200 ms baseline, no
   autoreject. No low-pass because neither the EEGLAB pipeline nor the instructions have
   one, and because residual muscle activity is one of the things compared. No
   autoreject and no amplitude rejection because a further cleaning step would blur the
   comparison of the two methods.
9. **ERN baseline and trials exactly as the m4d code computes them** (baseline of the
   preceding event, first epoch dropped, the 78 responses without a stimulus just before
   kept), although the paper only says "pre-stimulus". The code is what produced the
   published decoding.
10. **Decoding as in the m4d code, with three precisions.** The group test uses the
    fixed cluster-forming threshold that the paper reports, not the TFCE variant of the
    committed code. Seeds that m4d leaves open are fixed (folds, permutations), so that
    both arms share them. EEGNet runs on the CPU with one thread, as in m4d, which is
    also repeatable. The GPU is then not needed for the main analysis.
11. **At least 10 trials per class** to enter the decoding of an experiment (the
    stratified 10-fold split needs them). Kessler et al. give no number. In the raw
    events this concerns the ERN of sub-005 (2 errors) and sub-009 (9 errors).
12. **Artifact measures defined here** (residual blink, residual horizontal eye
    movement, residual power from 70 to 110 Hz, share of signal removed): the
    instructions name what to measure, not how. Each is a ratio to the common stream
    before the branch, with detection of blinks on the EOG channels, which neither arm
    touches.
13. **Statistics.** Paired t-test with Cohen's dz and a percentile bootstrap interval
    over participants (20,000 draws, the resampling scheme of Delorme 2023), Wilcoxon as
    a check, Holm over the seven experiments within each primary outcome. One primary
    outcome per family, named before the run.
14. **Leakage sensitivity on N170, with the 5 contiguous segments of the m4d leakage
    test.** For GEDAI, "sealed" means run apart on the training and on the test
    segments, since it has no fitted model to transfer.
15. **The metric code of Delorme (2023) is not public.** It was found only in the
    private repository of its author. This no longer matters since
    the metric is dropped, and nothing of that code is copied here beyond the reading
    notes.
16. **Native GEDAI pipeline.** The authors' documentation (wiki FAQ) recommends light
    preprocessing before GEDAI: channel labels, removal of non-brain channels,
    downsampling, a band-pass filter with line-noise removal "if needed", then GEDAI and
    epochs, and says bad channels need not be removed first. It gives no cutoff. The
    native GEDAI pipeline therefore uses the same 0.5 Hz high-pass as the EEGLAB
    pipeline, no low-pass and no line-noise step (the EEGLAB pipeline has neither, and
    a low-pass would hide the muscle activity that is compared), no clean_rawdata, and
    GEDAI with all its defaults. The wiki is older than the code and still names 0.5 Hz
    as the default low-cut, where the code and its README now say 0.1 Hz: the code wins.
17. **Data with a known clean signal.** One pair of files bundled with the authors'
    Python package (simulated clean EEG, and the same with recorded ocular and muscle
    noise added). It is used as a descriptive check only: one recording, and a clean
    signal simulated by the authors of one of the two methods.
18. **The GEDAI preprint was not read in full.** bioRxiv does not serve it to a script
    and the Europe PMC copy returned an error on November 26, 2026. The GEDAI arm rests
    on the code and the authors' documentation at the pinned commits. If the preprint
    says otherwise on a point that matters, it becomes a dated entry here.

## November 27, 2026: the GEDAI preprint read after the freeze, no value changed

Entry 18 above is superseded: the full text of the preprint (Ros et al., 2025, bioRxiv)
was read on November 27, 2026 through a browser. No parameter of `docs/parameters.md`
changes. Three statements were corrected or added there, marked "preprint":

- The 27 to 30 channels of this study are inside the range the authors tested (27, 32
  and 64 channels), so the montage is not near the low end as first written.
- Their full benchmark data ("BEAR") is announced for release upon publication and is
  not available yet. The one pair of files of entry 17 stays the only data with a known
  clean signal.
- For their own ERP test they filtered at 1 to 40 Hz and average-referenced before
  GEDAI, with no rejection of channels or epochs. The native pipeline of entry 16 keeps
  the 0.5 Hz high-pass of the EEGLAB pipeline and no low-pass, for the reasons given
  there. The current README recommends the 0.1 Hz internal low-cut for ERP work.

Two points of the preprint belong in the paper: its ICLabel arm was not the one used
here (extended Infomax, and only brain and other components kept for mixed noise), and
its first author declares a patent application on the algorithm.

## November 27, 2026: phase 2 (software on the compute server, issue 3)

1. **The raw files are read by a loader of the study, not by `pop_loadset`.** In the
   NEMAR copy the numbers of the `.set` header are stored as integers of several sizes
   (`srate` as uint16, `pnts` as int32, `xmin` as uint8, event codes as uint8, event
   latencies as uint16 or int32). `pop_loadset` of the pinned EEGLAB stops on them
   ("Integers can only be combined with integers of the same class", `eeg_checkset`
   line 849), and an integer latency would also round the 26 ms shift. The loader reads
   the header with `load`, casts every number to double, writes event codes as text,
   and lets `eeg_checkset` load the data file. This changes how step 1 of section 4 of
   the parameter file is done, not what it does. Found before any data was processed.
2. **Channel positions come from the `electrodes.tsv` of the dataset.** The `.set`
   files hold labels only (0 of 33 channels with coordinates). The BIDS file gives x, y,
   z in millimetres for the 30 scalp channels, in the coordinate system named "EEGLAB",
   and none for the three EOG channels. clean_rawdata, the interpolation and ICLabel
   use these positions. GEDAI matches its leadfield by label and does not use them.
3. **Decoding defaults confirmed at the exact versions** (`env/python_setup.txt`):
   momentum 0 and weight decay 0, which the sources did not give, cross-entropy loss,
   shuffled training batches with the last incomplete batch dropped. No value of the
   parameter file changes.
4. **PyTorch 2.0.0 is the standard wheel**, which carries its own CUDA 11.7 libraries.
   EEGNet still runs on the processor with one thread, as decided on November 26 (entry
   10). The card is free if the pilot shows the processor to be too slow.

## November 27, 2026: the pilot (issue 4), participant 1, P3

What the pilot found, with the numbers in `results/qc/pilot/`. No value of the parameter
file was changed. One question is with the senior author (first entry).

1. **Channels and data removed by clean_rawdata: the senior author's decision is awaited.** With
   correlation 0.9 the pilot recording loses 15 of 30 channels, and 11 recordings lose
   between 1 and 16 (median 5). With ASR rejecting at 20, between 10% and 50% of the
   data is removed (median 38%). Asked on issue 4 on November 27, 2026, with a
   recommendation for 0.85 (the value of the public script of Delorme 2023) that was
   written before any ERP or decoding number of the pilot existed. The full run waits.
2. **GEDAI's result depends on the number of computing threads.** On the pilot
   recording a run without the parallel pool on four threads differs from the default
   run (correlation 0.993, up to 23 microvolts): the automatic threshold of two slow
   bands lands elsewhere. A run without the pool on one thread equals the default run
   exactly, and repeated runs are identical. The study keeps the default (parallel
   pool, whose workers use one thread). Reported in the paper as a fragility of the
   threshold search.
3. **ICLabel runs its own MATLAB code, not the compiled network code**, which fails to
   load and to recompile under MATLAB R2025b on the compute server. Same network and weights,
   about 7 seconds per recording. The software folder stays unmodified.
4. **Class labels.** MNE numbers the m4d labels in alphabetical order, so label 0 is
   `deviants` for P3 (and `cars`, `deviants`, `correct`, `related`, `response_left`,
   `target_left` for the others, by the same rule). Balanced accuracy does not depend
   on it.
5. **Unit of the data given to EEGNet.** MNE holds the data in volts (standard
   deviation 7e-6 here), below the `eps = 1e-4` of the scaling of m4d. The scaling then
   removes the moving mean and divides by a constant, as it did for Kessler et al., who
   also worked in volts. Kept as it is, for comparability.
6. **Epochs across removed segments (rule 5 of section 7), written out.** An epoch is
   kept when all its samples lie inside one kept segment. For the ERN the span from the
   51 baseline samples before the preceding event to the end of the epoch must be
   continuous, so that the preceding event really is the one that preceded the response.
7. **Rank.** MATLAB's `rank` returns K for K channels because the data are in single
   precision, the count of covariance eigenvalues above 1e-7 returns K - 1. The smaller
   of the two is used, as EEGLAB does, and both are recorded.

## November 27, 2026: native GEDAI run and code of the outcome measures

Written before any outcome of the full run exists. The channel criterion is still with
The senior author (issue 4), so the controlled comparison has not run. No value of the parameter
file was changed. The entries below close points that sections 8 to 10 left open.

1. **Loss count on all 240 recordings.** `loss_diagnostic.m` runs the frozen common
   stream three times per recording, with channel correlation 0.9, 0.85 and 0.8, and
   keeps the channels removed, the percentage of data rejected and the events left. It
   counts only: no ICA, no GEDAI, no ERP, no decoding. Its purpose is to give the senior author the
   whole dataset for his decision, where the pilot gave 11 recordings.
2. **Native GEDAI pipeline, as run.** Steps 2 to 4 of section 4, the 0.5 Hz high-pass,
   then `GEDAI` with all defaults (0.1 Hz low-cut), then section 7. There is no DC
   removal and no reference before GEDAI, as section 10 says: the filter removes the
   mean, and GEDAI applies its own average reference. It does not depend on the channel
   criterion, so it was run on November 27, 2026 (commit `3416148`): 240 of 240
   recordings, no failure, no sample and no channel removed. No outcome was computed
   from it.
3. **Runtime.** The batches run several MATLAB processes side by side (three for the
   native run), each with 4 threads and 4 pool workers, on a machine of 32 cores shared
   with other users. The runtime of each cleaning step is measured under that load,
   which is the same for both arms. It is a descriptive number.
4. **Quality numbers of the full run** stay with the derivatives on the compute server, one file
   per recording. `code/python/qc_table.py` checks that all are there and writes one
   table per pipeline in `results/qc/`.
5. **Blink measure (section 9.3), details.** The bipolar VEOG channel is VEOG_lower
   minus FP2, in which a blink is negative (pilot recording: skewness -1.2), so the
   maxima are searched in FP2 minus VEOG_lower. Filter of the search: Butterworth of
   order 4, 1 to 10 Hz, forward and backward, inside each kept segment of 2 s or more,
   so that no filter runs across a removed segment. A blink whose window of -0.5 to
   0.5 s crosses a removed segment is left out. With fewer than 10 blinks the measure
   of the recording is not defined. The peak-to-peak amplitude is taken at FP1 and at
   FP2 and then averaged. When clean_rawdata removed FP1 or FP2, the measure is taken
   on the interpolated channel, in both arms alike.
6. **Spectra.** The 1 s windows of the Welch spectrum are taken inside the kept
   segments. Line noise, reported for every pipeline: power at 59 to 61 Hz in dB over
   the mean power of 54 to 57 Hz and 63 to 66 Hz, mean of the 30 channels.
7. **Signal removed, a second number.** The share of section 9.3 is a ratio of sums of
   squares over all channels, so one channel of very large amplitude leads it. In the
   native GEDAI run it has a median of 0.79 and exceeds 0.95 in 30 recordings, where
   no bad channel was taken out before. The median over channels of the same share,
   channel by channel, is reported next to it (secondary).
8. **ERP measure (section 9.2), details.** A participant enters with at least 10 kept
   trials in each class, the rule of the decoding, so that both outcomes rest on the
   same participants. LRP and N2pc: contralateral minus ipsilateral is (right channel
   minus left channel) for the trials on the left and (left minus right) for the trials
   on the right, averaged with equal weight for the two sides. The bootstrap draws of
   the standardized measurement error are not stored: they are drawn again from the
   seed [20261126, participant number, experiment number, 0 or 1 for the pipeline],
   which gives the same draws for every version of a recording.
9. **Decoding, three additions.** (a) The common stream before the branch is decoded
   too, with the same trials and folds, as a level of reference (secondary). (b) When
   an arm changed nothing in a recording, its removed signal is zero and its decoding
   is set to 0.5, chance, without training. (c) Native comparison: the folds are drawn
   on the complete trial list (the native GEDAI pipeline keeps every trial) and arm A
   uses its kept trials inside them, matched by their sample in the recording. A fold
   in which arm A kept no trial of one class, in its training part or in its test
   part, is left out of the mean of arm A. With fewer than half of the folds left (3
   of 5 for EEGNet, 5 of 10 for the time-resolved decoder) the participant is left out
   of the native comparison of that experiment and listed. The folds of the
   time-resolved decoder are not shuffled, so each one is a stretch of the recording,
   and the rejection of segments can empty one of them.
10. **Artifact measures are per recording.** ERN and LRP share the flankers recording,
    so the artifact outcomes have six tests, not seven, and Holm is applied over six.
11. **Sign of the ERP measure in the statistics.** Six of the seven components are
    negative differences (ERN, LRP, MMN, N170, N2pc, N400) and the P3 is positive. For
    the paired statistics the amplitude over its standardized measurement error is
    signed so that the published direction of the component is positive (the six
    negative ones are multiplied by -1). A larger value then means a larger effect in
    the expected direction in every experiment, and arm B minus arm A reads the same
    way in all seven. The tables also give the amplitudes with their own sign.

## November 27, 2026: the loss count on all 240 recordings, and two analyses declared

Written before any outcome of the controlled comparison exists. Numbers in
`results/qc/loss_summary.txt`, `loss_recordings.csv` and `loss_trials.csv`.

1. **What the count shows.** With the pipeline as written (average reference, filter,
   clean_rawdata at 0.9) the median recording loses 6 of 30 channels (range 0 to 19),
   at least one of C5, C6, F7, F8 in 205 of 240 recordings, and FP1 or FP2 in 96. The
   same pipeline without the average reference before clean_rawdata, which is the order
   of the public script of Delorme (2023), loses a median of 4 channels, a side channel
   in 73 recordings, and FP1 or FP2 in 37. A threshold of 0.85 with the reference in
   place loses a median of 3 channels, but still a side channel in 152 recordings, and
   it rejects more data. ASR at 20 with the window criterion rejects a median of 19% to
   25% of a recording in every variant (range 1% to 93%). With at least 10 trials per
   class the pipeline as written keeps 28 participants for ERN, 37 for LRP, 40 for MMN,
   35 for N170, 39 for N2pc, 30 for N400 and 32 for P3, and the other variants are
   within 3 of these numbers.
2. **The recommendation of the morning is withdrawn.** The first entry of the pilot
   recommended 0.85 from 11 recordings, six of them of one participant. On the whole
   dataset the step that costs the channels is the reference before clean_rawdata, not
   the threshold. The recommendation put to the senior author on issue 4 is now the order of his
   published script with his value of 0.9. The channel positions were checked and are
   the standard ones, so they are not the cause.
3. **Two analyses, declared in advance.** Unless the senior author says otherwise, the primary
   controlled comparison is the pipeline as he wrote it, frozen in the parameter file.
   A second, complete controlled comparison is run with one difference: no average
   reference before clean_rawdata (step 6 left out, the reference of step 9 unchanged).
   Both are reported in full whatever they show. If the senior author chooses the second as primary,
   the first becomes the sensitivity analysis, and the paper says when and why.
4. **The controlled preprocessing was started with the pipeline as written** (commit
   `e712c12`), since the written pipeline is the default and a rerun costs under two
   hours of the machine. No outcome is computed from it in this session.
5. **Native GEDAI, two descriptive facts** (`results/qc/recordings_native.csv`). It
   removes a median of 79% of the signal power (range 3% to 100%). And its automatic
   threshold ends at the same value of -1.72 for the bands of 8 to 16 Hz, 4 to 8 Hz and
   2 to 4 Hz in 232, 233 and 220 of the 240 recordings, and each time the band is left
   untouched (share removed exactly 0), after the broadband step has run. Why the
   search ends there is to be read in the code before the paper is written.

## November 27, 2026: statistics code completed, before any outcome table was read

Written while the artifact and ERP measures of the full data were being computed, and
before any of their tables was opened. The decoding had not started.

1. **Check of the controlled preprocessing, pipeline as written** (`python qc_table.py
   controlled`, `results/qc/recordings_controlled.csv`, `ic_labels.csv`): 240 of 240
   recordings with all their files, no failure, rank K minus 1 everywhere, Picard
   converged everywhere (28 to 193 iterations). The numbers of channels and data
   removed equal those of the loss count. ICLabel at 0.9 removes 216 components in all
   (185 eye, 31 muscle), a median of one per recording, and none in 77 recordings. The
   239 quality files of this batch carry no field `variant`, since it ran at commit
   `e712c12` before the switch existed. The variant is then read from the field that
   says whether the first reference was applied, which they all carry.
2. **Correlation of section 8.5, details.** Per experiment and across participants: the
   decoding difference of the two arms (GEDAI minus ICA, EEGNet accuracy and
   time-resolved accuracy after the baseline) against the difference of their residual
   blink ratio, horizontal eye movement ratio and high-frequency power in the recording
   of that experiment. Spearman correlation first, because the ratios are skewed, with
   Pearson next to it. These are 42 descriptive correlations, without correction.
3. **Waveform shape, two more comparisons.** Section 9.2 asks for the correlation and
   the root mean square difference of the grand-average difference waves of the two
   arms. The same two numbers are also given for each arm against the common stream
   before the branch, and for the native EEGLAB pipeline against the native GEDAI
   pipeline on the participants that have both. Descriptive, no test.
4. **Artifact levels in the native comparison.** The residual ratios of section 9.3
   divide by the level of each pipeline's own input, and the two native pipelines do
   not have the same input. For the native comparison the levels after cleaning are
   compared instead, each pipeline on its own kept samples: blink amplitude in
   microvolts, high-frequency power in dB, and line noise at 60 Hz (asked by section
   10). They are secondary outcomes, and the controlled comparison gets the same three
   numbers.

## November 27, 2026: the leakage test as coded, and three repairs

Written after the artifact and ERP tables of the pipeline as written were read, and
before any decoding result of the full data exists (leakage test included).

1. **Leakage test of section 11, details** (`run_leakage.m`, `run_leakage.py`). The 5
   segments are 5 equal parts of the kept samples, which are the input of the two arms.
   A trial belongs to a segment when its whole epoch lies inside it, at least 0.2 s
   after its start and 1.0 s before its end, the margins of m4d. Sealed arm A: Picard
   and the ICLabel flags are fitted on the 4 training segments, and the flagged
   components are removed from the whole recording with that model. Sealed arm B:
   GEDAI is run on the 4 training segments joined, and apart on the test segment. The
   leaky condition uses the files of the main analysis. Both conditions and both arms
   use the same trials, the same 5 folds and the same seed, set again before each
   fold. The class weights come from all labels, as in section 8.1 (the leakage script
   of m4d takes them from the training labels). A participant enters with at least 10
   trials per class after the margins and both classes in every fold. Statistics:
   two-sided paired comparisons like the rest of the study (m4d tests one side),
   leaky minus sealed in each arm, GEDAI minus ICA in each condition, and the
   difference of the two leaks. It runs on the pipeline as written.
2. **Repair: a class without any kept trial.** The ERP run stopped on 11 participant
   and experiment pairs in which clean_rawdata left no trial of one class (MNE refuses
   to cut epochs then). Trials are now counted before the epochs are cut, and these
   pairs are left out for fewer than 10 trials like the others. The numbers of all
   other pairs are unchanged (checked on the 1,345 rows of the first run), and the
   participants kept per experiment equal those of the loss count: 28, 37, 40, 35, 39,
   30 and 32.
3. **Repair: mixed model.** One of the 17 mixed models stopped before convergence with
   the default optimizers of statsmodels. A model that does not converge is now fitted
   again with the Powell optimizer. Its estimate moved from -0.173 to -0.168.
4. **First run of the statistics script** on the artifact and ERP tables: it ran, and
   two rows recomputed by hand agree (mean difference, Cohen's dz, t-test, Wilcoxon).
5. **A fact about the controlled comparison, seen in the blink counts.** clean_rawdata
   used to reject (ASR at 20) removes most blinks before the branch: the kept data
   hold a median of 5 blinks per minute, against 21 in the whole recording. In 65 of
   240 recordings fewer than 10 blinks are left and the residual blink ratio is not
   defined. This is the pipeline as specified, it is the same for both arms, and it is
   reported as such. Nothing was changed.
6. **The validation on data with a known clean signal (section 9.4) cannot be run.**
   The parameter file took the two files bundled with the authors' Python package for
   a pair, from their names, and left their size to be read in the pilot. Read now:
   `simulated_clean_EEG_2.set` has 64 channels, 256 Hz and 100 s, and the contaminated
   file has 27 channels, 200 Hz and 60 s. They share no signal: after bringing the
   clean file to the 27 channels and 200 Hz, the correlation per channel is 0.00
   (range -0.03 to 0.02), and no second of one file matches any second of the other
   (largest correlation 0.25). The history of the contaminated file names a resting
   recording of the Ehrlich dataset, so it is one of the semi-synthetic files of the
   preprint (real EEG with artifacts added), and its clean counterpart
   (`clean_EEG_dataset_2.set`) is not distributed. The benchmark of the authors (BEAR)
   was not released when this was written. The instructions ask for this validation
   only "if a suitable ground-truth or semi-synthetic dataset from the GEDAI work is
   readily available": none is, so the analysis is left out and the paper says so.
   No replacement analysis is added after the freeze. To check again before the paper
   is sent: whether BEAR has been released.
7. **Why GEDAI's thresholds repeat (-1.72 in a band, -0.22 for the broadband step).**
   Read in the code (`GEDAI.m` lines 700 to 708 and 838, `auxiliaries/GEDAI_per_band.m`
   line 177, `SENSAI_fminbnd.m`, `local_fminbnd.m`, `clean_EEG.m` lines 46 to 88). The
   threshold is found by a bounded search (golden section with parabolic steps,
   tolerance 0.01) that maximizes the SENSAI score, between -6 and 12 for a band up to
   60 Hz and between -4 and 12 for the broadband step. A lower threshold keeps more
   components. Below some threshold no component is removed and the score no longer
   changes. When removing is worse than not removing at the first trial points, the
   search stops on that flat part, always at the same place: a port of the search
   with an objective that is flat then worse ends at -1.723 for the bounds of a band
   and at -0.219 for those of the broadband step. So these two values mean that
   GEDAI's own criterion found it best to remove nothing there, and the share removed
   is then exactly 0. In the controlled run (`results/qc/recordings_controlled.csv`)
   the broadband step removes nothing in 160 of 240 recordings, the six middle bands
   are untouched in 159 to 235 of 240, and what GEDAI removes comes mostly from the
   two highest bands and from the lowest one. Nothing is changed: these are GEDAI's
   defaults, and the paper reports the fact.

## November 29, 2026: two faults found by the first complete run, and their repair

The queue of November 27 ended on November 29 at 00:15 (Pacific time). Its failure
files were read first, the two faults below were repaired, and only then were the
outcome tables of that run opened. The tables of the first run are kept in git
(commit `6be008a`) so that the change can be measured.

1. **Fault in the ERN epoch rule.** Rule 5 of section 7 says that an ERN epoch is kept
   only if all its samples and those of its baseline lie inside one kept segment. The
   code checked the span from the baseline (51 samples before the preceding event) to
   the end of the epoch. When the response came less than 0.4 s after the stimulus,
   that span starts after the start of the epoch (0.6 s before the response), and a
   removed segment could lie in the first 0.2 s of a kept epoch. This concerned 131 of
   10,540 kept ERN trials (1.2%) in 25 participants for the pipeline as written, and
   109 of 10,925 (1.0%) in 24 participants for the second variant. Both arms had the
   same trials, so the comparison was not biased, but the rule was not the frozen one.
   Repair (`study.kept_trials`, commit `bc64956`): the span now starts at the earlier
   of the epoch start and the baseline start. One ERN epoch that started before the
   first sample had stopped the second variant for one participant (7 failure files).
   The ERN results of the participants concerned were moved to
   `outcomes/decoding_before_ern_repair/` and are computed again, with the ERP table.
   No other experiment uses this rule.
2. **Fault in the match of trials between the two native pipelines.** The native
   EEGLAB decoding (`ica_native`) looks up each of its kept trials in the complete
   trial list by its sample. It stopped for every participant in ERN, LRP and MMN (212
   failure files) and worked for the four other experiments. Cause: MNE rounds an event
   time to the nearest sample in each file apart, and with numpy a time exactly halfway
   between two samples goes to the even one. Removing an odd number of samples before
   an event changes which neighbour is even. Responses and sounds are not shifted by 26
   ms, so a quarter of them fall exactly halfway after the resampling from 1024 to 256
   Hz, and about one kept trial in nine was one sample away from its place in the
   complete list. Repair: the match accepts a distance of one sample and stops beyond.
   Consequence to state in the paper: for these three experiments the same event can
   be cut one sample (3.9 ms) apart in the two native pipelines. Inside the controlled
   comparison all versions come from files with the same samples, so nothing changes
   there. The same rounding explains the 5 class counts of 560 that differed by one
   between the loss count and the Python count on November 27.
3. **The queue now shares the machine by itself** (`code/run_queue.sh`): before each
   step, and before each experiment of the decoding, it counts the threads other users
   hold, keeps 6 more free, and takes what is left, 24 at most. Another user started
   24 processes while the rerun was being launched, which this handles.

## December 2, 2026: round of criticism 1 of the paper, what is added after the review

The independent review of the paper (`paper/review_round1.md`, received December 1,
2026) is applied on this date. Everything below was decided after all outcomes were
known, so none of it is a planned analysis and the paper labels it as post hoc.

1. **Post hoc check: each cleaned version against the data before the cleaning step.**
   The paper said that data before cleaning "were decoded as well" without a test, and
   the reviewer computed plain means that suggest otherwise. Declared here before the
   test is run, with the reviewer's means already seen: paired comparisons, per
   participant, of EEGNet accuracy and of time-resolved accuracy for four contrasts.
   Controlled: `ica` minus `common` and `gedai` minus `common` (same trials and folds).
   Native: `ica_native` minus `nativeinput` and `nativegedai` minus `nativeinput`
   (`nativeinput` is the recording resampled and high-pass filtered only, with all
   trials). Same statistics as section 13 of the parameter file: bootstrap interval
   over participants (20,000 draws), Cohen's dz, paired t-test, Wilcoxon test, Holm
   over the seven experiments inside each contrast and decoder, and the mixed model
   across experiments. Code `code/python/posthoc_review.py`, tables
   `stats_posthoc_paired.csv` and `stats_posthoc_across.csv`, both variants.
2. **No equivalence margin.** No margin was set before the outcomes, and one chosen now
   would be chosen knowing the intervals. The paper therefore claims no equivalence: it
   says that no difference was detected and gives the bounds of the intervals.
3. **Numbers that were planned and computed, and were missing from the paper, are now
   reported**: the Wilcoxon tests, the test of the factor "experiment" of each mixed
   model, the cluster test on the difference of the two time courses, the artifact
   levels and the ERP amplitude of the native comparison. They are not new analyses.
   The relative loss of ERP amplitude and the counts of removed channels are
   descriptive numbers computed from the same tables.
4. **Not run.** Artifact measures restricted to channels that were not interpolated (a
   new outcome, waits for the senior author's word). Several EEGNet seeds (about 28 hours per seed
   and variant). An arm with ICA + ICLabel and no ASR rejection (a new pipeline that
   the senior author did not specify). All three are named as limitations in the paper.
5. **Stated in the paper from now on**: the repository is private, so "published" is
   replaced by "recorded in a version history", and the three things fixed after the
   freeze of November 26 (the second variant, the median over channels of the signal
   removed, the details of the leakage test) are listed with their dates.

## December 11, 2026: revision after the senior author's fourteen comments (issue 9), declared before any new computation

The senior author read the paper of December 2, 2026 (commit `a422c9c`, tag `paper-2026-12-02`) and
sent fourteen comments (`docs/instructions.md`, amendment of December 11, 2026). Every
outcome of the study is known at this date. Nothing below is a planned analysis, and
the paper says "post hoc" where it reports any of it. This entry is committed before
any of the new code runs.

1. **EEGPrep replaces MNE-Python (comment 6).** His comment is read as being about the
   Python side. The MATLAB preprocessing (EEGLAB, clean_rawdata, firfilt, ICLabel,
   Picard, GEDAI) is not changed and not run again, and he is told so in the reply.
   MNE-Python did four things: it read the cleaned files, numbered the events, cut and
   baseline-corrected the epochs, and supplied the sliding estimator and the cluster
   permutation test. From now on EEGPrep 0.5.0 (PyPI) reads the files (`pop_loadset`),
   cuts the epochs (`pop_epoch`) and removes the baseline (`pop_rmbase`). The sliding
   estimator becomes a plain loop over time points with scikit-learn, and the cluster
   test is written with NumPy and SciPy. braindecode imports MNE inside its own
   package, so MNE stays installed as its dependency. The code of the study never
   calls it and the paper does not list it.
   - **The definitions do not change.** Trials, time-locking sample (the event latency
     rounded to the nearest sample), epoch window with both ends included, baseline
     samples, class numbering, folds and seeds stay those of `docs/parameters.md`.
     `pop_epoch` leaves out the last sample of a window and time-locks on the sample
     at or before the latency, so the code passes it latencies already rounded and a
     window one sample longer.
   - **Two Python environments.** EEGPrep 0.5.0 needs Python 3.12 and NumPy 2.1 or
     later. The decoders stay in the environment of Kessler et al. (Python 3.11,
     NumPy 1.26, PyTorch 2.0.0, braindecode 0.8.1), because changing those versions
     would change the decoder. EEGPrep therefore runs in its own environment, writes
     the epochs to files, and the decoders read them.
   - **Parity, criterion fixed here.** Against the code of the tag `paper-2026-12-02`:
     the same trials in every file, epochs equal bit for bit (if they are not, the
     largest difference is reported and must stay below 1e-12 of the signal), the
     time-resolved scores and the cluster statistics equal to the printed precision.
     Then every outcome is computed again with the new code, both variants and the
     native pipelines, and the new tables are compared with those of December 2.
     EEGNet with seed 108 is expected to give the same scores. Any difference is
     reported with its cause.
   - `code/python/pilot_report.py` used MNE and both environments at once. It is
     removed. The pilot report of November 27, 2026 stays in `results/qc/pilot/`, and
     the script stays in the history of this repository.
2. **One table per experiment for the two methods (comments 4 and 13).** For the EEGNet
   balanced accuracy, in each of the seven experiments and in each variant of the
   preprocessing: the mean of each method, the mean of GEDAI minus ICA + ICLabel
   across participants, its 95% percentile bootstrap interval (20,000 draws), the
   paired t test, the Wilcoxon signed-rank test, the Holm correction over the seven
   experiments, the standardized difference (mean over standard deviation of the
   differences) and the number of participants. The same statistics for the native
   comparison and for the other outcomes are already in `stats_paired.csv`; they are
   shown in the paper, not computed twice.
3. **Five EEGNet seeds for the two arms.** The paired tests rested on one seed (108,
   the seed of Kessler et al.), which the review of December 1 named as a limitation.
   The two arms of both variants are decoded with seeds 108, 109, 110, 111 and 112.
   A seed sets the shuffling of the 5 folds and the initial weights and batch order
   of the network, as seed 108 did, and both arms share the folds of a seed. The
   score of a participant is the mean over the five seeds. Timed on the tables of
   December 2: about 195 core hours per seed for the two arms of both variants. The
   analysis frozen on November 26 (seed 108 alone) stays the planned one and is
   reported as before. The five-seed means feed the table of point 2 and a mixed
   model across experiments. The control versions and the native pipelines keep one
   seed (five would take about 1,000 more core hours).
4. **A margin for "substantially" (comment 13).** This replaces point 2 of the entry of
   December 2, 2026 ("no equivalence margin"): the senior author asks where GEDAI is substantially
   lower or higher, and that question has no answer without a margin. The margin is
   chosen here with the one-seed intervals already known, so it is not preregistered,
   but it is fixed before any five-seed score exists and it follows an outside rule.
   - **Rule.** In each experiment and variant, the margin is 10% of what the decoder
     gains over chance: 0.10 times (mean balanced accuracy over the participants and
     the two methods, minus 0.5). Balanced accuracy has a floor at 0.5, so the same
     difference weighs more in an experiment decoded at 0.57 than in one decoded at
     0.87. The logic is that of non-inferiority margins set as a share of the
     reference effect; 10% is stricter than the 50% often used there.
   - **Verdict, from the 95% bootstrap interval of the mean difference.** "Not
     substantially different" when the whole interval lies inside plus or minus the
     margin. "Substantially lower" or "substantially higher" when the whole interval
     lies beyond the margin. "Undetermined" otherwise. Reading equivalence from a 95%
     interval is stricter than the two one-sided tests at 0.05, which use the 90%
     interval. The table gives the bounds, so a reader can apply another margin.
   - The same rule is applied to the time-resolved accuracy. No margin is set for the
     other outcomes.
5. **One figure added:** GEDAI against ICA + ICLabel, one point per participant, one
   panel per experiment (five-seed means).
6. **Comment 4, how it will be answered.** "Removes less" is read on the share of the
   signal removed (both measures of the tables). "Superior" is read on the outcomes
   where the two methods differ after the Holm correction, and on the verdicts of
   point 4. The paper states what the tables support, measure by measure, and keeps
   the results that favour GEDAI.
7. **Section 2.16 "Deviations from the plan" leaves the paper (comment 9).** Its
   content stays in this file. Each analysis added after the outcomes were known
   keeps the words "post hoc" where it is reported.

## December 13, 2026: the EEGPrep code and the rerun, where they come from and what the parity check gave

Written before any number of the rerun is used in a table of this repository.

1. **Where the code and the rerun come from.** The code that the entry of December 11
   describes was written in the night of December 12, and the rerun was started the
   same night, in a folder apart from the work folder.
   - On December 13 that code was read line by line against commit `a845146`. The 20
     files of the copy that was read have the same checksums as the files that ran.
     It follows the entry of December 11 point by point, and it is adopted here.
     Changed on adoption: the dates of the entries it cites, `code/run_queue.sh`
     (its Python part is now `code/run_revision.sh`), the records of the EEGPrep
     environment in `env/`, the README, and the removal of `pilot_report.py`.
   - The rerun was left running, because starting it again would cost about 60 hours
     of a shared machine for the same numbers. It reads the cleaned recordings of
     the work folder and writes its epochs and outcome files in a folder of its own
     (`GEDAI_OUT`). Nothing in the work folder was changed by it, and the outcome
     files of December 2 are untouched. The tables of this repository are written
     by the committed code, run in the clone of the work folder, from those outcome
     files.
   - The epochs on disk were written 18 minutes before the last change of
     `study.py` in that folder. The committed code (`589c2ca`) was therefore run
     again on six participants (all experiments, both variants): 522 files and
     113,900 epochs, every file equal bit for bit to the file on disk.
2. **Parity of the epochs, against the code of the tag `paper-2026-12-02`** (criterion
   of December 11; `results/qc*/parity_eegprep_epochs.csv`, one row per file). With
   the first average reference: 2,360 files, 2,148 with epochs, 598,399 epochs.
   Without it: 1,120 files, 992 with epochs, 259,548 epochs. In every file the trial
   counts, the events, the class numbers, the time axis, the channels and the shape
   are the same. The data are equal bit for bit in 226 and 116 files. In the others
   the largest difference is 1.7e-18 V, 5.4e-14 of the standard deviation of the
   epochs, inside the criterion of 1e-12. The cause is the order of the sum in the
   baseline mean, which changes the last bit of a number.
3. **Parity of the decoding with the planned seed, against the result files of
   December 2** (the two arms, both variants). Same trials and same folds in all
   1,120 files. EEGNet: the score of every fold is identical in 978 of 978 decoded
   files. Time-resolved decoder: the time course is identical in 977 of 978 files.
   - **One file misses the criterion "equal to the printed precision".** Arm A of
     participant 25 in the N2pc experiment, with the first average reference: two
     time points of the baseline (at -0.250 s and -0.082 s) change by 0.0031 and
     0.0033, which is one test trial classified the other way in one fold. Its
     epochs differ from the earlier ones by 1.4e-20 V. The solver of the logistic
     regression stops at a tolerance of 1e-4, so a change in the last bit of the
     input can move a trial that sits on the decision boundary. The outcome of the
     study, the mean accuracy after the baseline, is the same to the last digit in
     all 978 files. This is reported as it is and nothing is done about it.
4. **Still to come, and reported when the rerun ends:** the decoding of the control
   versions, of the native pipelines and of the leakage test with the new code, and
   the comparison of every table with the tables of December 2. Until a version is
   computed again, the tables hold its result file of December 2
   (`study.result_files`), and the collect step prints how many.
5. **The cluster permutation test** written with NumPy and SciPy draws its sign flips
   as the earlier test did, so the p values must not change. This is checked on the
   tables of December 2 before the new statistics are used: the six statistics
   tables of each variant must come out the same.
6. **`docs/parameters.md` keeps its words.** It is the frozen record of November 26
   and names the functions used then. What replaced them is in the entry of
   December 11.
7. **The check of point 5 was made in the folder apart of point 1**, with the same
   file `group_stats.py` as the committed one (same checksum): on the result files of
   December 2, the six statistics tables of each analysis came out identical with the
   cluster test written with NumPy and SciPy. A repetition of this check in the clone
   of the work folder was stopped after 27 minutes on a loaded machine. Point 8
   covers the same ground with the committed code.
8. **Every table against December 2** (December 13, reports run at `f2306a9`, the
   paper numbers at `e9bec4d`, committed as `e6fad25`). The reports were run for both
   analyses on the new epochs and result files of the two arms. Git shows a change in
   three earlier tables only. `decoding_scores.csv` of each analysis: 482 and 496
   rows, in the column `seconds` (the run time) and in no other column. And
   `decoding_timecourses_N2pc.csv` with the early average reference: the one row of
   point 3. Every statistics table, the ERP tables, and the artifact and quality
   tables, which were computed again with the EEGPrep reading, are the same to the
   last printed digit. This holds for the two arms. The common stream, the EOG and
   removed-signal controls, the native pipelines and the leakage test still hold
   their result files of December 2 (2,520 of 3,080 result files in each analysis)
   until the rerun of point 4 ends.
9. **The Word copy with tracked changes** (`paper/build_docx.sh paper-2026-12-02`)
   is not made with the compare function of Microsoft Word. Both versions of the
   paper are flattened with their numbers written out (`paper/flatten_tex.py`), read
   by pandoc, and compared on pandoc's document tree (`paper/track_changes.py`:
   paragraphs are matched first, then words). Pandoc writes the result as Word
   insertions and deletions. Limits: a changed equation, figure or footnote is shown
   in its new version without a mark. A paragraph or a table rewritten for more than
   half is shown deleted whole and inserted whole. Checked: the package and the
   opening in LibreOffice, the Word schema (one message, on images declared file by
   file, which is how pandoc writes every Word file), and the rendered pages, which
   were read. Not checked: the opening in Microsoft Word itself.
10. **The public copy** (`code/export_public.sh`, repository
   `sccn/gedai_ica_erpcore`, one commit without history). It holds the code, the
   frozen parameters, this decision log, the software versions and seeds, the quality
   tables, the result tables with the values of each participant, the figures, and
   the numbers and tables that the paper reads. Left out: the specification and the
   prompt log (private messages), `material/` (papers under copyright), `temp/`, the
   progress file, the review files, the reading notes that quote a private
   repository, and the manuscript with its PDF and Word copies, because its author
   list is not decided. Names of people are replaced by their role. The copy is
   scanned for email addresses, keys, tokens, names of private repositories and
   personal paths before it is published. It has no license file until the senior
   author chooses one, and the cleaned recordings (42 GB) are not hosted: the raw
   data are public (NEMAR nm000132) and the code computes them again.
11. **The rerun of point 4 ended, and every table was compared again** (December
   16). The rerun ended on December 15 without a failure. The reports were run at
   `a54b890` for both analyses and committed as `df04dab`. The collect step reads
   3,080 result files in each analysis and 160 of the leakage test, and none of them
   is a result file of December 2 any more.
   - **What is the same as on December 2.** The trials, the folds and the decoded
     recordings of all 3,080 rows of each analysis. The EEGNet score of every
     recording in 8 of the 11 versions (the two arms, the common stream, the EOG
     control, the signal removed by ICA, the native GEDAI pipeline, its EOG control
     and arm A on its own trials). The leakage table, the ERP tables, the artifact
     tables and the quality tables, to the last printed digit.
   - **What changed.** The EEGNet score of a few recordings in three versions: the
     signal removed by GEDAI (6 of 241 recordings with the early average reference,
     9 of 248 without it, by at most 0.030), the signal removed by the native GEDAI
     pipeline (31 of 278, by at most 0.047), and the input of the native pipelines (2
     of 278, by at most 0.0125). The mean change of a version is at most 0.0002. The mean
     accuracy of the time-resolved decoder after the baseline changed in 42 rows
     with the early reference and 41 without it, by at most 0.00003.
   - **Effect on the statistics.** 95 of the 9,195 numbers of the paper changed, all
     in the third decimal or later: the control that decodes the removed signal with
     EEGNet, one p value of the same control with the time-resolved decoder, and the
     post hoc comparisons of the native pipelines. The largest change of a mean
     difference is 0.0009 (removed signal, P3, with the early reference: -0.0430
     became -0.0439). The Holm p value of that control in the ERN and the P3 went
     from 0.032 to 0.029. No p value crosses 0.05 and no count of experiments
     changes. In the manuscript two numbers of the text changed (0.023 to 0.024 and
     0.018 to 0.017) and one row in five of the supplementary tables. The PDF and
     the two Word copies were built again and checked as in point 9.
   - **Cause, checked on six recordings** (the three with the largest change in each
     removed-signal version; the epochs of December 2 were cut again with the code
     of the tag). The epochs differ from those of December 2 by at most 5e-20 V, as
     in point 2, and the removed signals by at most 8e-20 V. As 32-bit numbers after
     the standardization, which is what EEGNet receives, the removed signal differs
     in 1 to 7,416 samples in each of the six recordings (in one sample in four of
     them). The cleaned epochs of the same recordings differ in none. A removed
     signal is the difference of two recordings, so the last-bit changes of both add
     up: about 60% of its samples differ, by 1e-15 to 2e-14 of their value, against
     about 45% and 2e-16 in the cleaned epochs. One changed sample can be enough for
     the training to take another path, but it is not always: in one of the six
     recordings the common stream and the signal removed by ICA also differ in one
     sample, and their scores did not change. Not checked: the other changed
     recordings, and whether the code of today gives the scores of December 2 again
     from the epochs of December 2.

## December 17, 2026: a post hoc arm, ICA + ICLabel without rejection of data (the senior author), declared before any of its outcomes

The senior author read the paper of December 17, 2026 (commit `f88aaeb`) and wrote on the native
comparison: "Here we should also remove clean raw data from EEGLAB so it is fair for
ICA. So zero cleaning for both GEDAI and ICA." The native comparison of section 10 of
the parameter file mixes two things: the cleaning method, and the rejection of data by
clean_rawdata, which only the EEGLAB pipeline has. The entry of December 2 (point 4)
named the missing arm and left it out because it was not specified. It is now asked
for. Everything below was written before the arm was computed on any recording, and
after every other outcome of the study was known: the arm is post hoc and the paper
must say so. No existing table, figure or number is computed again or changed.

1. **Definition.** Name of the version: `nativeica`. Its input is the input of the
   native GEDAI pipeline, from the same code (`common_stream(RAW, 'native')`): the
   events with the 26 ms shift of the visual stimuli, 256 Hz, the 30 scalp channels,
   the 0.5 Hz high-pass, no DC removal, no clean_rawdata. No sample and no channel is
   removed. Then the average reference of the 30 channels (`after_branch`, which here
   only re-references because no channel is missing), which is the saved file
   `desc-nativeinput`, the filtered-only data. Each recording is checked against that
   saved file. ICA needs referenced data of known rank: arm A of the study also
   receives data in average reference (step 9 of the common stream) with the rank
   passed to Picard. Then `arm_ica.m` unchanged: Picard in Infomax mode (`'mode',
   'standard'`), at most 500 iterations, `'pca'` set to the rank, ICLabel with its
   default classifier, removal of the components with a probability of Muscle or of
   Eye of 0.90 or more, `rng(20261126, 'twister')` before Picard and again after
   ICLabel. Then `after_branch` as for every version. Four threads, as arm A.
2. **Rank.** Measured with the rule of step 10 (the smaller of the number of
   eigenvalues of the covariance above 1e-7 and of MATLAB's `rank`). The common stream
   stops when the rank is not the number of channels minus one, because clean_rawdata
   has removed the channels that could lower it. Here nothing was removed, so a
   recording with a lower rank is not a failure: ICA runs with the measured rank, and
   the rank of every recording is in the quality table. A rank above 29 stops the
   recording.
3. **Checks recorded for every recording.** The largest difference between the input
   computed now and the saved filtered-only file. The largest difference between what
   was removed and the back-projection of the flagged components, so that the output
   is known to differ from the input by these components only. Samples, channels and
   events equal to the input. Number of components, iterations and last gradient norm
   of Picard, the ICLabel probabilities, the components removed per class, the share
   of the signal removed, the time taken.
4. **Trials, folds, seeds.** All trials, as for the native GEDAI pipeline and the
   filtered-only data: the trial list of `nativeinput`, and a participant enters an
   experiment with at least 10 trials in each class. The epochs are cut with EEGPrep by
   the same code, and must hold the events of the `nativeinput` epochs on disk. The
   folds and the EEGNet seed (108, the planned one) are those of `nativeinput` and
   `nativegedai`. The bootstrap draws over trials of the ERP measurement error are
   those of the native versions (same seed), and the script checks that it finds the
   ERP and artifact rows of `nativegedai` again, to the printed digit.
5. **Outcomes.** EEGNet balanced accuracy and time-resolved accuracy after the
   baseline, the ERP effect in microvolts, its measurement error and their ratio, the
   difference waves. Artifact measures of section 9.3 against the shared input
   (residual blink ratio, horizontal eye movement ratio, power between 70 and 110 Hz
   relative to before, share of the signal removed over all channels and in the
   median channel) and the levels after cleaning (blink amplitude, power between 70
   and 110 Hz, line noise). Because the two versions now have the same input and the
   same samples, the ratio measures are defined for this comparison, which they were
   not for the native comparison of section 10. Control: decoding of the signal
   removed by ICA (`removed_nativeica`), as `removed_nativegedai`, set to 0.5 when
   nothing was removed. It is computed last.
6. **Statistics.** The same functions as the study (`group_stats.py`): mean
   difference, 95% percentile bootstrap interval over participants (20,000 draws),
   Cohen's dz, paired t-test, Wilcoxon signed-rank test, Holm over the seven
   experiments (or the six types of recording) inside each outcome and comparison for
   both tests, mixed model across experiments with the test of the factor. Direction
   as in the study: GEDAI minus ICA + ICLabel (`nativegedai` minus `nativeica`). For
   the two decoders the margin rule of December 11 (10% of the mean accuracy above
   chance, verdict read on the 95% interval) is applied with the planned seed. Each
   version is also compared with the filtered-only data (`nativeica` minus
   `nativeinput`, and `nativegedai` minus `nativeinput` computed again as a check of
   the post hoc table of December 2), for the two decoders, the ERP effect and its
   ratio to the measurement error. Time courses: T-sum of each version with the
   bootstrap interval of the difference, and the two-sided cluster test of the
   difference. All of it is secondary and post hoc. No correction across outcomes.
7. **Not done.** No added EEGNet seed for this arm (one seed, as for every version
   but the two arms). No leakage test. No second analysis: the arm has no
   clean_rawdata and no early reference, so it is the same for both analyses. The
   existing native EEGLAB pipeline (`ica_native`, with clean_rawdata) and its tables
   stay as they are.
8. **Files.** Code: `code/matlab/run_native_ica.m`, step `nativeica` of
   `run_batch.m`, group `nativeica` of `export_epochs.py`, versions `nativeica` and
   `removed_nativeica` of `run_decoding.py` (not part of its default list and left out
   of its collect step, so `decoding_scores.csv` does not change),
   `code/python/run_nativeica.py` (quality table, artifact and ERP measures, collect,
   statistics) and `code/run_nativeica.sh` (the queue on the compute server). New tables only:
   `results/qc/recordings_nativeica.csv` and `results/tables/nativeica_*.csv`.
   Recordings in `derivatives/<subject>/` as `desc-nativeica`, epochs and result files
   next to those of the rerun of December (`GEDAI_OUT`), under new names.
9. **Three details added the same day, before the arm was computed on any recording.**
   (a) When no component is flagged, the output is the input, bit for bit: the second
   average reference of `after_branch` is not applied, because on data already in
   average reference it only adds rounding noise, and the control that decodes the
   removed signal tests for an exact zero before it sets the accuracy to 0.5. Arm A of
   the controlled analysis has the same property (its input and its output pass through
   the same steps). When components are removed, `after_branch` is applied as written.
   (b) Tolerances of the two checks of point 3, as shares of the RMS of the recording:
   1e-4 for the input against the saved file (the recording stops above it), 1e-3 for
   what was removed against the back-projection of the flagged components (the pilot
   stops above it, and the value of every recording is in the quality table). Both are
   far above the rounding of single precision and far below any real difference.
   (c) The queue runs the pilot (sub-001, P3: the checks of point 3, samples, channels,
   events, and epochs equal in trials to those of `nativeinput` and `nativegedai`) and
   stops if one check fails, before the other 239 recordings are computed.
10. **The input of the ICA is the saved filtered-only file, and the tolerance of its
   check is 1% (same day, after the first batch stopped, before any outcome of the
   arm).** The senior author signed in to MATLAB on the compute server, the pilot passed, and the batch stopped
   in 114 of the 240 recordings on the check of point 9 (b): the input computed again
   differed from the saved filtered-only file by more than 1e-4 of the RMS. The
   tolerance was wrong, not the data. Over the 240 recordings the largest difference is
   about 0.001 microvolt for a signal of about 19 microvolts RMS (median 0.0013 in the
   126 that passed and 0.0014 in the 114 that stopped), so 1e-4 of the RMS sat in the
   middle of the values and split the recordings in two. The pilot recording was just
   under it (7.6e-5), which hid the problem. The size fits the rounding of single
   precision at the size of the DC offset of the BioSemi recordings (tens of
   millivolts, which the native steps do not remove before the filter). This cause is
   likely and was not verified. Two changes. (a) The check stops above 1e-2 of the RMS:
   another filter, reference or sample would differ by the size of the signal. The
   difference of every recording stays in the quality table. (b) The ICA runs on the
   data of the saved filtered-only file itself, the data the arm is compared with. What
   the arm removes is then exactly the saved file minus the output, which the control
   of the removed signal and its test for an exact zero need. The steps computed again
   stay as a check. The 126 recordings already cleaned were computed on the input
   computed again: their files are deleted and all 240 are computed with the one rule.
   Seen before this change: the quality table of those 126 recordings (330 of 3,654
   components removed, a median share of the signal removed of 0.48). No epoch, ERP
   measure, artifact measure or decoding score of the arm existed.
11. **Rank of 29 when the 30th eigenvalue is rounding (same day, after the second
   batch, before any outcome of the arm).** The second batch cleaned 232 of the 240
   recordings and stopped the other 8 on the rule of point 2 ("a rank above 29 stops
   the recording"): sub-004 N400, sub-016 N400, sub-029 N170, sub-030 N2pc, sub-030
   N400, sub-035 N170, sub-036 N2pc and sub-037 N2pc measured a rank of 30. Data in
   average reference of 30 channels have 29 dimensions at most, so 30 cannot be their
   rank. Checked on the saved filtered-only files: each of the 8 holds a channel of very
   large amplitude (largest sample 30,000 to 500,000 microvolts, which nothing removes
   in this arm), and its 30th eigenvalue is 1e-7 to 1e-5 against 2 to 19 for the 29th.
   It is the rounding of single precision of the average reference, and it passes the
   threshold of 1e-7 of step 10, which was set for data that clean_rawdata has cleaned.
   In two ordinary recordings the 30th eigenvalue is 1e-11. Change: when the measured
   rank is 30 and the 30th eigenvalue is below 1e-4 of the 29th, the rank passed to
   Picard is 29, and the quality table says so (`rank_capped`). A 30th eigenvalue that
   is not that small still stops the recording. The rule changes nothing for the 232
   recordings already cleaned (all of rank 29), which are kept. Seen before this change,
   beyond point 10: the quality table of the 232 recordings (574 of 6,728 components
   removed, none in 4 recordings, a median share of the signal removed of 0.49). No
   epoch, ERP measure, artifact measure or decoding score of the arm existed.


## December 23, 2026. Numerical check of the post hoc arm without data rejection

After the main tables were available at `3cc6fb0`, we rebuilt the paired tests
and the mixed models from the participant values. Two default fits needed the
existing Powell fallback. Both agreed with a separate calculation that maximized
the restricted likelihood over the ratio of participant variance to residual
variance. That check also found a problem in a fit that reported convergence.

For the ERP effect in microvolts, native GEDAI minus ICA without rejection,
the default fit had restricted log likelihood −387.929619 and variance ratio
0.039812. Powell and Nelder–Mead both reached −387.746882, with variance ratios
0.014214 and 0.014218. The separate calculation gave 0.014214. The mean
difference went from −0.261772 to −0.261892 microvolts and the 95% interval
from [−0.386916, −0.136627] to [−0.379168, −0.144616]. Both p values are
below 0.001. This affects the numerical fit of the same model.

For every mixed model of this post hoc arm, including its pending control, check
the default fit against Powell. Use a converged fit with finite log likelihood.
Retain the default when both converge and the improvement in restricted log
likelihood is at most 0.000001, to avoid changes from rounding. Fail if neither
fit is usable. This rule is independent of the direction, effect size and p value.
Keep the original fitting rule for all earlier analyses. No outcome, participant,
seed, margin or statistical model changes.

## December 23, 2026. Reproducing the pilot from a clean clone

The November run saved separate EEGLAB headers and data (option_savetwofiles
was 1 in env/matlab_setup.txt). With the current EEGLAB preferences the
pilot wrote five self-contained .set files. EEGPrep read them, but running
qc_table.py on this participant and task reported all five outputs missing
because it also checks the .fdt files. Specify the original two-file storage
mode at each pop_saveset call. This changes only the storage format and
does not edit anyone's EEGLAB preferences. Test against the original
sample arrays, published measurements and decoder results on sub-001 P3.
Keep the archived results in place even if a diagnostic differs.

The citation count in the Introduction was not tied to an index. On
December 23, 2026 the OpenAlex work W4414890567 for DOI
10.1101/2025.10.04.680449 had 18 citations. The list at
https://api.openalex.org/works?filter=cites:W4414890567 contained 18
distinct records. The Crossref record returned 12. These indexes differ.
Name OpenAlex and the date, use the distinct IDs in
env/gedai_citations_20261223.csv, and avoid a blanket priority claim.
This count is bibliographic information and says nothing about efficacy.

**Correction for the post hoc ICA arm.** The file check above applies to
the original arms. On December 23 the extra test of the December 17 arm
found a different format. All 240 archived nativeica outputs are single
files. The earlier EEGLAB preferences had option_single, option_savetwofiles
and option_saveasstruct all set to 0. With those settings an isolated run
reproduced the archived P3 ICA array and component probabilities exactly.
The same saved input with the current single precision settings produced a
slightly different array and took two fewer Picard iterations. Casting the
archived result to single precision did not recover that array. Reproduce
the December 17 settings for this arm only. Check the default precision of
the original pipelines too. No outcome is used to select a setting.

At a4af8e1 a temporary copy of the pinned icadefs script selected the
EEGLAB precision and save options for each analysis. Checked sub-001 P3,
sub-004 N400 (rank capped) and sub-019 MMN (nothing flagged). All three
ICA arrays, component probabilities and iteration counts matched the
December 17 files exactly. The first two had five and two flagged components.
The controlled P3 sample arrays still matched after the three ICA runs.
The settings reverted after a forced input error and after each successful
recording. The host preferences file kept the same SHA256.

The global SENSAI diagnostic did not repeat exactly. On the fixed P3 input,
four consecutive calls to arm_gedai in the same MATLAB session gave scores
of 35.994619, 36.013686, 35.995096 and 36.092995. Maximum differences in the
returned samples, scores by band and thresholds were all zero. This test
does not identify the cause. The study does not rank methods by SENSAI.

## December 23, 2026. Publication checks for the analysis without rejection

An incomplete set of decoder files could yield plausible models. In a
test copy, omitting one P3 score for the signal removed by GEDAI gave
277 observations in each control model. Both fits passed the independent
numerical check. That check measures how well the model fits the pairs
it receives. It cannot establish which pairs should have been there.

Check each score table against the individual results and the folds
reconstructed from the epoch labels. Require the set of participants
eligible on the filtered input in every experiment for each decoding
contrast. Check the model inputs for the same pairs. Publish the main
results and the results with both controls only after the corresponding
checks succeed. Keep partially decoded controls out of the first report.
A successful retry replaces the result before clearing the failure marker
for that task and seed. No eligibility rule, analysis parameter or estimate
was changed by this revision.
