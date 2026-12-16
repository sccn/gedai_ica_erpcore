# GEDAI: what was read, and where (November 26, 2026)

Read directly in the code and the authors' documentation. Nothing was run. A second,
fuller reading was started and stopped unfinished, so what is still unread is listed at
the end.

Sources: `neurotuning/GEDAI-master` at `ebe71d67347b078004903a6ccee0b8df54bb2043`
(credibility 10 for what the code does), its `README.md` and `Instructions_for_use.txt`
at the same commit and the wiki `neurotuning/GEDAI-master.wiki` at
`13118003a48a738d19d0263c317714eb55df86be` (6, authors' documentation, not peer
reviewed), `neurotuning/gedai` (Python) at `ab0e0727aa218064803ea26e0cb98b5243a6f519`
(8). The preprint (Ros et al., 2025, bioRxiv, doi 10.1101/2025.10.04.680449,
version 1, credibility 5, not peer reviewed) was read on November 27, 2026 in a browser
(bioRxiv refuses scripted downloads). The saved text is `temp/papers/` on the laptop.

| Item | Value | Where |
|---|---|---|
| Signature | `GEDAI(EEGin, artifact_threshold_type, epoch_size_in_cycles, lowcut_frequency, ref_matrix_type, parallelize, visualize_artifacts, ENOVA_threshold_per_epoch, ENOVA_threshold_per_channel, signal_type, smoothing_window_seconds, varargin)` | `GEDAI.m:118` |
| Outputs | `EEGclean, EEGartifacts, SENSAI_score, SENSAI_score_per_band, artifact_threshold_per_band, mean_ENOVA, ENOVA_per_epoch, com, ENOVA_per_band, ENOVA_per_channel` | `GEDAI.m:118` |
| `artifact_threshold_type` | `'auto'` | `GEDAI.m:121` |
| Other levels in the window | `'auto'`, `'auto+'`, `'auto-'` | `pop_GEDAI.m:102` |
| `epoch_size_in_cycles` | 12 | `GEDAI.m:131` |
| `lowcut_frequency` | 0.1 | `GEDAI.m:134` `lowcut_frequency = 0.1; %  exclude all wavelet bands below this frequency (default = 0.1 Hz)` |
| `ref_matrix_type` | `'precomputed'` | `GEDAI.m:137` |
| `parallelize` | true | `GEDAI.m:140` |
| `visualize_artifacts` | false | `GEDAI.m:143` |
| `ENOVA_threshold_per_epoch` | inf, "to disable rejection" | `GEDAI.m:146` |
| `ENOVA_threshold_per_channel` | inf | `GEDAI.m:149` |
| `signal_type` | `'eeg'`, or `'meg'` if a channel type contains "meg" | `GEDAI.m:194` to `:203` |
| `smoothing_window_seconds` | Inf, "use whole file (no sliding window)" | `GEDAI.m:207` |
| Window defaults | `'auto'`, 0.1 Hz, ENOVA fields 0.95 with both "Reject" boxes unchecked, which passes `[]` and so inf | `pop_GEDAI.m:20` to `:25`, `:84`, `:87`, `:116` to `:125` |
| Reference, default | For EEG the output reference label defaults to `'AvgRef'` | `GEDAI.m:215` to `:217` |
| Reference, modes accepted | `AvgRef`, `REST`, `TP9TP10`, `M1M2`, `A1A2`, `None` (also written `raw`) | `GEDAI.m:1423` to `:1430` |
| Reference, when applied | Once, before the leadfield covariance is built: `EEG_av = GEDAI_apply_data_reference(EEGin, reference_mode);` | `GEDAI.m:562` to `:568` |
| Reference, how | One linear operator `R` is applied to the data and to the leadfield: `EEG.data = reshape(spec.R * X, shape);` and `G_ref=spec.R*G_raw;` | `GEDAI.m:1535`, `:1554` |
| Reference, documentation | "GEDAI automatically re-references your input data to an Average Reference (using Makoto's non-rank-deficient scheme). This is required because GEDAI's precomputed leadfield matrix is average-referenced." | wiki FAQ, section 1 |
| Leadfield covariance | `[refCOV, G_full] = GEDAI_create_refCOV(ref_matrix_type, EEGin, EEG_av, signal_type, internal_reference);` | `GEDAI.m:573` |
| Label matching for `'precomputed'` | Case ignored: `[found,j]=ismember(lower(labels{i}),lower(tmpl));`. A label not found is an error: `'Electrode labels not found: %s.'` | `GEDAI.m:1608`, `:1613` |
| High-pass | Haar wavelet, only `if lowcut_frequency > 0`. Bands whose upper bound is at or below the low-cut are set to zero | `GEDAI.m:584` to `:597` |
| High-pass off | "When lowcut_frequency <= 0, disable wavelet high-pass and globally zero-center each channel": `EEGavRef.data = EEGavRef.data - mean(EEGavRef.data, 2);` | `GEDAI.m:599` to `:601` |
| Band split | `spectral_split_freq = max(0.5, lowcut_frequency);` with the comment "Use 0.5 Hz split resolution when lowcut_frequency <= 0.5 Hz so all bands are retained" | `GEDAI.m:721` to `:722` |
| Broadband pass first | `GEDAI_per_band(double(EEGavRef.data), ...)` on the broadband data before the bands | `GEDAI.m:708` |
| Epoched input | Converted to continuous, then restored | `GEDAI.m:548` to `:553` |
| Precision | Input converted to double | `GEDAI.m:557` |
| Card | Used for the wavelet high-pass only `if parallelize && exist('gpuDeviceCount', 'file') && gpuDeviceCount > 0` | `GEDAI.m:611` |
| Random numbers | One place: `stream = RandStream('twister', 'Seed', 2);` then `random_epochs = randperm(stream, number_of_epochs, max_number_of_epochs);` | `auxiliaries/SENSAI_fminbnd.m:7` to `:8` |
| Low-cut guidance | 0.1 Hz default "for general EEG and standard baseline-corrected ERP analyses". 0 Hz for pre-stimulus or anticipatory activity (readiness potential named) "or when data have already been high-passed with an external causal filter prior to GEDAI". 0.5 Hz optional for resting-state data | `README.md`, low-cut guidance. Same in `Instructions_for_use.txt`, step 2 |
| Recommended pipeline | Channel labels or locations, remove non-brain channels, downsample, band-pass filter (and line-noise removal if needed), GEDAI, epochs | wiki FAQ, section 1 |
| Bad channels | "Removing bad channels is not strictly necessary beforehand". Above 10% bad channels, the automated rejection with ENOVA 0.95 is suggested | wiki FAQ, section 1 |
| Channel count | "tested with data ranging from low channel counts (10 channels) to high-density EEG (256 channels)". "6 channels is really the minimum". Fewer channels, weaker cleaning of complex noise | wiki FAQ, section 1 |
| Sampling rate | "recommended to downsample your data to 200-250 Hz" | wiki FAQ, section 3 |
| Duration | "the EEG recording should be >30 seconds" | wiki FAQ, section 4 |
| ICA after GEDAI | "technically not required", "a valid sanity check" | wiki FAQ, section 5 |
| ENOVA, SENSAI | ENOVA: "variance of the removed noise expressed as a proportion of the original EEG data's variance". SENSAI: "goodness of fit between the denoised data and the theoretical leadfield matrix (higher is better), though this can vary between recordings and montages" | wiki FAQ, section 5 |
| Wiki older than the code | The wiki gives 0.5 Hz as the default low-cut. The code and README give 0.1 Hz | wiki `Tutorials.md` and FAQ section 3, against `GEDAI.m:134` |
| Data with a known clean signal | `simulated_clean_EEG_2.set` and `SNR=0.35481 contamination=25 clean_EEG_dataset_2.set + EOG_EMG_NOISE_dataset_1.set` | Python package, `gedai/data/__init__.py:20` to `:29` |
| Example files of the MATLAB plugin | `artifact_jumps.set`, `empirical_NOISE_EOG_EMG.set` (used by the wiki tutorial), `synthetic_bad_channels.set`. No clean counterpart | `example data/` |
| Licence | PolyForm Noncommercial 1.0.0 | `README.md`, License |

