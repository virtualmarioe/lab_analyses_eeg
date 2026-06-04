# environment/reports/

Captured environment reports (`mne.sys_info()`, package version dumps). These are
machine-specific, so they are git-ignored by default. If you want to **archive** a
specific environment's report for the record (PRD Phase 1 deliverable), copy it
here and force-add it:

```bash
git add -f environment/reports/conda_sysinfo.txt
```
