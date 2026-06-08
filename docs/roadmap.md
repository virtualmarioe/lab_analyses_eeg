# Development roadmap

Tracks the phased build-out, mirroring the PRD's roadmap (§7) and recording the
*current* implementation status. The repository is kept **lean**: directories and
tooling are added when their phase needs them, not up front.

## Design principles (PRD §3)

1. **Reproducibility first** — equivalent outputs across OS, hardware, env, user.
2. **BIDS first** — all datasets follow BIDS.
3. **Container first** — local envs are for development; the reference execution
   environment is the Neurodesk container.
4. **Validation first** — every stage has unit + regression tests and QC output.
5. **HPC by design** — no redesign from 1 subject to 1000+.

## Phase 1 — Environment validation ✅ COMPLETE

| Step | Description | Status |
|------|-------------|--------|
| 1A | Install Miniforge on the M4 | ✅ done |
| 1B | Install Neurodesk (NeurodeskApp + Docker) | ✅ done |
| 1C.1 | Create a (lean) project skeleton | ✅ done |
| 1C.2 | Create the conda env, run validation natively | ✅ done |
| 1C.3 | Run the same validation inside Neurodesk | ✅ done |
| 1C.4 | Compare outputs (scale-free tolerance) | ✅ done |

**Result:** the same deterministic MNE 1.12.1 pipeline, run natively (Apple arm64,
Miniforge) and inside a Neurodesk container (x86_64), is **numerically equivalent
within tolerance** — scale-free relative error ≤ 6e-16. Reference fingerprints are
committed under [`../results/baselines/`](../results/baselines/).

Validation strategy: deterministic, fully-parameter-pinned scripts with a fixed
seed, plus a real-data smoke probe — see [`environment_validation.md`](environment_validation.md).

**Upstream contribution (from 1C.3):** to validate against a *current* MNE rather
than Neurodesk's stale 2022 build, we updated Neurodesk's MNE recipe 1.7.1 → 1.12.1
— `neurodesk/neurocontainers` PR #2599 (merged). A latent template bug surfaced
while pinning the Miniconda version (issue #2602, fix pending upstream); the clean
Miniconda pin is deferred to a follow-up PR once that lands.

## Open decisions to make at the right phase

- **Reference container strategy.** Step 1C proved a *self-built*, version-pinned
  x86 container reproduces native arm64 to ~1e-16. Neurodesk now ships MNE 1.12.1
  (our contribution), but the platform's reproducible pipeline may be better served
  by a self-built pinned container it controls, rather than depending on Neurodesk's
  release cadence — with Neurodesk kept as the interactive/teaching environment.
  Decide in Phase 2.
- **Exact version pinning (`conda-lock`).** `environment.yml` uses lower bounds so
  it builds today on arm64 + linux; the exact resolved versions are captured per
  run (`pip_freeze.txt`, provenance). Whether to adopt `conda-lock` for byte-exact
  cross-machine envs is a conscious Phase-2 call — it adds a tool but strengthens
  reproducibility.
- **`code/` as an installable package.** A top-level package literally named
  `code` would shadow Python's stdlib `code` module (imported by IPython/Jupyter).
  When this becomes installable, map a distinct name (e.g. `eeglab`) — or adopt a
  `src/eeglab/` layout outright — via `pyproject.toml`. Decided in Phase 2.
- **BIDS `derivatives/` placement.** Canonical BIDS nests derivatives under the
  dataset (`bids/derivatives/`); this template currently keeps `data/derivatives/`
  as a sibling per the PRD §5 layout. Revisit in Phase 2.
- **Broader probe coverage.** Phase 1 validates the numerical stack + file I/O. A
  deterministic `scikit-learn` fit (the MVPA core, where BLAS/threading
  reproducibility actually bites) is a good Phase-2/3 addition to the probe.

## Phase 2 — BIDS infrastructure (next)

Reusable EEG project templates, metadata templates, MNE-BIDS workflows — and the
durable structure decisions listed above.

## Phase 3 — EEG preprocessing

Standardized pipeline: filtering → bad-channel detection → interpolation →
artifact detection → ICA → QC → clean EEG, with QC reports and processing logs.
