"""RQ1: dated, documented obsolescence indicators in the GitSkills SQLite sample.

Read-only; never executes SKILL.md commands or accesses repositories by URL.
Works with Python 3.9+ standard library. Intended snapshot: 2026-07-31.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
RULES_FILE = HERE / "rules.json"
CONTEXT_NEGATIVE = re.compile(
    r"\b(?:do not|don't|avoid|never use|deprecated|obsolete|no longer|"
    r"replaced by|instead of|used to|previously|historical|migration from|"
    r"not recommended|stop using|outdated|legacy example)\b", re.I
)
GENERIC_VERSION = re.compile(r"\b(Python|Node(?:\.js)?)\s+v?(\d{1,2}(?:\.\d{1,2}){0,2})\b", re.I)


def rules_asof(path: Path = RULES_FILE, asof: date = date(2026, 7, 31)) -> list[dict]:
    config = json.loads(path.read_text(encoding="utf-8"))
    rules = []
    for entry in config["rules"]:
        if date.fromisoformat(entry["effective_date"]) > asof:
            continue
        # Build regex from sourced, fixed rules. Do not evaluate skill contents as code.
        rules.append({**entry, "regex": re.compile(entry["pattern"], re.I)})
    return rules


def detect(text: str, rules: list[dict]) -> list[dict]:
    """Return evidence records; candidate != confirmed obsolete instruction."""
    results = []
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        for rule in rules:
            for match in rule["regex"].finditer(line):
                # Examine current line and nearest preceding instruction for a negation.
                context = " ".join(lines[max(0, number - 2): min(len(lines), number + 1)])
                negative = bool(CONTEXT_NEGATIVE.search(context))
                results.append({
                    "rule_id": rule["id"], "category": rule["category"],
                    "line_number": number, "match": match.group(0),
                    "line_excerpt": line.strip()[:280],
                    "context_status": "discussion_or_warning" if negative else "possible_instruction",
                    "source": rule["source"], "effective_date": rule["effective_date"],
                    "scope": rule["scope"],
                })
    return results


def verify_schema(connection: sqlite3.Connection) -> None:
    cols = {x[1] for x in connection.execute("PRAGMA table_info(artifacts)")}
    need = {"repo_full_name", "file_sha", "content", "dedup_primary"}
    if not need <= cols:
        raise ValueError(f"Not a compatible GitSkills database: missing {sorted(need - cols)}")


def fetch_skills(connection: sqlite3.Connection, population: str = "all") -> list[dict]:
    """One row per unique content, with complete copy counts from all occurrences."""
    verify_schema(connection)
    connection.row_factory = sqlite3.Row
    cols = {x[1] for x in connection.execute("PRAGMA table_info(artifacts)")}
    optional = [c for c in ("filename", "frontmatter_valid", "location_class", "first_commit_at", "last_commit_at", "commit_count", "history_fetched") if c in cols]
    select_optional = ", ".join("a." + c for c in optional)
    if select_optional:
        select_optional = ", " + select_optional
    # Copies are counted separately to avoid accidentally relying on only primary rows.
    counts = {r[0]: (r[1], r[2]) for r in connection.execute(
        "SELECT file_sha, COUNT(*), COUNT(DISTINCT repo_full_name) FROM artifacts GROUP BY file_sha"
    )}
    query = "SELECT a.file_sha, a.content" + select_optional + " FROM artifacts a WHERE a.dedup_primary=1 AND a.content IS NOT NULL"
    results = []
    for row in connection.execute(query):
        item = dict(row)
        if population == "valid" and item.get("frontmatter_valid") != 1:
            continue
        if population == "canonical" and item.get("location_class") != "canonical":
            continue
        item["occurrences"], item["repo_count"] = counts[item["file_sha"]]
        results.append(item)
    return results


def version_mentions(text: str) -> list[str]:
    return sorted({f"{m.group(1).lower()} {m.group(2)}" for m in GENERIC_VERSION.finditer(text)})


def event_age_days(ts, asof: date):
    if not ts:
        return None
    try:
        d = date.fromisoformat(str(ts)[:10])
        return (asof - d).days if d <= asof else None
    except ValueError:
        return None


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def analyze(db: Path, output: Path, rules_path: Path = RULES_FILE,
            population: str = "all", review_n: int = 150, seed: int = 399,
            asof: date = date(2026, 7, 31)) -> dict:
    if not db.exists():
        raise FileNotFoundError(f"Missing SQLite database: {db}. See README.md for download/extraction steps.")
    output.mkdir(parents=True, exist_ok=True)
    rules = rules_asof(rules_path, asof)
    connection = sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True)
    try:
        skills = fetch_skills(connection, population)
    finally:
        connection.close()
    hits, overview, generic = [], [], []
    history_ages = defaultdict(list)
    for skill in skills:
        sha = skill["file_sha"]
        found = detect(skill["content"], rules)
        for hit in found:
            # Privacy: no full content or direct repo paths in output.
            hits.append({"file_sha": sha, "occurrences": skill["occurrences"],
                         "repo_count": skill["repo_count"], **hit})
        rule_ids = sorted({h["rule_id"] for h in found})
        cats = sorted({h["category"] for h in found})
        age = event_age_days(skill.get("last_commit_at"), asof)
        if age is not None:
            history_ages["candidates" if found else "no_candidate"].append(age)
        overview.append({"file_sha": sha, "occurrences": skill["occurrences"],
                         "repo_count": skill["repo_count"], "n_hits": len(found),
                         "rule_ids": ";".join(rule_ids), "categories": ";".join(cats),
                         "last_commit_age_days": age if age is not None else "",
                         "history_available": 1 if age is not None else 0})
        for version in version_mentions(skill["content"]):
            generic.append({"file_sha": sha, "mention": version,
                            "occurrences": skill["occurrences"]})
    hits.sort(key=lambda h: (h["file_sha"], h["rule_id"], h["line_number"], h["match"]))
    overview.sort(key=lambda r: r["file_sha"])
    generic.sort(key=lambda r: (r["file_sha"], r["mention"]))
    fields_hits = ["file_sha", "rule_id", "category", "line_number", "match",
                   "line_excerpt", "context_status", "occurrences", "repo_count",
                   "effective_date", "source", "scope"]
    write_csv(output / "all_hits.csv", hits, fields_hits)
    write_csv(output / "skill_overview.csv", overview,
              ["file_sha", "occurrences", "repo_count", "n_hits", "rule_ids", "categories", "last_commit_age_days", "history_available"])
    write_csv(output / "version_mentions_for_triage.csv", generic,
              ["file_sha", "mention", "occurrences"])
    # Separate per-hit random review. Uniform over hits, not over distinct skills.
    chosen = random.Random(seed).sample(hits, min(review_n, len(hits)))
    chosen.sort(key=lambda r: (r["file_sha"], r["rule_id"], r["line_number"]))
    review_fields = fields_hits + ["review_verdict", "reviewer", "verification_notes", "source_checked_as_of_2026_07"]
    audit_rows = [{**h, "review_verdict": "", "reviewer": "",
                   "verification_notes": "", "source_checked_as_of_2026_07": ""} for h in chosen]
    write_csv(output / "review_sample.csv", audit_rows, review_fields)
    write_csv(output / "review_all.csv", [
        {**h, "review_verdict": "", "reviewer": "", "verification_notes": "",
         "source_checked_as_of_2026_07": ""} for h in hits
    ], review_fields)
    unique_candidates = {h["file_sha"] for h in hits}
    nonmatches = [s for s in skills if s["file_sha"] not in unique_candidates]
    negative_sample = random.Random(seed + 1).sample(nonmatches, min(100, len(nonmatches)))
    negative_sample.sort(key=lambda r: r["file_sha"])
    write_csv(output / "negative_review_sample.csv", [
        {"file_sha": s["file_sha"], "occurrences": s["occurrences"],
         "repo_count": s["repo_count"], "missed_obsolete_instruction": "",
         "rule_id_or_new_rule": "", "verification_notes": ""}
        for s in negative_sample
    ], ["file_sha", "occurrences", "repo_count", "missed_obsolete_instruction", "rule_id_or_new_rule", "verification_notes"])
    by_rule = {}
    for rule in rules:
        rule_hits = [h for h in hits if h["rule_id"] == rule["id"]]
        rule_shas = {h["file_sha"] for h in rule_hits}
        by_rule[rule["id"]] = {
            "category": rule["category"],
            "matched_lines": len(rule_hits),
            "unique_contents": len(rule_shas),
            "occurrences": sum(s["occurrences"] for s in skills if s["file_sha"] in rule_shas),
            "context_warnings": sum(h["context_status"] == "discussion_or_warning" for h in rule_hits),
        }
    categories = {}
    for category in sorted({r["category"] for r in rules}):
        cs = {h["file_sha"] for h in hits if h["category"] == category}
        categories[category] = {
            "unique_skill_contents_with_candidates": len(cs),
            "skill_occurrences_with_candidates": sum(s["occurrences"] for s in skills if s["file_sha"] in cs),
        }
    metrics = {
        "analysis_state": "UNVALIDATED_REGEX_CANDIDATES_NOT_EMPIRICALLY_CONFIRMED_OBSOLETE",
        "database_filename": db.name, "database_sha256": sha256sum(db),
        "population": population, "snapshot_date": asof.isoformat(),
        "unique_skill_contents_scanned": len(skills),
        "skill_occurrences_scanned": sum(s["occurrences"] for s in skills),
        "unique_candidate_skills": len(unique_candidates),
        "candidate_unique_skill_rate": (len(unique_candidates)/len(skills) if skills else None),
        "candidate_occurrences": sum(s["occurrences"] for s in skills if s["file_sha"] in unique_candidates),
        "raw_match_count": len(hits),
        "flagged_as_discussion_or_warning": sum(h["context_status"] == "discussion_or_warning" for h in hits),
        "manual_review_sample_size": len(chosen),
        "negative_review_sample_size": len(negative_sample),
        "by_category": categories,
        "by_rule": by_rule,
        "reuse_descriptives": {
            label: {
                "n": len(items),
                "mean_repositories_per_content": round(sum(s["repo_count"] for s in items) / len(items), 3) if items else None,
                "median_repositories_per_content": median([s["repo_count"] for s in items]) if items else None,
                "multi_repository_fraction": sum(s["repo_count"] > 1 for s in items) / len(items) if items else None,
            } for label, items in {
                "candidate": [s for s in skills if s["file_sha"] in unique_candidates],
                "no_candidate": nonmatches,
            }.items()
        },
        "history_sample": {
            label: {"n": len(ages), "median_days_since_last_commit": median(ages) if ages else None}
            for label, ages in history_ages.items()
        },
        "restrictions": [
            "No match is assumed to be a real obsolete instruction before manual review.",
            "Only ten curated patterns; no claim of exhaustive tool coverage.",
            "End-of-life software is an indicator of maintenance risk, not evidence of broken behavior.",
            "File history follows current paths and exists only for a nonrandom subset.",
            "Date of original writing/copying often unavailable; analysis is snapshot-only.",
            "Repeated file contents are counted once for content prevalence and with all copies for occurrence prevalence."
        ]
    }
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    c_rate = 100*metrics["candidate_unique_skill_rate"] if skills else 0
    table_rows = "\n".join(
        f"| `{ruleid}` | {v['category']} | {v['unique_contents']:,} | {v['occurrences']:,} | {v['matched_lines']:,} |"
        for ruleid, v in sorted(by_rule.items())
    )
    summary = f"""# GitSkills RQ1 — preliminary rule-detection output\n\n**NOT a count of confirmed obsolete skills.** A candidate is a text match to a rule sourced to official documentation.\n\n- Data: {db.name} (SHA-256 `{metrics['database_sha256']}`), snapshot {asof}\n- Population filter: `{population}`\n- Distinct contents scanned: **{len(skills):,}**\n- Occurrences represented: **{metrics['skill_occurrences_scanned']:,}**\n- Contents with any candidate: **{len(unique_candidates):,}** ({c_rate:.2f}%; unvalidated)\n- Occurrences of candidate contents: **{metrics['candidate_occurrences']:,}**\n- Raw pattern matches: **{len(hits):,}** (multiple matches per skill possible)\n- Matches in warning/history context: **{metrics['flagged_as_discussion_or_warning']:,}**\n- Manual review sample prepared: **{len(chosen):,}** match-level cases
