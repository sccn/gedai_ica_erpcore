# GEDAI versus ICA + ICLabel on ERP CORE

If everything else in the preprocessing and analysis pipeline is held constant, does
replacing ICA + ICLabel with GEDAI improve EEG data quality, the detection of neural
signals and downstream decoding?

This repository holds the code, the frozen parameters, the quality checks, the results
and the paper of that comparison, on the ERP CORE dataset (40 participants, seven ERP
experiments).

## What is where

| Folder | Content |
|---|---|
| `docs/parameters.md` | Every parameter with its value and its source, frozen before the full analysis (commit `fc383cf`) |
| `docs/decisions.md` | Every choice and every repair made after the freeze, dated, with its reason |
| `docs/source_readings/` | What was read in the papers and in the code of the methods, line by line |
| `code/matlab/` | Preprocessing, ICA + ICLabel, GEDAI, the leakage test (EEGLAB) |
| `code/python/` | Epochs, decoding, ERP and artifact measures, statistics, tables, figures |
| `code/*.sh` | The commands that run each step on the compute server |
| `env/` | Software versions and commits, Python environment, data provenance and checks |
| `results/qc/`, `results/qc_noreference/` | Quality numbers of every recording, for the two variants of the preprocessing |
| `results/tables/`, `results/tables_noreference/` | Outcome tables and statistics behind every number of the paper |
| `results/figures/` | The figures, as PDF and PNG |
| `paper/` | The manuscript (not in this public copy yet). `numbers.tex` and `tables/` are written by a script from the result tables |

Raw data and derivatives are not in git. They live on the compute server under the
folder named by the environment variable `GEDAI_ROOT` (default
`/mnt/v1/arno/project_gedai`): `data/`, `derivatives/`, `derivatives_noreference/`,
`software/`, `logs/`.

## Requirements

A Linux machine with MATLAB R2025b, conda, git and git-annex. The MATLAB toolboxes
present during the study are listed in `env/matlab_setup.txt` (the Signal Processing,
Statistics and Machine Learning, and Parallel Computing toolboxes among them). The
study ran on 32 threads and 125 GB of memory. No graphics card is used: MATLAB is started with the card hidden and the
decoders run on one processor thread each, as in Kessler et al. (2025). The whole
study takes about two days on that machine, most of it for the decoding.

## Reproduce the study

All commands are run from the clone of this repository on the compute server. Long
ones are meant for a `tmux` session. Each step skips what is already done, so a step
that was interrupted is simply started again.

1. **Data.** `bash code/download_data.sh` fetches ERP CORE in BIDS from NEMAR
   (dataset nm000132, version 1.1.1) and checks the SHA256 of every file.
   `bash code/check_data.sh` checks that the 240 recordings are complete and writes
   `env/data_check.txt`.
2. **Software.** `bash code/setup_software.sh` installs EEGLAB with its plugins,
   Picard, GEDAI and the decoding code of Kessler et al. at the pinned commits and
   writes `env/software_versions.txt`. `bash code/setup_python_env.sh` builds the two
   Python environments: the one of the decoding (the library versions of Kessler et
   al., Python 3.11) and the one of EEGPrep, which reads the cleaned recordings and
   cuts the epochs (Python 3.12). `bash code/run_matlab.sh check_setup` writes the
   MATLAB settings in use to `env/matlab_setup.txt`.
3. **Pilot** (one participant, one experiment, with the checks of section 14 of the
   parameter file). `bash code/run_matlab.sh "run_recording('sub-001','P3','pilot')"`.
   Its report of November 27, 2026 is in `results/qc/pilot/`. The script that wrote it
   left the repository on December 13, 2026 (`docs/decisions.md`, December 11, 2026).
   It is in the history, at the tag `paper-2026-12-02`.
