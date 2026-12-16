"""The two decoders of Kessler et al., ported from m4d (commit c1afce4).

EEGNet: m4d/src/eegnet.py lines 96 to 139. Time-resolved logistic regression:
m4d/src/sliding.py lines 80 to 87. The settings are those of m4d. The two differences
are written in docs/parameters.md section 8: the folds are computed once from the
labels with fixed seeds and passed in, so that both arms use the same folds, and the
score of every fold is returned.

The time-resolved decoder is a plain loop over folds and time points with
scikit-learn (docs/decisions.md, December 11, 2026). It fits and scores what the
sliding estimator of m4d fitted and scored: one copy of the classifier per time point,
on the training trials of the fold, scored on its test trials.
"""

from __future__ import annotations

import numpy as np
import torch
from braindecode import EEGClassifier
from braindecode.preprocessing import exponential_moving_standardize
from braindecode.util import set_random_seeds
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils import compute_class_weight

torch.set_num_threads(1)  # m4d/src/eegnet.py line 23
EEGNET_SEED = 108  # m4d/src/eegnet.py line 105
# post hoc, docs/decisions.md, December 11, 2026, point 3: the two arms are decoded with
# five seeds, the planned one first
EEGNET_SEEDS = [108, 109, 110, 111, 112]
MIN_TRIALS_PER_CLASS = 10  # docs/parameters.md section 8.4


def folds_eegnet(y: np.ndarray, seed: int = EEGNET_SEED) -> list[tuple[np.ndarray, np.ndarray]]:
    """Stratified 5-fold split, shuffled, seed 108 (m4d leaves the seed open)."""
    splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    return list(splitter.split(np.zeros(len(y)), y))


def folds_sliding(y: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """Stratified 10-fold split without shuffling: what cv=10 means in m4d."""
    splitter = StratifiedKFold(n_splits=10)
    return list(splitter.split(np.zeros(len(y)), y))


def enough_trials(y: np.ndarray) -> bool:
    """At least 10 trials in each of the two classes."""
    counts = np.bincount(y, minlength=2)
    return len(counts) == 2 and counts.min() >= MIN_TRIALS_PER_CLASS


def decode_eegnet(x: np.ndarray, y: np.ndarray, folds: list[tuple[np.ndarray, np.ndarray]], seed: int = EEGNET_SEED) -> np.ndarray:
    """Balanced test accuracy of EEGNet in each fold.

    x: trials by channels by samples, in volts, as epochs.get_data() returns it.
    seed: initial weights and batch order of the network (108 in m4d).
    """
    x = x.copy()
    for trial in range(x.shape[0]):
        x[trial] = exponential_moving_standardize(x[trial], factor_new=0.001, init_block_size=None, eps=1e-4)
    set_random_seeds(seed, cuda=False)
    class_weights = compute_class_weight("balanced", classes=np.unique(y), y=y)
    net = EEGClassifier(
        "EEGNetv4",
        criterion__weight=torch.Tensor(class_weights).to("cpu"),
        module__final_conv_length="auto",
        train_split=None,
        max_epochs=200,
        batch_size=16,
        module__sfreq=256,
        verbose=0,
    )
    scores = cross_validate(net, x, y, scoring="balanced_accuracy", cv=folds, n_jobs=1, return_estimator=False, return_train_score=False)
    return scores["test_score"]


def decode_sliding(x: np.ndarray, y: np.ndarray, folds: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    """Balanced test accuracy of the logistic regression, folds by time points."""
    classifier = make_pipeline(StandardScaler(), LogisticRegression(solver="liblinear", class_weight="balanced"))
    scores = np.empty((len(folds), x.shape[-1]))
    for fold, (train, test) in enumerate(folds):
        x_train, x_test = x[train], x[test]
        for point in range(x.shape[-1]):
            fitted = clone(classifier).fit(x_train[..., point], y[train])
            scores[fold, point] = balanced_accuracy_score(y[test], fitted.predict(x_test[..., point]))
    return scores
