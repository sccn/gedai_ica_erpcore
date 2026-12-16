"""Phase 2 check of the Python environment of the decoding.

Prints the installed versions against the pinned ones, and the library defaults that
the code of Kessler et al. (m4d) relies on without setting them (docs/parameters.md,
section 8). Nothing is computed on EEG data. Run on the compute server by setup_python_env.sh.
"""

from __future__ import annotations

import inspect
import platform
import sys
from importlib import metadata
from pathlib import Path

PINNED = Path(__file__).resolve().parent.parent / "env" / "requirements_decoding.txt"


def pinned_versions() -> dict[str, str]:
    """Read name==version lines of the requirements file."""
    pins = {}
    for line in PINNED.read_text().splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, version = line.split("==")
            pins[name] = version
    return pins


def main() -> int:
    mismatches = 0
    print(f"python {platform.python_version()} (pinned 3.11.6), {platform.platform()}")
    if platform.python_version() != "3.11.6":
        mismatches += 1
    for name, pin in pinned_versions().items():
        got = metadata.version(name)
        # a local build tag such as 2.0.0+cu117 is the same release
        same = got.split("+")[0] == pin
        mismatches += not same
        print(f"{name}: {got} (pinned {pin}){'' if same else '  MISMATCH'}")

    import torch

    print(f"\ntorch.cuda.is_available: {torch.cuda.is_available()}")
    print(f"torch threads: {torch.get_num_threads()}")

    # defaults that m4d leaves to the libraries
    import skorch
    from braindecode import EEGClassifier
    from braindecode.models import EEGNetv4
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold

    print("\n== EEGNetv4 constructor defaults (braindecode)")
    for name, par in inspect.signature(EEGNetv4.__init__).parameters.items():
        if par.default is not inspect.Parameter.empty:
            print(f"  {name} = {par.default!r}")

    print("\n== EEGClassifier constructor defaults (braindecode)")
    for name, par in inspect.signature(EEGClassifier.__init__).parameters.items():
        if par.default is not inspect.Parameter.empty:
            print(f"  {name} = {par.default!r}")

    print("\n== skorch.NeuralNet constructor defaults")
    for name, par in inspect.signature(skorch.NeuralNet.__init__).parameters.items():
        if par.default is not inspect.Parameter.empty:
            print(f"  {name} = {par.default!r}")

    print("\n== the net exactly as m4d builds it (src/eegnet.py lines 117 to 125),")
    print("   with equal class weights, parameters after get_params()")
    net = EEGClassifier(
        "EEGNetv4",
        criterion__weight=torch.Tensor([1.0, 1.0]).to("cpu"),
        module__final_conv_length="auto",
        train_split=None,
        max_epochs=200,
        batch_size=16,
        module__sfreq=256,
    )
    for key, value in sorted(net.get_params().items()):
        if key.startswith("callbacks"):
            continue
        print(f"  {key} = {value!r}")

    print("\n== torch.optim.SGD defaults")
    for name, par in inspect.signature(torch.optim.SGD.__init__).parameters.items():
        if par.default is not inspect.Parameter.empty:
            print(f"  {name} = {par.default!r}")

    print("\n== LogisticRegression(solver='liblinear', class_weight='balanced')")
    clf = LogisticRegression(solver="liblinear", class_weight="balanced")
    for key, value in sorted(clf.get_params().items()):
        print(f"  {key} = {value!r}")

    print("\n== StratifiedKFold defaults")
    print(f"  {inspect.signature(StratifiedKFold.__init__)}")

    print("\n== braindecode.preprocessing.exponential_moving_standardize defaults")
    from braindecode.preprocessing import exponential_moving_standardize

    print(f"  {inspect.signature(exponential_moving_standardize)}")

    print(f"\nversion mismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
