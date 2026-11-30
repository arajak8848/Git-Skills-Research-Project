import json
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from sys import path as syspath
syspath.insert(0, str(Path(__file__).resolve().parents[1]))
from rq1 import analyze, detect, fetch_skills, rules_asof, version_mentions
from review import summarize_review

RULES = rules_asof()


def synthetic_db(path):
    """SYNTHETIC FIXTURE. These are NOT GitSkills records or empirical results."""
    db = sqlite3.connect(path)
    db.executescript('''
    CREATE TABLE artifacts (
        repo_full_name TEXT, path TEXT, filename TEXT, location_class TEXT,
        file_sha TEXT, dedup_primary INTEGER, content TEXT,
        frontmatter_valid INTEGER, first_commit_at TEXT, last_commit_at TEXT,
        commit_count INTEGER, history_fetched INTEGER
    );
    ''')
    documents = [
        ("a", "To make a new app, run npx create-react-app my-app", 3),
        ("b", "Avoid npx create-react-app; prefer Vite", 1),
        ("c", "Use FROM node:18-alpine in your Dockerfile", 2),
        ("d", "Use Python 3.10 for testing and node:22 in production", 1),
        ("e", "aws ecr get-login-password | docker login", 1),
        ("f", "Run python setup.py install", 1),
        ("g", "Run python -m pip search pytest using the default PyPI index", 1),
        ("h", "The correct command is git status", 1),
        ("i", "Use aws ecr get-login with AWS CLI v1", 1),
        ("j", "Set python-version: '3.9'", 1),
    ]
    for sha, content, copies in documents:
        for n in range(copies):
            db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (f"fixture/{sha}_{n}", "SKILL.md", "SKILL.md", "canonical", sha,
                        int(n == 0), content if n == 0 else None, 1, "2025-01-01", "2026-03-01", 2, 1))
    db.commit(); db.close()

class RQ1Tests(unittest.TestCase):
    def test_create_react_app(self):
        ids = {x["rule_id"] for x in detect("Run npx create-react-app hello", RULES)}
        self.assertIn("create_react_app", ids)

    def test_negative_context_not_confirmed(self):
        row = detect("Avoid npx create-react-app; use Vite instead", RULES)[0]
        self.assertEqual(row["context_status"], "discussion_or_warning")

    def test_aws_replacement_not_flagged(self):
        self.assertFalse(detect("aws ecr get-login-password", RULES))

    def test_non_eol_runtimes_not_flagged(self):
        self.assertFalse(detect("FROM node:22\nFROM python:3.10", RULES))

    def test_eol_runtime_matches(self):
        found = detect("FROM node:18\npython-version: '3.9'", RULES)
        self.assertEqual(sum(x["category"] == "eol_version" for x in found), 2)

    def test_version_mentions_are_unclassified(self):
        self.assertEqual(version_mentions("Python 3.10 and Node.js 22"), ["node.js 22", "python 3.10"])

    def test_cutoff_excludes_future_deprecations(self):
        self.assertNotIn("create_react_app", {x["id"] for x in rules_asof(asof=date(2024, 1, 1))})

    def test_real_schema_shape_and_reuse_accounting(self):
        with tempfile.TemporaryDirectory() as d:
            dbfile = Path(d)/"synthetic.db"; synthetic_db(dbfile)
            conn = sqlite3.connect(dbfile)
            skills = fetch_skills(conn)
            self.assertEqual(len(skills), 10)
            self.assertEqual(sum(s["occurrences"] for s in skills), 13)
            conn.close()
            metrics = analyze(dbfile, Path(d)/"out", review_n=4)
            self.assertEqual(metrics["unique_skill_contents_scanned"], 10)
            self.assertEqual(metrics["skill_occurrences_scanned"], 13)
            self.assertEqual(metrics["unique_candidate_skills"], 7)  # a,b,c,f,g,i,j
            self.assertEqual(metrics["candidate_occurrences"], 10)  # 3+1+2+1+1+1+1
            self.assertEqual(metrics["by_rule"]["create_react_app"]["unique_contents"], 2)
            self.assertEqual(metrics["negative_review_sample_size"], 3)
            self.assertTrue((Path(d)/"out"/"review_all.csv").exists())

    def test_review_metrics_separate_from_prevalence(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"reviews.csv"
            p.write_text("file_sha,rule_id,review_verdict\na,create_react_app,confirmed_recommended\nb,create_react_app,context_only\n", encoding="utf-8")
            m = summarize_review(p)
            self.assertEqual(m["precision_among_reviewed_matches"], 0.5)
            self.assertEqual(m["unique_confirmed_skills_within_review"], 1)

if __name__ == "__main__":
    unittest.main()

