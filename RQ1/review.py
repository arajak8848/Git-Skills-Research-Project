"""Summarize human review of RQ1 rule matches (not an obsolescence classifier)."""
from __future__ import annotations
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

VALID = {"confirmed_recommended", "context_only", "not_obsolete", "uncertain"}


def wilson_interval(k: int, n: int, z: float = 1.96):
    if not n: return None
    p = k/n
    center = (p + z*z/(2*n))/(1+z*z/n)
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))/(1+z*z/n)
    return [max(0, center-half), min(1, center+half)]


def summarize_review(path: Path, expected_total: int | None = None) -> dict:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("Review file is empty. Run rq1.py and fill the review_verdict column first.")
    if "review_verdict" not in rows[0]:
        raise ValueError("Expected 'review_verdict' column; use review_sample.csv or review_all.csv.")
    invalid = sorted({r["review_verdict"].strip() for r in rows if r["review_verdict"].strip() not in VALID | {""}})
    if invalid:
        raise ValueError(f"Unknown verdict(s): {invalid}. Allowed: {sorted(VALID)}")
    checked = [r for r in rows if r["review_verdict"].strip() in VALID]
    confirmed = [r for r in checked if r["review_verdict"].strip() == "confirmed_recommended"]
    types = Counter(r["review_verdict"] for r in checked)
    by_rule = {}
    for rule in sorted({r["rule_id"] for r in checked}):
        relevant = [r for r in checked if r["rule_id"] == rule]
        positives = sum(r["review_verdict"] == "confirmed_recommended" for r in relevant)
        by_rule[rule] = {"reviewed": len(relevant), "confirmed": positives,
                         "confirmed_fraction": positives/len(relevant),
                         "95_percent_wilson_ci": wilson_interval(positives, len(relevant))}
    return {
        "review_file": str(path), "review_rows": len(rows), "completed": len(checked),
        "not_reviewed": len(rows)-len(checked), "verdict_counts": dict(types),
        "confirmed_matches": len(confirmed),
        "precision_among_reviewed_matches": len(confirmed)/len(checked) if checked else None,
        "95_percent_wilson_ci": wilson_interval(len(confirmed), len(checked)),
        "unique_confirmed_skills_within_review": len({r["file_sha"] for r in confirmed}),
        "rules": by_rule,
        "warnings": [
            "A match-level sample estimates precision of pattern matches, NOT prevalence of obsolete skills.",
            "Do not extrapolate the reviewed subset as if it were an exhaustive count.",
            "An exact confirmed unique-skill prevalence requires classification of all candidate skills, including negative cases.",
            "Reviewing only snippets can miss context; open the entire skill when necessary."
        ]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    summary = summarize_review(args.reviews)
    dest = args.out or args.reviews.with_suffix(".review_metrics.json")
    dest.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
