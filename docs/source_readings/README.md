# Source readings (phase 1, November 26, 2026)

The evidence behind `docs/parameters.md`. Each file lists the values read in one group
of sources, with the file, the line and a verbatim quote of the line, so that every
value can be checked with grep at the pinned commit. Each reader checked its own quotes
by script against the files. A sample of them was checked again by hand before the
parameter file was written (Picard defaults, the Picard branch of `pop_runica`,
`pop_icflag`, `eeg_rpsd`, the clean_rawdata call of the Delorme script, the GEDAI
defaults, the ERP CORE windows, `pop_resample`).

| File | Sources read |
|---|---|
| `m4d_definitions.md` | Kessler et al. (2025) and `kesslerr/m4d`: event codes, locking, monitor delay, sampling rate, epochs, baselines, trial counts, channels, the multiverse, and the points where paper and code disagree |
| `m4d_decoding.md` | Same sources: EEGNet, the time-resolved decoder, the group test and the T-sum, the mixed models, the leakage test |
| `eeglab_preproc.md` | EEGLAB, firfilt and clean_rawdata at the pinned commits: DC removal, average reference with interpolation, the 0.5 Hz filter with its arithmetic, every option and internal constant of clean_rawdata |
| `ica_iclabel.md` | Picard, `pop_runica`, ICLabel, `pop_icflag`, `pop_subcomp`, and the ICA call of the Delorme (2023) script |
| `delorme2023.md` | Delorme (2023): the EEGLAB pipeline settings, and the percentage of significant channels (dropped from the study by the senior author on November 26, 2026, kept for the record) |
| `gedai.md` | GEDAI code at the pinned commit, its README, instructions file and wiki: arguments and defaults, reference, high-pass, randomness, the recommended pipeline, the data with a known clean signal, and the Methods, limitations and data statement of the preprint |

Paths in these files are those of the reading copies on the laptop (`temp/sources/`,
not in git), which are at the same commits as `software/` on the compute server. The files were
written before the senior author's amendments of November 26, 2026, so some mention the Delorme
metric as an outcome. `docs/parameters.md` is the reference.