4. **Preprocessing of the 240 recordings.**
   - Native GEDAI pipeline: `bash code/run_batch.sh native 3`
   - Controlled comparison, pipeline as written: `bash code/run_batch.sh controlled 4`
   - Controlled comparison, second variant (no average reference before
     clean_rawdata): `GEDAI_VARIANT=noreference bash code/run_batch.sh controlled 4`
   - Count of channels, data and trials removed for several settings (no outcome):
     `bash code/run_batch.sh loss 4`, `bash code/run_batch.sh lossnoref 4`, then
     `python loss_table.py` in `code/python`
   - Check of each batch: `python qc_table.py native` and `python qc_table.py
     controlled` in `code/python` (the second also with `GEDAI_VARIANT=noreference`).
     A recording that failed has a file in `logs/failed/`.
5. **Outcomes.** `bash code/run_queue.sh 24` runs the sealed cleaning of the leakage
   test and then `code/run_revision.sh`, in this order: for each variant the epochs
   cut with EEGPrep (`export_epochs.py`, one file per participant, experiment and
   version) and the artifact and ERP measures, then the decoding of the two arms with
   the planned EEGNet seed, then with four more seeds (post hoc), then the decoding of
   the leakage test, the controls and the native pipelines. The number is the largest
   count of tasks run side by side. The queue leaves room for other users of the
   machine. `GEDAI_OUT` names the folder that receives the epochs and the outcome
   files (default: `GEDAI_ROOT`).
6. **Tables, statistics, figures and the numbers of the paper.**
   `bash code/run_reports.sh 24` (about 25 minutes). It includes the post hoc
   comparisons added after the review of the paper (`code/python/posthoc_review.py`,
   declared in `docs/decisions.md` on December 2, 2026) and the paired tables per
   experiment with their margin and the five EEGNet seeds
   (`code/python/paired_revision.py`, declared on December 11, 2026).
7. **Paper.** On any machine with tectonic: `bash paper/build.sh` writes
   `paper/main.pdf`. Every number of the text is read from `paper/numbers.tex`.

Python scripts are run from `code/python` with the interpreter of
`$GEDAI_ROOT/software/envs/m4d`, except `export_epochs.py` and `run_artifacts.py`,
which read the recordings with EEGPrep and use `$GEDAI_ROOT/software/envs/eegprep`.
Each script says in its first lines what it reads and writes, and with which
interpreter.

## Seeds and repeatability

One number, 20261126, seeds everything that no source fixes: the bootstrap over
participants and over trials, the cluster permutation tests, and MATLAB's generator at
the start of each recording. The EEGNet seed (108) and its settings are those of
Kessler et al. Cross-validation folds are computed from the trial list with fixed
seeds, so both cleaning methods use the same folds. Picard starts from the identity
and uses no random number. Running the preprocessing of a recording twice gives the
same files, and the decoding of the pilot recording was reproduced to the last digit.
One thing depends on the machine: GEDAI's result changes slightly with the number of
computing threads, so the study fixes 4 threads and a pool of 4 workers
(`docs/decisions.md`, pilot, entry 2).

## Two things to know before reuse

- The frozen parameter file was never changed for a result. What changed after the
  freeze is in `docs/decisions.md`, including three faults of our own code that a
  first complete run revealed and that were repaired before any conclusion was
  written (November 29, 2026).

## License

The code and the result tables of this repository are under the BSD 2-Clause License
(`LICENSE`), as EEGPrep is. It does not cover the software that `code/setup_software.sh`
installs, which keeps its own licenses. GEDAI is under the PolyForm Noncommercial
License 1.0.0.

## About this public copy

This is a copy of the working repository of the study, made by `code/export_public.sh`
(kept in the working repository). It leaves out the working notes, the emails that
specify the study (`docs/instructions.md`), the state file (`docs/progress.md`), one
reading note that quotes a private repository (`docs/source_readings/delorme2023.md`),
the PDF of a published paper, and the manuscript itself (`paper/main.tex` and its PDF),
which will be added when it is released. The other documents still name these files.
Names of people are replaced by their role, and the compute server is not named. Raw
data and derivatives are not here: the raw data are public (NEMAR, dataset nm000132,
https://doi.org/10.82901/nemar.nm000132, https://github.com/nemarDatasets/nm000132).
