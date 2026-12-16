# Random seeds of the study

One number, 20261126, seeds everything that no source fixes. The table lists every
place where the code of the study sets a seed (checked on December 1, 2026 with a
search of `rng(`, `RandStream`, `default_rng`, `random_state` and `seed=` in `code/`).

| Where | Seed | What it controls |
|---|---|---|
| `code/matlab/common_stream.m` line 92 | 20261126 | MATLAB's generator before clean_rawdata, once per recording |
| `code/matlab/arm_ica.m` lines 22 and 45 | 20261126 | Before Picard, and again after ICLabel, which reseeds the generator from the clock |
| `code/matlab/run_native_gedai.m` line 42 | 20261126 | Before GEDAI in the native pipeline |
| `code/matlab/run_leakage.m` lines 83 and 85 | 20261126 | Before each GEDAI run of the leakage test |
| `code/python/study.py` `SEED` | 20261126 | The Python seed used below |
| `code/python/run_erp.py` line 56, `measures.bootstrap_draws` | `[20261126, participant number, experiment index, 0 or 1]` | Bootstrap over trials for the standardized measurement error (1,000 draws). 0 is the controlled comparison, 1 the native pipelines. The same draws serve every version of a recording |
| `code/python/group_stats.py` `participant_draws` | `[20261126, number of participants, number of draws]` | Bootstrap over participants (20,000 draws, and 2,000 for the T-sum). Outcomes with the same number of participants share their draws |
| `code/python/group_stats.py` cluster tests | 20261126 | Sign flips of the cluster permutation tests (1,024 permutations) |
| `code/python/make_figures.py` `mean_interval` | `[20261126, number of participants]` | Bootstrap intervals drawn in the figures only (5,000 draws) |
| `code/python/decoding.py` `EEGNET_SEED` | 108 | The seed of Kessler et al. for EEGNet (`set_random_seeds(108, cuda=False)` before each cross-validation), and the shuffling of the stratified 5-fold split |

Seeds set inside the software of others, which the study does not change: GEDAI draws
a subset of epochs for its threshold search from its own stream with seed 2
(`auxiliaries/SENSAI_fminbnd.m`), and clean_rawdata resets the generator inside its
channel test (`clean_channels.m`). Picard starts from the identity matrix and uses no
random number. The 10-fold split of the time-resolved decoder is not shuffled.

Cross-validation folds are not stored as index files. They are computed from the
labels of the trial list with the seeds above, so they are the same at every run, and
a fingerprint of the test trials of every fold is written in each result file
(`folds_eegnet`, `folds_sliding` in `results/tables*/decoding_scores.csv`). The collect
step checks that all versions of a participant and experiment carry the same
fingerprint, and found no exception.
