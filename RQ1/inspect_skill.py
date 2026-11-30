"""Read ONE SKILL.md text from the local sample to validate an RQ1 match.

Never executes the text. Treat content as untrusted, and do not publish it
without respecting the originating repository's license and privacy.
"""
import argparse
import sqlite3
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--sha", required=True, help="Exact file_sha shown in review_sample.csv")
    args = p.parse_args()
    db = sqlite3.connect(f"file:{args.db.resolve()}?mode=ro", uri=True)
    try:
        row = db.execute(
            "SELECT content FROM artifacts WHERE file_sha=? AND dedup_primary=1 LIMIT 1",
            (args.sha,),
        ).fetchone()
    finally:
        db.close()
    if not row or row[0] is None:
        p.error("No representative text for this SHA in the local database")
    print(row[0])

if __name__ == "__main__":
    main()
