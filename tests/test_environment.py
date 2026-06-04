"""Tests for the validation pipeline (PRD §20).

Covers, in the active environment (conda or Neurodesk):
  1. the core scientific stack imports;
  2. the synthetic probe is deterministic within one environment (same seed ->
     identical bytes) — the precondition for the cross-environment comparison;
  3. POSITIVE/NEGATIVE CONTROL: the scale-free comparison actually detects a
     real difference at realistic EEG magnitude, and accepts identical arrays.
     (This guards against the earlier bug where an absolute tolerance larger
     than the data made the comparison pass trivially.)
"""

import importlib
import sys
from pathlib import Path

import numpy as np

# Make scripts/ importable without installing a package (deferred to Step 2).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import compare_validation as cv  # noqa: E402


def test_core_stack_imports():
    for mod in ("numpy", "scipy", "sklearn", "mne"):
        assert importlib.import_module(mod) is not None


def test_synthetic_probe_is_deterministic():
    import mne
    import validate_environment as ve

    a = ve.run_synthetic_probe(mne)
    b = ve.run_synthetic_probe(mne)
    for key in a:
        assert np.array_equal(a[key], b[key])
        assert ve._sha256_array(a[key]) == ve._sha256_array(b[key])


def test_synthetic_probe_shapes():
    import mne
    import validate_environment as ve

    out = ve.run_synthetic_probe(mne)
    freqs, psds = out["syn_freqs"], out["syn_psds"]
    assert psds.shape[0] == ve.SYN_N_CHANNELS
    assert psds.shape[1] == freqs.shape[0]
    assert np.all(np.isfinite(psds)) and np.all(psds >= 0)


def test_comparison_accepts_identical():
    rng = np.random.default_rng(0)
    a = rng.standard_normal((8, 50)) * 1e-13  # realistic PSD magnitude
    res = cv.compare_arrays(a, a.copy(), rtol=1e-6)
    assert res["ok"] and res["rel_error"] == 0.0


def test_comparison_detects_small_difference_at_eeg_scale():
    """The control that the earlier atol bug would have failed."""
    rng = np.random.default_rng(0)
    a = rng.standard_normal((8, 50)) * 1e-13
    b = a.copy()
    b[0, 0] += 1e-15  # ~1% of the data scale — must be caught
    res = cv.compare_arrays(a, b, rtol=1e-6)
    assert not res["ok"], "comparison failed to detect a real difference"


def test_comparison_flags_shape_mismatch():
    res = cv.compare_arrays(np.zeros((4, 5)), np.zeros((4, 6)), rtol=1e-6)
    assert not res["ok"] and res["reason"] == "shape"
