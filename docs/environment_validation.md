# Step 1C — Environment validation procedure

**Goal:** prove that the same deterministic MNE-Python computation produces
numerically equivalent output in the native Miniforge/conda environment and
inside the Neurodesk container.

## What "equivalent" means here

Bit-for-bit identical floating-point output is **not** guaranteed across CPU
architectures (Apple `arm64` vs a typically `x86_64` container) or across BLAS
builds — that is IEEE-754 reality, not a bug. Success is therefore **numerical
equivalence within a scale-free tolerance**:

```
rel_error = max|a - b| / max(|a|, |b|, tiny)      pass if rel_error <= rtol
```

This is peak-normalised, so it has discriminating power whether the values are
~1 or ~1e-13 (EEG PSDs are tiny). A naive absolute tolerance would be larger than
the data and pass trivially — `tests/test_environment.py` includes a **positive
control** proving a real difference is detected.

We also distinguish **scientific** reproducibility (stable conclusions — ERP
peaks, decoding accuracy within CI) from **numerical** reproducibility (floats
within `rtol`). Phase 1 establishes the latter as a foundation for the former.

## Procedure

All commands are `make` targets (see the [`Makefile`](../Makefile)).

### 1C.2 — Native (conda)

```bash
make env           # mamba env create -f environment/environment.yml
make validate      # synthetic + real-data smoke -> results/environment_validation/conda/
make test          # determinism + comparison positive control
```

### 1C.3 — Neurodesk (reference container)

Run the *same* script inside Neurodesk — see
[`../containers/neurodesk/README.md`](../containers/neurodesk/README.md) — writing
to `results/environment_validation/neurodesk/`.

### 1C.4 — Compare

```bash
make compare       # scripts/compare_validation.py conda neurodesk
```

Exit `0` = equivalent within tolerance. The output prints a version/platform
table, flags **version drift separately** (a package mismatch is a warning, not a
failure, unless `--strict-versions`), and reports the scale-free `rel_error` per
array.

## Outputs (per environment)

| File | Purpose |
|------|---------|
| `validation_report.json` | config, versions, platform, **provenance**, summaries |
| `validation_arrays.npz`  | numeric arrays (`syn_*`, `real_*`) to compare |
| `sysinfo.txt`            | `mne.sys_info()` dump (the PRD's `*_sysinfo.txt`) |
| `pip_freeze.txt`         | exact installed packages (provenance) |

Provenance also records the **git commit**, whether the tree was dirty, the conda
env name, and (if `EEG_IMAGE_DIGEST` is set) the container image digest — so a
run can be reconstructed years later.

## Determinism contract

The fingerprint is reproducible because the script seeds
`numpy.random.default_rng(SEED)`, **pins every** filter and PSD parameter
(`filter_length`, transition bands, window, `n_fft`/`n_overlap`/`n_per_seg`), and
avoids networked state for the synthetic probe. Changing any constant in
`scripts/validate_environment.py` changes the fingerprint — keep them identical
across environments.
