# RQ1 validation workflow

The two CSV files under `ai_drafts/` contain **AI-assisted preliminary review proposals**. They are not human annotations and do not independently verify the claims.

1. Recreate baseline candidates and negative-sample template with `python run_pipeline.py` from `RQ1/`.
2. Review `results/rq1/review_all_with_ai_draft.csv`. Inspect candidate full skill text with `python inspect_skill.py --db data/agent_skills_sample.db --sha <actual-file-sha>`. Verify official historical sources as of **2026-07-31**.
3. Check the positive-review `uncertain` rows carefully (including `3.8+` ranges, conditional Python 3.9 use, `nvm use 20`). Also check negative examples labeled “Bad” or “Wrong”.
4. Review `results/rq1/negative_review_with_ai_draft.csv`; the highlighted Redis `SETEX` and `Node 16+` cases require human adjudication.
5. Record the real human reviewer and the evidence in new files that you preserve separately (do not label any AI-only row as human-confirmed).
6. Only after sign-off should you calculate and report confirmed prevalence at unique-`file_sha` and occurrence levels. Avoid averaging line-level matches as if they were skills.

**Unresolved issues:** The original detector uses the Node 20 EOL last-update date 2026-03-24 rather than the schedule EOL 2026-04-30. The proposed correction is retained in `ai_drafts/rules_corrected_dates.json` without changing `rules.json`. The potential Redis `setex` missed rule should first be historically verified for the library method, then screened across all 13,000 skills before revising the prevalence numerator.

`positive_per_skill_summary.csv` and the negative screening inventory are under `validation/evidence/` and ignored by Git. The actual 83 MiB dataset archive and extracted source texts are not bundled.

## Output files

| Generated artifact | Meaning |
|---|---|
| `results/rq1/metrics.json` | Original 10-rule candidate counts |
| `results/rq1/summary.md` | Original preliminary scan summary |
| `results/rq1/review_all.csv` | Blank review template regenerated from the sample |
| `results/rq1/review_all_with_ai_draft.csv` | Joined positive AI verdicts |
| `results/rq1/ai_draft_summary.json` | Unique-skill provisional summary, not validated |
| `results/rq1/negative_review_sample.csv` | Regenerated original 100 nonmatching candidates |
| `results/rq1/negative_review_with_ai_draft.csv` | Joined negative AI verdicts |

**Reproducibility:** The existing AI drafts refer to the original July sample, seeded selection, and rules. If you change the sampling seed, database release, detection rules, or population, the review drafts may fail to merge correctly; that is intentional to avoid mismatched labels.
