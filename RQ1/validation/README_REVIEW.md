# RQ1: AI-assisted first-pass review of the GitSkills candidates

## Scope and status

Reviewed all **37** distinct candidate skill files and their **78** rule matches from `extract_candidates.zip`, with surrounding and full skill context available in the uploaded files. These are **provisional AI-assisted decisions**, not completed human validation. Do not claim measured false-positive rates or publish the confirmed-prevalence figure until Raelyn checks the verdicts and source evidence.

| First-pass classification | Match rows | Distinct skills with at least one match of that type |
|---|---:|---:|
| `confirmed_recommended` | 72 | 34 |
| `context_only` | 2 | 2 (both also have other confirmed matches) |
| `uncertain` | 4 | 3 |
| **Total** | **78** | **37** |

- Candidate-positive skill texts: **37 / 13,000 = 0.285%** (the user's unvalidated pipeline output).
- First-pass confirmed skill texts: **34 / 13,000 = 0.262%** (AI-assisted provisional estimate, **not** final validated prevalence).
- The weighted prevalence cannot be calculated from the uploaded ZIP alone: the ZIP lacks occurrence counts per skill. `merge_ai_review.py` computes weighted estimates once the classification is merged with the original `review_all.csv` containing `occurrences`.
- All rates are **rule-limited**, not ecosystem-wide rates of obsolescence. They do not measure execution or active usage.

## Needs adjudication (three distinct skills, four match rows)

1. `00dd61d137839716b8a8dcc46bb8784cf28c32aa`, line 45, `python-version: 3.8+`: this is a **minimum compatibility range**, not a pinned Python 3.8 runtime; later supported versions satisfy it. Classed `uncertain`.
2. `00e724395e74f74b501990a307197db8662a696e`, line 197 (two duplicate rule matches), `python:3.9`: a **conditional troubleshooting instruction** tells the agent to match an existing repository's image, rather than selecting Python 3.9 for a new environment. Classed `uncertain`.
3. `00ba6fcb85bc933e82e4cfc4c8c9c165fa7cdff9`, line 933, `nvm use 20`: the example demonstrates how to **persist environment changes** in Claude hooks; the specific runtime is incidental. Classed `uncertain`.

## Clear context-only cases (not independent recommended versions)

- `002493bc38bb9bfa9aa0d9778e4a61868971e199`, line 117: `FROM node:20` occurs in an explicitly `<Bad>` Dockerfile. Other entries in the *same skill* are positively framed, so the skill still has other provisionally confirmed matches.
- `01984cd70c9f91cb546ce7574f4d68f88aac8bfb`, line 27: `from node:18` is explicitly labeled `Wrong - instruction case (older Docker)`. The same skill has separately labeled correct examples using `FROM node:18`.

## Source validation and date correction

- Node.js 16: EOL **2023-09-11**.
- Node.js 18: EOL **2025-04-30**.
- Node.js 20: EOL **2026-04-30**.
- Source: Node.js Release Working Group, https://github.com/nodejs/Release.
- The webpage https://nodejs.org/en/about/previous-releases gives **2026-03-24** under *Last updated* for Node.js 20; that is **not the official scheduled EOL date**. The original `rules.json` appears to use the last-updated value in `effective_date`. The provided `rules_corrected_dates.json` uses the conservative **2026-04-30** EOL date for all three Node detection rules. The per-major EOL dates differ, so retain the separate dates above for citations. **This correction does not change classifications for a 2026-07-31 cutoff**.
- Python 3.9: EOL **2025-10-31**, https://peps.python.org/pep-0596/.
- Direct `python setup.py install`: deprecated in Setuptools 58.3.0, https://packaging.python.org/en/latest/discussions/setup-py-deprecated/.
- Python 3.8 reached EOL before the snapshot; see https://devguide.python.org/versions/.

## Files

- `RQ1_ai_assisted_review.csv`: 78 provisional line-level verdicts and explanation/source URLs.
- `RQ1_per_skill_summary.csv`: 37 distinct skills and how many flags they have.
- `rules_corrected_dates.json`: copy of the original 10 rules with Node rule support-date correction.
- `merge_ai_review.py`: merges provisional decisions into the original `results/rq1/review_all.csv` without overwriting it and computes a deduplicated occurrence-weighted summary.

## Run from your RQ1 directory

Copy the `RQ1_ai_assisted_review.csv` and `merge_ai_review.py` files into your `RQ1/` folder. Then:

```bash
python merge_ai_review.py \
  --original results/rq1/review_all.csv \
  --draft RQ1_ai_assisted_review.csv \
  --out results/rq1/review_all_with_ai_draft.csv
```

Inspect and correct the `review_verdict` and `verification_notes` columns in `results/rq1/review_all_with_ai_draft.csv`. Replace the `reviewer` field with **your name only after you independently inspect** the evidence. Then run:

```bash
python review.py \
  --reviews results/rq1/review_all_with_ai_draft.csv \
  --out results/rq1/review_all_metrics.json
```

The supplied `merge_ai_review.py` also generates `results/rq1/ai_draft_summary.json` for distinct-skill and occurrence-weighted counts. The existing `review.py` only summarizes match-level classifications.

For fully reproducible evidence dates, replace your current `rules.json` with the supplied corrected file, then rerun `rq1.py` and reapply the draft decisions. Any pipeline output using the old rules will still show the incorrect shared `2026-03-24` Node support cutoff.

## Research-integrity caveats

- Review the **100 sampled nonmatching skills** for false negatives; the uploaded archive contains only positive-rule matches.
- Report confirmed *EOL version references* separately from deprecated commands, rather than claiming all samples are broken or vulnerable.
- Avoid presenting a false-positive estimate from these purposively inspected 78 matches as an unbiased ecosystem-wide prevalence estimate.
- Do not equate occurrence with use, commit date with staleness, or EOL with demonstrable incompatibility.
