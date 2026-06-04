# data/

Datasets live here. **Contents are git-ignored** — only the directory structure
(and small BIDS metadata templates) are tracked. Large recordings must never be
committed; use DataLad / project storage instead (PRD §4, future support).

| Subdir | Purpose |
|--------|---------|
| `raw/` | Original, **read-only** source recordings as received. |
| `bids/` | BIDS-organized datasets, produced via MNE-BIDS (Phase 2). |
| `derivatives/` | Processed / cleaned outputs (filtered, ICA-cleaned, epochs…). |
| `external/` | Third-party or downloaded datasets. |

> **BIDS note (revisit in Step 2):** the canonical BIDS convention nests
> derivatives *inside* the dataset at `bids/derivatives/`. This template keeps
> `data/derivatives/` as a sibling to match the PRD §5 layout; the final
> placement is one of the durable structure decisions for Phase 2.
