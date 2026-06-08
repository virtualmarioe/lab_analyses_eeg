# EEG Research Platform

A reproducible, scalable, HPC-ready EEG analysis ecosystem built on
[MNE-Python](https://mne.tools), [MNE-BIDS](https://mne.tools/mne-bids), and
[Neurodesk](https://www.neurodesk.org/).

The same analysis code is designed to run equivalently on Apple Silicon laptops
(development), Linux workstations, HPC clusters (SLURM + Apptainer), and Neurodesk
containers (the reference execution environment).

> Design principles (see [`docs/roadmap.md`](docs/roadmap.md)):
> **Reproducibility first · BIDS first · Container first · Validation first · HPC by design.**

> **Status:** Phase 1 (environment validation) **complete** — native conda (arm64)
> and Neurodesk (x86_64) produce numerically equivalent output (MNE 1.12.1, ≤ 6e-16).
> Phase 2 (BIDS project structure) is next. The repository is intentionally lean —
> directories are added as their phase needs them, not up front.

---

## Repository layout

```text
eeg-lab-template/
├── data/                 # Datasets (git-ignored contents; structure tracked)
│   ├── raw/  bids/  derivatives/  external/
├── code/                 # Reusable analysis library (modules added per phase)
├── notebooks/            # Exploratory & teaching notebooks
├── scripts/              # Runnable entry points (validation lives here)
├── containers/neurodesk/ # How to run in the reference container
├── tests/                # Unit / regression tests (pytest)
├── docs/                 # Roadmap + procedures
├── results/              # Generated outputs (git-ignored)
└── environment/          # Conda/Mamba env specs + environment reports
```

`slurm/` and `containers/apptainer/` will be added in the HPC phase; the rest of
the PRD §5 structure is created as each phase needs it.

---

## Quickstart

The [`Makefile`](Makefile) is the single source of truth for commands (`make help`).

```bash
# 1. Create the minimal validation environment
make env                  # mamba env create -f environment/environment.yml
#    (optional) add interactive/BIDS extras later:
make env-dev

# 2. Validate the environment (Step 1C) — synthetic + real-data smoke probe
make validate             # writes results/environment_validation/conda/
make test                 # determinism + comparison positive control

# 3. Run the SAME script inside Neurodesk (see containers/neurodesk/README.md),
#    then compare the two environments:
make compare
```

`make validate` writes, into the output directory: `validation_report.json`
(config, versions, platform, provenance), `validation_arrays.npz` (the numbers to
compare), `sysinfo.txt` (`mne.sys_info()`), and `pip_freeze.txt`.

### What the validation actually checks

Two probes (`scripts/validate_environment.py`):

1. **Synthetic** (always, offline): fixed-seed EEG → filter → Welch PSD. Tests the
   numerical stack with no external dependencies. *Every* filter/PSD parameter is
   pinned, so a cross-environment difference reflects architecture/BLAS — not a
   changed MNE default.
2. **Real-data smoke** (`--real-data`): downloads one small PhysioNet *eegbci* EDF
   and runs read → montage → filter → epoch → average. This exercises the
   file-I/O + montage path, where environments most often diverge.

> **"Identical" means equivalent within tolerance, not bit-identical.**
> Floating-point results differ in the last bits across CPU architectures (Apple
> `arm64` vs container `x86_64`) and BLAS builds. `compare_validation.py` uses a
> **scale-free** relative tolerance (`max|Δ| / peak`), which has discriminating
> power regardless of the data's magnitude — and a positive control in the tests
> proves it detects a real difference. See [`docs/environment_validation.md`](docs/environment_validation.md).

---

## Roadmap status

| Phase | Description | Status |
|-------|-------------|--------|
| 1A | Install Miniforge | ✅ done |
| 1B | Install Neurodesk | ✅ done |
| 1C | Validate MNE runs equivalently in conda & Neurodesk | ✅ done |
| **2** | **BIDS-compliant project structure** | ⏭️ next |

Result: equivalent within tolerance (≤ 6e-16) across Apple arm64 and x86_64;
reference fingerprints in [`results/baselines/`](results/baselines/). Full plan:
[`docs/roadmap.md`](docs/roadmap.md).
