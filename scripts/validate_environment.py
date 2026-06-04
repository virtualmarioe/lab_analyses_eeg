#!/usr/bin/env python
"""Deterministic environment-validation script (PRD Phase 1, Step 1C).

Produces a reproducible numeric fingerprint of MNE-Python computations so the
same script can run in two environments — the native Miniforge/conda env and the
Neurodesk container — and their outputs compared (``scripts/compare_validation.py``).

Two probes
----------
1. **Synthetic** (always, offline): fixed-seed EEG -> filter -> Welch PSD. Tests
   the numpy/scipy numerical stack with zero external dependencies.
2. **Real-data smoke** (``--real-data``): downloads one small PhysioNet *eegbci*
   EDF, reads it, sets a montage, filters, epochs on annotations, averages. This
   exercises the *file-I/O + montage + events* path, which is where environments
   actually diverge.

Every signal-processing parameter is pinned explicitly, so a difference between
environments reflects architecture/BLAS — not a changed MNE default.

Outputs (into ``--output-dir``)
-------------------------------
- ``validation_report.json`` : config, versions, platform, provenance, summaries
- ``validation_arrays.npz``  : the numeric arrays for tolerance-based comparison
- ``sysinfo.txt``            : ``mne.sys_info()`` dump
- ``pip_freeze.txt``         : exact installed packages (provenance)

Usage
-----
    python scripts/validate_environment.py --label conda \\
        --output-dir results/environment_validation/conda --real-data
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]

# --- Determinism constants (identical across environments) -------------------
SEED = 20260604

# Synthetic probe
SYN_N_CHANNELS = 8
SYN_SFREQ = 200.0
SYN_N_TIMES = 4000  # 20 s

# Pinned signal-processing parameters (shared where sensible)
L_FREQ = 1.0
H_FREQ = 40.0
L_TRANS = 1.0
H_TRANS = 5.0
# Explicit tap count -> deterministic and version-independent. Must be long
# enough for the narrowest transition band: a 1 Hz transition at 200 Hz needs
# ~661 taps (3.3 * sfreq / trans_bw), so a 1 Hz highpass inherently requires a
# long filter. 1025 is comfortably above that and below the signal length.
FILTER_LENGTH = 1025
FIR_WINDOW = "hamming"
FIR_DESIGN = "firwin"
PHASE = "zero"

# Pinned Welch PSD parameters
PSD_N_FFT = 512
PSD_N_OVERLAP = 256
PSD_N_PER_SEG = 512
PSD_WINDOW = "hann"

# Real-data probe (eegbci subject 1, run 3 = motor imagery hands)
REAL_SUBJECT = 1
REAL_RUNS = [3]
REAL_TMIN = -0.2
REAL_TMAX = 0.5


def _sha256_array(arr: np.ndarray) -> str:
    """SHA-256 of an array's raw bytes (strict, architecture-sensitive)."""
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def _filter_kwargs() -> dict:
    return dict(
        l_freq=L_FREQ,
        h_freq=H_FREQ,
        l_trans_bandwidth=L_TRANS,
        h_trans_bandwidth=H_TRANS,
        filter_length=FILTER_LENGTH,
        fir_window=FIR_WINDOW,
        fir_design=FIR_DESIGN,
        phase=PHASE,
        verbose="error",
    )


# --- Probe 1: synthetic ------------------------------------------------------
def run_synthetic_probe(mne) -> dict[str, np.ndarray]:
    """Fixed-seed synthetic EEG -> filter -> Welch PSD. Fully offline."""
    rng = np.random.default_rng(SEED)
    times = np.arange(SYN_N_TIMES) / SYN_SFREQ
    data = np.zeros((SYN_N_CHANNELS, SYN_N_TIMES), dtype=np.float64)
    for ch in range(SYN_N_CHANNELS):
        phase = rng.uniform(0, 2 * np.pi)
        alpha = 1e-6 * np.sin(2 * np.pi * 10.0 * times + phase)
        pink = np.cumsum(rng.standard_normal(SYN_N_TIMES)) * 5e-8
        white = rng.standard_normal(SYN_N_TIMES) * 1e-7
        data[ch] = alpha + pink + white

    info = mne.create_info(
        ch_names=[f"EEG{i:03d}" for i in range(1, SYN_N_CHANNELS + 1)],
        sfreq=SYN_SFREQ,
        ch_types="eeg",
    )
    raw = mne.io.RawArray(data, info, verbose="error")
    raw.filter(**_filter_kwargs())
    spectrum = raw.compute_psd(
        method="welch",
        fmin=L_FREQ,
        fmax=H_FREQ,
        n_fft=PSD_N_FFT,
        n_overlap=PSD_N_OVERLAP,
        n_per_seg=PSD_N_PER_SEG,
        window=PSD_WINDOW,
        verbose="error",
    )
    psds, freqs = spectrum.get_data(return_freqs=True)
    return {
        "syn_freqs": np.asarray(freqs, dtype=np.float64),
        "syn_psds": np.asarray(psds, dtype=np.float64),
    }