## Preprint (section headings as on the bioRxiv page)

| Item | Value | Where |
|---|---|---|
| GEDAI settings of the preprint | "GEDAI v1.0 plugin using its default settings: with denoising strength set to 'auto', an epoch size of 1.0 seconds, and a 'precomputed' BEM lead field matrix. No bad channel rejection step was applied" | Methods, "GEDAI" |
| Wavelet bands at 256 Hz | 64 to 128, 32 to 64, 16 to 32, 8 to 16, 4 to 8, 2 to 4, 1 to 2, 0.5 to 1, 0.25 to 0.5, 0.125 to 0.25 Hz, Haar wavelet, after a first pass on the broadband data | Methods, "Multiresolution GEDAI" |
| Methods compared | ASR (clean_rawdata v2.91, burst criterion 20, used to correct), ICLabel v1.6 after extended Infomax, MARA v1.2, in EEGLAB v2025.0.0 | Methods, "ASR", "IClabel", "MARA" |
| ICLabel rule in the preprint | Eye or muscle components removed when only those artifacts were present. With mixed noise, only components labelled brain or other were kept | Methods, "IClabel" |
| Rejection pipelines | Not compared: "designed to solve a different problem, where full recovery of the original EEG signal is not the objective" | Methods, before "Raw" |
| Simulated data | SEREEGA with the New York head model, 100 to 300 dipoles, 10 datasets of 100 s, 64 channels (BioSemi), 256 Hz. Ocular and muscle artifacts from EEGdenoiseNet | Methods, "Synthetic EEG simulations" |
| Semi-synthetic data | Resting EEG of 10 participants (Ehrlich dataset), cleaned by visual inspection, 60 s, 27 channels, 200 Hz, with artifacts added | Methods, "Empirical EEG simulations" |
| Contamination levels | Signal to noise ratio -9, -6, -3, 0 dB. 25, 50, 75, 100% of samples. EOG, EMG, noise or their mix | Methods, after "GEDAI" |
| ERP test of the preprint | Visual oddball, 70 participants, 32 channels, 256 Hz. "After 1-40 Hz band-pass filtering and average referencing the continuous EEG data, we ran each denoising algorithm with its default settings ... without any bad epoch rejection". No bad channel rejection for GEDAI. Linear support vector machine on ERP features, area under the curve | Methods, "Classification of visual stimuli" |
| Hardware | MATLAB 2024b, 24 cores, "with no GPU acceleration" | Methods, "Hardware and Software Platform" |
| Bad channels | "this study did not explicitly evaluate GEDAI's effectiveness in correcting them at individual-channel level" | Discussion, "Bad channels and how to deal with them" |
| Limitations named | Depends on the match between the leadfield model and the true electrode positions. Does not remove artifacts from inside the brain volume. Assumes uniform, uncorrelated sources. Number of removable components limited by the number of channels | Discussion, "Limitations" |
| Data availability | "All simulated datasets and analysis codes used in this paper will be released as a standalone resource upon publication, known as BEAR: Benchmarking EEG Artifact Removal with Synthetic and Empirical Datasets" | "Data and code availability" |
| Competing interest | The first author is an inventor on a patent application on the algorithm | "Competing Interests Statement" |

Not read: the body of `GEDAI_per_band.m`, `SENSAI.m` and `clean_EEG.m` (the
decomposition and the threshold search themselves), the exact form of the reference
operator `R`, and the Results and Supplement of the preprint beyond the parts above.
