# code/

The reusable analysis **library** — pure, importable, tested functions. Runnable
entry points live in [`../scripts/`](../scripts/) and [`../notebooks/`](../notebooks/);
they import from here.

This directory is intentionally **empty for now**. Modules are added when their
phase needs them (PRD §3 — keep the skeleton honest about what's implemented),
following the PRD §4–§16 responsibilities:

- `preprocessing/` — filtering, referencing, bad channels, interpolation, ICA
- `quality_control/` — QC metrics and automated reports
- `features/` — ERP, spectral, time-frequency feature extraction
- `statistics/` — permutation testing, cluster correction, FDR
- `visualization/` — topographies, ERPs, decoding curves, GAT matrices
- `decoding/` — MVPA, temporal decoding, GAT, cross-subject
- `deep_learning/` — EEGNet / sequence / transformer models (advanced)

> **Packaging is a Phase-2 decision.** When this becomes installable, **do not**
> expose it as a top-level package literally named `code` — that shadows Python's
> standard-library `code` module (imported by IPython/Jupyter). Map a distinct
> name (e.g. `eeglab`) to this directory, or adopt a `src/eeglab/` layout, via
> `pyproject.toml`. See [`../docs/roadmap.md`](../docs/roadmap.md).
