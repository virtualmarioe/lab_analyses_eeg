# Neurodesk — reference execution environment

Neurodesk is the **reference execution environment** for this platform (PRD §3.3).
On Apple Silicon it runs as the `neurodesktop` Docker container.

> Status: Step 1B (install Neurodesk) is a prerequisite for Step 1C.3. Docker is
> installed on this machine; the `neurodesktop` image still needs to be pulled.

## Run the validation inside Neurodesk (Step 1C.3)

The idea: **mount this repository into the container** and run the *same*
`scripts/validate_environment.py`, writing to the `neurodesk` output dir. Pass the
image digest via `EEG_IMAGE_DIGEST` so it is captured in the provenance.

```bash
DIGEST=$(docker inspect --format '{{index .RepoDigests 0}}' vnmd/neurodesktop:latest)

docker run --rm -it \
    -v "$PWD":/eeg -w /eeg \
    -e EEG_IMAGE_DIGEST="$DIGEST" \
    vnmd/neurodesktop:latest \
    bash -lc '
        # Load the Neurodesk MNE module (name depends on the release):
        #   ml av mne        # list available
        #   ml mne/<version> # load it
        python scripts/validate_environment.py --label neurodesk \
            --output-dir results/environment_validation/neurodesk --real-data
    '
```

> Inside Neurodesk, MNE comes from a Neurodesk **module** (`ml mne/<version>`), not
> this repo's conda env. List with `ml av mne` once the container is running.

Interactive alternative: launch Neurodesktop (browser desktop at
`http://localhost:8888`), open a terminal, load the MNE module, and run the same
command.

## Then compare (Step 1C.4)

Back in the native conda env:

```bash
make compare
```

## Reproducibility

The image digest captured above (plus the committed `validation_report.json` and
`pip_freeze.txt`) is what makes the Neurodesk run reproducible years later
(PRD §3.1). HPC execution via Apptainer/SLURM is added in the HPC phase.
