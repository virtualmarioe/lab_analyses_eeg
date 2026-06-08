# results/baselines/

Committed **regression baselines** — small validation fingerprints from Step 1C
(environment validation). Unlike the rest of `results/` (git-ignored, ephemeral),
these are deliberately tracked so future runs can be checked against a known-good
reference (PRD §20, regression testing).

Each fingerprint = `validation_report.json` (config, versions, platform,
provenance, per-array summaries + checksums), `validation_arrays.npz` (the numeric
arrays), and `sysinfo.txt` (`mne.sys_info()`), produced by
`scripts/validate_environment.py`.

| Baseline | Environment |
|----------|-------------|
| `conda/` | Apple **arm64** (dev), Miniforge `eeg` env — MNE 1.12.1 / Python 3.11 |
| `neurodesk/` | **x86_64** Neurodesk container — MNE 1.12.1 / Python 3.13 |

**Step 1C result:** the same deterministic MNE pipeline run on both is numerically
equivalent within tolerance (scale-free relative error ≤ 6e-16). Re-check anytime:

```bash
python scripts/compare_validation.py results/baselines/conda results/baselines/neurodesk
```

As a drift check, compare a fresh `make validate` output against
`results/baselines/conda/`.
