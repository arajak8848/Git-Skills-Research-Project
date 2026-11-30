# RQ1 — Obsolescence indicators in AI agent skills

This directory contains a complete, reproducible **RQ1 source-code and validation workflow** for the GitSkills July 2026 sample. It is self-contained; no cleanup script is needed.

**Research question:** How prevalent are skill instructions that reference tool versions or commands documented as obsolete at the July 2026 dataset snapshot?

Lead: Raelyn Brooks · Dataset: [GitSkills sample](https://github.com/giuseppedestefanis/gitskills-sample) · [MSR 2027 challenge](https://2027.msrconf.org/track/msr-2027-mining-challenge)

## Quick start (from inside `RQ1/`)

```bash
python run_pipeline.py
```

This one command downloads/extracts the official SQLite sample if needed, runs the unit tests, scans all distinct skill texts using the **original ten detection rules**, and merges both existing AI-assisted review drafts into fresh review CSVs. It does not execute instructions found in skills or push anything to GitHub.

**Requirements:** Python 3.9+ and internet access for the first database download; Python standard library only. The source ZIP intentionally excludes the 83 MiB upstream dataset archive. On subsequent runs the existing local database is reused.

If you prefer individual commands:

```bash
python download_sample.py
python -m unittest discover -s tests -v
python -m unittest discover -s validation -p 'test_*.py' -v
python rq1.py --db data/agent_skills_sample.db --out results/rq1 --review-n 150
python validation/merge_ai_review.py --original results/rq1/review_all.csv --draft validation/ai_drafts/RQ1_ai_assisted_review.csv --out results/rq1/review_all_with_ai_draft.csv --summary results/rq1/ai_draft_summary.json
python validation/merge_negative_review.py --original results/rq1/negative_review_sample.csv --draft validation/ai_drafts/RQ1_negative_AI_assisted_review.csv --out results/rq1/negative_review_with_ai_draft.csv
```

### Key files

| File or folder | Purpose |
|---|---|
| `rq1.py` / `rules.json` | Dated, rule-based scanner and original ten rules |
| `download_sample.py` | Download and validate the upstream SQLite sample |
| `inspect_skill.py` | Display a skill's text locally by `file_sha` |
| `review.py` | Summarize reviewed positive-candidate matches |
| `run_pipeline.py` | Single-command reproducible workflow |
| `tests/` | Scanner tests using synthetic SQLite fixtures |
| `validation/` | Merge programs, negative-merge test, and explanatory README |
| `validation/ai_drafts/` | Historical AI-assisted decisions, **not human-validated results** |
| `validation/evidence/` | Local-only auxiliary screening tables (ignored by Git) |
| `docs/PAPER_INSERT_TEMPLATE.md` | Paper language draft; requires validated figures |
| `data/` | Downloaded SQLite database; ignored by Git |
| `results/rq1/` | Regenerated output CSVs and summaries; ignored by Git |

### Provenance: prior actual run

The following counts came from **the researcher's terminal output**, not an independent execution here:

| Measurement | Original run |
|---|---:|
| Distinct skill contents | 13,000 |
| Repository occurrences | 29,786 |
| Candidate distinct skill contents | 37 (0.285%) |
| Candidate occurrences | 120 (0.403%) |
| Raw rule matches | 78 |
| Provisional AI-positive match verdicts | 72 |
| AI context-only verdicts | 2 |
| AI uncertain verdicts | 4 |
| Provisionally positive distinct skills | 34 (0.262%) |
| Provisionally positive occurrences | 112 (0.376%) |

Database SHA-256 recorded in that run:
`683888c923a51952fb66f83f21351ed5bf1127ddddf380e517592ae27c367658`

The additional AI-assisted check of 100 sampled rule-nonmatching skills found 98 with no clear missed obsolete reference, 1 **possible** Redis `SETEX` missed reference (library method requires contextual verification), and 1 uncertain `Node 16+` compatibility reference. These are **draft screening judgments, not human-confirmed results**. The sample does not establish a precise global detector recall rate.

### Important methodology limits

- The unit of distinct text is `file_sha`; identical repository copies are counted separately as occurrences, not executions.
- Rule patterns cover a **small targeted set** of commands and runtime pins, not every API or tool. Do **not** interpret 0.262% as ecosystem-wide obsolescence prevalence.
- A match is only a *candidate*. Use manual context/source checks before claiming an obsolete recommendation.
- End-of-life software does not necessarily imply incompatibility, vulnerability, malicious intent, or ongoing use.
- Exact-version pins differ from minimum-version compatibility ranges; avoid conflating them.
- Repository history metadata are incomplete and not direct evidence of obsolescence.
- Preserve the old `rules.json` to reproduce the original run. `validation/ai_drafts/rules_corrected_dates.json` documents a proposed correction: the official Node 20 EOL date is **April 30, 2026**, not March 24. Apply this and any new Redis rule only after explicit review; then rerun the whole dataset.
- `run_pipeline.py` writes new generated files under `results/`; if you've made human annotations in generated CSVs, back them up first. AI merge output is a draft, not a human-verified artifact.
- Data and raw skill texts should remain local unless downstream distribution rights are confirmed. No code within skill texts is executed by the study.

### Next research step

Review and sign off the verdicts (especially uncertain cases), verify source history by the July cutoff, decide whether a Redis rule should be added, rerun if changing rules, and then compute deduplicated **human-confirmed** prevalence for the paper. See [validation/README.md](validation/README.md).