# --- Probe 2: real-data smoke ------------------------------------------------
def run_real_probe(mne) -> dict[str, np.ndarray]:
    """Download one small eegbci EDF and run read -> montage -> filter -> evoked.

    Returns {} (and logs) if the dataset cannot be fetched (e.g. offline), so the
    synthetic probe still validates the environment.
    """
    try:
        from mne.datasets import eegbci

        # update_path=True avoids an interactive prompt to register the data dir
        # (which raises in a non-interactive run).
        fnames = eegbci.load_data(
            REAL_SUBJECT, REAL_RUNS, update_path=True, verbose="error"
        )
        raw = mne.io.read_raw_edf(fnames[0], preload=True, verbose="error")
        eegbci.standardize(raw)  # canonical channel names
        raw.set_montage("standard_1005", on_missing="ignore", verbose="error")
        raw.filter(**_filter_kwargs())

        events, event_id = mne.events_from_annotations(raw, verbose="error")
        wanted = {k: v for k, v in event_id.items() if k in ("T1", "T2")}
        epochs = mne.Epochs(
            raw, events, event_id=wanted,
            tmin=REAL_TMIN, tmax=REAL_TMAX,
            baseline=(None, 0), preload=True, verbose="error",
        )
        evoked = epochs.average()
        return {"real_evoked": np.asarray(evoked.data, dtype=np.float64)}
    except Exception as exc:  # noqa: BLE001 - validation must degrade gracefully
        print(f"[validate] real-data probe skipped: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return {}


# --- Provenance --------------------------------------------------------------
def _run(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True,
                             text=True, timeout=30)
        return out.stdout.strip() if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def collect_provenance() -> dict:
    import os

    sha = _run(["git", "rev-parse", "HEAD"])
    dirty = _run(["git", "status", "--porcelain"])
    return {
        "git_commit": sha,
        "git_dirty": bool(dirty) if dirty is not None else None,
        "conda_env": os.environ.get("CONDA_DEFAULT_ENV"),
        "image_digest": os.environ.get("EEG_IMAGE_DIGEST"),  # set by run scripts
    }


def collect_versions(mne) -> dict:
    import scipy
    import sklearn

    return {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
        "mne": mne.__version__,
    }


def collect_platform() -> dict:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),       # arm64 (Mac) vs x86_64 (container)
        "processor": platform.processor() or "unknown",
        "python_implementation": platform.python_implementation(),
    }


def summarize(name: str, arr: np.ndarray) -> dict:
    return {
        "name": name,
        "shape": list(arr.shape),
        "dtype": str(arr.dtype),
        "mean": float(arr.mean()),
        "std": float(arr.std()),
        "min": float(arr.min()),
        "max": float(arr.max()),
        "peak_abs": float(np.max(np.abs(arr))),  # scale, for tolerance reading
        "sha256": _sha256_array(arr),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True,
                        help="Environment label, e.g. 'conda' or 'neurodesk'.")
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="Directory to write report/arrays/sysinfo into.")
    parser.add_argument("--real-data", action="store_true",
                        help="Also run the eegbci real-data smoke probe (downloads).")
    args = parser.parse_args()

    try:
        import mne
    except ImportError as exc:  # pragma: no cover - environment guard
        print(f"ERROR: could not import mne — is the env active? ({exc})",
              file=sys.stderr)
        return 2

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[validate] label={args.label}  mne={mne.__version__}  "
          f"real_data={args.real_data}")

    arrays: dict[str, np.ndarray] = {}
    arrays.update(run_synthetic_probe(mne))
    if args.real_data:
        arrays.update(run_real_probe(mne))

    report = {
        "label": args.label,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config": {
            "seed": SEED,
            "filter": _filter_kwargs() | {"verbose": None},
            "psd": {
                "n_fft": PSD_N_FFT, "n_overlap": PSD_N_OVERLAP,
                "n_per_seg": PSD_N_PER_SEG, "window": PSD_WINDOW,
            },
            "real_data": args.real_data,
        },
        "versions": collect_versions(mne),
        "platform": collect_platform(),
        "provenance": collect_provenance(),
        "arrays": {name: summarize(name, arr) for name, arr in arrays.items()},
    }

    np.savez(out_dir / "validation_arrays.npz", **arrays)
    (out_dir / "validation_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=str) + "\n"
    )
    with open(out_dir / "sysinfo.txt", "w") as fid:
        mne.sys_info(fid=fid)
    freeze = _run([sys.executable, "-m", "pip", "freeze"])
    if freeze:
        (out_dir / "pip_freeze.txt").write_text(freeze + "\n")

    print(f"[validate] wrote {len(arrays)} array(s) to {out_dir}/")
    for name, arr in arrays.items():
        print(f"[validate]   {name}: shape={arr.shape} peak|x|={np.max(np.abs(arr)):.3e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
