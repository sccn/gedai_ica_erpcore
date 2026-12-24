"""Read-only audit of the post hoc mixed models from the published participant pairs.

Run in the m4d environment. No EEG files, original model code or optimizer needed.
Use --stage main before the removed signal controls are available. The default
requires them. See the numerical check of December 23 in docs/decisions.md.
"""

import argparse
from math import log, sqrt

import numpy as np
import pandas as pd

import study


def profile_fit(block):
    """Independently fit the random intercept model by profiling the variance ratio."""
    y = (block.value_b - block.value_a).to_numpy()
    # One mean per experiment (or recording type), one intercept per person.
    x = np.column_stack([(block.group == g).to_numpy(float) for g in sorted(set(block.group))])
    z = np.column_stack([(block.subject == s).to_numpy(float) for s in sorted(set(block.subject))])
    counts = z.sum(axis=0)
    zx, zy = z.T @ x, z.T @ y
    xx, xy, yy = x.T @ x, x.T @ y, y @ y
    df = len(y) - x.shape[1]
    contrast = np.ones(x.shape[1]) / x.shape[1]

    def profile(ratio):
        # Up to residual variance, a person's covariance is I + ratio * 11'.
        # Its determinant is 1 + n * ratio. Apply its inverse using person sums.
        weights = ratio / (1 + counts * ratio)
        info = xx - zx.T @ (weights[:, None] * zx)
        rhs = xy - zx.T @ (weights * zy)
        beta = np.linalg.solve(info, rhs)
        variance = (yy - zy @ (weights * zy) - beta @ rhs) / df
        # Minus twice the restricted log likelihood, up to an additive constant.
        objective = df * log(variance) + np.log1p(counts * ratio).sum() + np.linalg.slogdet(info)[1]
        se = sqrt(variance * (contrast @ np.linalg.solve(info, contrast)))
        return objective, contrast @ beta, se

    # Bracket the minimum on a log grid. Check the zero variance boundary too.
    grid = [0.0] + [2.0**k for k in range(-30, 31)]
    k = min(range(len(grid)), key=lambda j: profile(grid[j])[0])
    if k == len(grid) - 1:
        raise ValueError("Variance ratio not bracketed")
    lo, hi = grid[max(0, k - 1)], grid[k + 1]
    for _ in range(65):
        left, right = (2 * lo + hi) / 3, (lo + 2 * hi) / 3
        if profile(left)[0] < profile(right)[0]:
            hi = right
        else:
            lo = left
    _, mean, se = min(profile(0.0), profile((lo + hi) / 2))
    return mean, se


def check_models(folder, stage):
    pairs = pd.read_csv(folder / "nativeica_participants.csv")
    models = pd.read_csv(folder / "nativeica_stats_across.csv")
    keys = ["comparison", "outcome"]
    if pairs.duplicated(keys + ["subject", "group"]).any() or models.duplicated(keys).any():
        raise ValueError("Duplicate participant pair or mixed model")
    blocks = pairs.groupby(keys)
    if set(blocks.groups) != set(zip(models.comparison, models.outcome)):
        raise ValueError("Participant and model tables cover different outcomes")
    controls = models[models.family == "control"]
    main = models[models.family != "control"]
    expected = {"norejection": 13, "icanorejection_filtered": 4, "gedainative_filtered": 4}
    if main.groupby("comparison").size().to_dict() != expected:
        raise ValueError("Incomplete main model table")
    if stage == "control" and set(controls.outcome) != {
        "EEGNet accuracy from the removed signal", "time-resolved accuracy from the removed signal"
    }:
        raise ValueError("Missing removed signal model")
    checked = models if stage == "control" else main
    # A model can fit perfectly well after losing a participant in one task.
    # Both decoders and both controls must use the same pairs as the main arm.
    reference = blocks.get_group(("norejection", "EEGNet balanced accuracy"))
    eligible = set(zip(reference.subject, reference.group))
    for row in checked.itertuples():
        key = (row.comparison, row.outcome)
        block = blocks.get_group(key)
        if row.family in ("decoding", "control") and set(zip(block.subject, block.group)) != eligible:
            raise ValueError(f"Different participant and experiment pairs for {key}")
        counts = len(block), block.subject.nunique(), block.group.nunique()
        if not row.converged or counts != (row.n_values, row.n_participants, row.n_groups):
            raise ValueError(f"Check convergence and sample counts for {key}")
        mean, se = profile_fit(block)
        # Six significant digits in the CSV. The plug-in SE need not exactly
        # match the Hessian SE when participants have missing experiments.
        reported_se = (row.ci_high - row.ci_low) / (2 * 1.959963984540054)
        if not np.isclose(mean, row.mean_difference, rtol=1e-5, atol=1e-5) or not np.isclose(
            reported_se, se, rtol=0.005, atol=0.0
        ):
            raise ValueError(f"Check fit for {key}: profiled and reported means {mean}, "
                             f"{row.mean_difference}, standard errors {se}, {reported_se}")
    print(f"Independent check passed for {len(checked)} mixed models ({stage})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("main", "control"), default="control")
    check_models(study.TABLES, parser.parse_args().stage)
