import csv
import subprocess
import sys
from pathlib import Path

csv_path = Path("results/rq1/review_all.csv")
output_dir = Path("results/rq1/candidate_skills")
output_dir.mkdir(parents=True, exist_ok=True)

with csv_path.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

unique_shas = sorted(set(row["file_sha"] for row in rows))

for index, sha in enumerate(unique_shas, start=1):
    result = subprocess.run(
        [
            sys.executable,
            "inspect_skill.py",
            "--db", "data/agent_skills_sample.db",
            "--sha", sha,
        ],
        capture_output=True,
        text=True,
    )

    output_file = output_dir / f"{sha}.txt"

    matches = [
        row for row in rows
        if row["file_sha"] == sha
    ]

    header = (
        f"Skill {index}/{len(unique_shas)}\n"
        f"SHA: {sha}\n"
        f"Detected matches:\n"
        + "\n".join(
            f"- Line {row['line_number']}: "
            f"{row['rule_id']} — {row['match']}"
            for row in matches
        )
        + "\n\nFULL SKILL:\n\n"
    )

    output_file.write_text(
        header + (result.stdout if result.returncode == 0 else result.stderr),
        encoding="utf-8",
    )

print(f"Extracted {len(unique_shas)} unique skills into {output_dir}")