- Negative spot-check sample prepared: **{len(negative_sample):,}** unique nonmatches

## Candidate indicators by documented rule (unvalidated)

| Rule | Indicator category | Unique contents | Occurrences | Raw matches |
|---|---|---:|---:|---:|
{table_rows}

**Next step:** Have reviewers fill `review_sample.csv`, confirming actual recommendation, tool context, and status as of July 2026. Do not use the candidate percentage as confirmed prevalence. Report categories separately and disclose detection coverage.\n"""
    (output / "summary.md").write_text(summary, encoding="utf-8")
    return metrics


def sha256sum(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Path to agent_skills_sample.db")
    parser.add_argument("--out", type=Path, default=HERE/"results"/"rq1")
    parser.add_argument("--rules", type=Path, default=RULES_FILE)
    parser.add_argument("--population", choices=["all", "valid", "canonical"], default="all")
    parser.add_argument("--asof", type=date.fromisoformat, default=date(2026, 7, 31))
    parser.add_argument("--review-n", type=int, default=150)
    parser.add_argument("--seed", type=int, default=399)
    args = parser.parse_args()
    try:
        metrics = analyze(args.db, args.out, args.rules, args.population, args.review_n,
                          args.seed, args.asof)
    except (ValueError, FileNotFoundError, sqlite3.Error) as e:
        parser.error(str(e))
    print((args.out / "summary.md").read_text())
    print("Files written to", args.out.resolve())

if __name__ == "__main__":
    main()
