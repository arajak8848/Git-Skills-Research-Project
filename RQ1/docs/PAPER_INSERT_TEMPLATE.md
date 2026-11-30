# RQ1 paper insert — fill ONLY after actual sample run and human validation

## Proposed methodology (adapt to actual execution)

We examined the July 2026 GitSkills sample, comprising [N] distinct SKILL.md texts representing [M] occurrences across [R] repositories. To avoid counting verbatim copies as independent evidence, the unit of analysis was the distinct content hash (`file_sha`); occurrence-weighted results were reported separately. We implemented a rule-based static detector for documented deprecated commands and end-of-life software-version pins, anchoring each rule to a date and an official project source that predates the July 2026 snapshot. We treated raw pattern matches as **candidates**, used contextual checks to prioritize manual inspection, and manually reviewed [n] candidates using a defined rubric. Where commit metadata was available, we summarized file-path update activity descriptively, without assuming that long-unmodified instructions are obsolete.

## Result placeholders (MUST NOT use before actual data)

- Distinct skills scanned: [N] (define all/valid/canonical).
- Skill occurrences represented: [M].
- Unvalidated content-level candidates: [C] / [N] = [P]%. Do not call this confirmed prevalence.
- Occurrences of candidate contents: [O] / [M] = [Q]%.
- Distribution across rule categories: [table of n, distinct hashes, occurrences].
- Completed manual review: [n], with [k] confirmed recommendations, [x] context/historical, [y] not applicable, [z] uncertain.
- Estimated rule-match precision within reviewed sample: [p]%, 95% CI [lower, upper]. Note *match-level* denominator.
- Definitively verified distinct skill prevalence **within studied rule set**: [C_verified]/[N] = [rate]% ONLY IF ALL FLAGGED DISTINCT SKILLS REVIEWED. Otherwise report verified cases as a conservative lower bound and candidate ceiling; neither estimates overall ecosystem staleness.
- Among skills with path-history metadata: [n1] candidates and [n0] noncandidates, with median time since last change [x], [y] days. These subsets are not random.

## Interpretation

Do **not** claim that these cases executed, were malicious, introduced actual software compromise, or were outdated when originally authored. The measured property is a reference to documented deprecation/EOL at the July 2026 snapshot. Coverage is restricted to a finite, documented set of tools and patterns.
