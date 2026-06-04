# notebooks/

Exploratory and **teaching** notebooks (PRD §19, educational curriculum). Keep
heavy, reusable logic in [`../code/`](../code/) and import it here — notebooks
should read like a narrative, not a library.

Convention: prefix with a number to suggest order, e.g.
`01_eeg_data_structures.ipynb`, `02_preprocessing.ipynb`, `03_erp.ipynb` …

> Notebook *outputs* and `.ipynb_checkpoints/` are git-ignored. Commit clean
> notebooks (clear outputs, or use a tool like `nbstripout`) to keep diffs small.
