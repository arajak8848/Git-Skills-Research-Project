# GitSkills Research Project — RQ1 restoration

This checkout contains the **RQ1 analysis** for the CS399 / MSR 2027 study:

**RQ1:** How prevalent are skill instructions that reference tool versions or commands documented as obsolete at the July 2026 GitSkills snapshot?

**Start here:** [RQ1/README.md](RQ1/README.md).

The analysis code, tests, dated detection rules, AI-assisted review drafts, and merge utilities are included. The GitSkills source database is downloaded on first run and is not distributed or tracked by Git. **No teammate RQ2/RQ3 code is reconstructed in this archive.**

From the repository root:

```bash
cd RQ1
python run_pipeline.py
```

The workflow regenerates original screening CSVs and merged AI-review drafts. AI review decisions are **not** human verification and should not be reported as final results.

- Source dataset: https://github.com/giuseppedestefanis/gitskills-sample
- Research repository: https://github.com/arajak8848/Git-Skills-Research-Project
- Challenge: https://2027.msrconf.org/track/msr-2027-mining-challenge
