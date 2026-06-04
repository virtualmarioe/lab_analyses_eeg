#!/usr/bin/env python
"""Compare two environment-validation reports (PRD Phase 1, Step 1C).

Loads the ``validation_arrays.npz`` + ``validation_report.json`` produced by
``scripts/validate_environment.py`` in two environments (e.g. conda vs neurodesk)
and checks they are **numerically equivalent within a scale-free tolerance**.

Scale-free comparison (why)
---------------------------
EEG PSD values can be ~1e-13 V²/Hz. A naive absolute tolerance (``atol``) of,
say, 1e-12 would be *larger than the values themselves* and pass trivially. So we
compare the **peak-normalised** difference::

    rel_error = max|a - b| / max(|a|, |b|, tiny)

and pass when ``rel_error <= rtol``. This has discriminating power regardless of
the data's absolute magnitude. (See ``test_environment.py`` for the positive
control that proves a real difference is detected.)

Version drift is reported **separately** from the numeric check: a package
version mismatch is flagged as a warning but does not by itself fail the run —
the array comparison is the pass/fail. Use ``--strict-versions`` to also fail on
drift.

Usage
-----
    python scripts/compare_validation.py DIR_A DIR_B [--rtol 1e-6] [--strict-versions]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

_TINY = 1e-300


def load(dir_path: Path):
    report_path = dir_path / "validation_report.json"
    arrays_path = dir_path / "validation_arrays.npz"
    if not report_path.exists() or not arrays_path.exists():
        raise FileNotFoundError(
            f"{dir_path} is missing validation_report.json and/or "
            f"validation_arrays.npz — run validate_environment.py first."
        )
    return json.loads(report_path.read_text()), np.load(arrays_path)


def compare_arrays(a: np.ndarray, b: np.ndarray, rtol: float) -> dict:
    """Scale-free comparison. Returns a result dict (importable/testable)."""
    if a.shape != b.shape:
        return {"ok": False, "reason": "shape", "shape_a": a.shape,
                "shape_b": b.shape}
    scale = max(float(np.max(np.abs(a))), float(np.max(np.abs(b))), _TINY)
    max_abs = float(np.max(np.abs(a - b)))
    rel = max_abs / scale
    return {"ok": rel <= rtol, "max_abs": max_abs, "rel_error": rel,
            "scale": scale}


def report_versions(report_a: dict, report_b: dict) -> bool:
    """Print version/platform table. Return True if any version drifted."""
    va, vb = report_a["versions"], report_b["versions"]
    drift = False
    print("\nPackage versions:")
    for key in sorted(set(va) | set(vb)):
        a, b = va.get(key, "—"), vb.get(key, "—")
        same = a == b
        drift = drift or not same
        print(f"  {'  ' if same else '≠ '}{key:14s} {a:>14s}  |  {b:<14s}")
    print("\nPlatform:")
    pa, pb = report_a["platform"], report_b["platform"]
    for key in ("system", "machine", "processor"):
        print(f"    {key:14s} {pa.get(key,'—'):>14s}  |  {pb.get(key,'—'):<14s}")
    return drift


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dir_a", type=Path)
    parser.add_argument("dir_b", type=Path)
    parser.add_argument("--rtol", type=float, default=1e-6,
                        help="Scale-free relative tolerance (default 1e-6).")
    parser.add_argument("--strict-versions", action="store_true",
                        help="Also fail if any package version differs.")
    args = parser.parse_args()

    try:
        report_a, arrays_a = load(args.dir_a)
        report_b, arrays_b = load(args.dir_b)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    label_a = report_a.get("label", str(args.dir_a))
    label_b = report_b.get("label", str(args.dir_b))
    print(f"Comparing '{label_a}'  vs  '{label_b}'")

    drift = report_versions(report_a, report_b)

    keys_a, keys_b = set(arrays_a.files), set(arrays_b.files)
    common = sorted(keys_a & keys_b)
    only_a, only_b = keys_a - keys_b, keys_b - keys_a
    if only_a or only_b:
        print(f"\n⚠  arrays present in only one side — A-only={sorted(only_a)} "
              f"B-only={sorted(only_b)} (compared on the intersection only)")
    if not common:
        print("\nERROR: no arrays in common to compare.", file=sys.stderr)
        return 2

    print(f"\nArray comparison (scale-free, rtol={args.rtol}):")
    numeric_ok = True
    for key in common:
        res = compare_arrays(arrays_a[key], arrays_b[key], args.rtol)
        if res.get("reason") == "shape":
            print(f"  ✗ {key}: shape mismatch {res['shape_a']} vs {res['shape_b']}")
            numeric_ok = False
            continue
        mark = "✓" if res["ok"] else "✗"
        print(f"  {mark} {key:12s} rel_error={res['rel_error']:.3e}  "
              f"max|Δ|={res['max_abs']:.3e}  (scale={res['scale']:.3e})")
        numeric_ok = numeric_ok and res["ok"]

    if drift:
        print("\n⚠  version drift detected — differences may be version, not "
              "architecture. Pin versions (conda-lock) for a clean comparison.")

    versions_ok = (not drift) or (not args.strict_versions)
    if numeric_ok and versions_ok:
        print("\nRESULT: ✅ numerically equivalent within tolerance.")
        return 0
    print("\nRESULT: ❌ "
          + ("arrays differ beyond tolerance" if not numeric_ok
             else "version drift (strict mode)") + " — investigate.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
