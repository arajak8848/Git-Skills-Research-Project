"""Download official GitSkills SQLite sample (82.7 MB ZIP) to ./data.

Requires network access to raw.githubusercontent.com; the sample is not bundled
with this source archive. Use manual browser download if GitHub rate-limits.
"""
from __future__ import annotations
import argparse
import hashlib
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

URL = "https://raw.githubusercontent.com/giuseppedestefanis/gitskills-sample/main/agent_skills_sample.zip"
ROOT = Path(__file__).resolve().parent


def download(destination: Path, url: str = URL) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        print(f"Archive already present: {destination}")
        return destination
    request = urllib.request.Request(url, headers={"User-Agent": "CS399-GitSkills-RQ1/1.0"})
    partial = destination.with_suffix(".part")
    try:
        with urllib.request.urlopen(request, timeout=90) as response, partial.open("wb") as out:
            total = response.headers.get("Content-Length")
            downloaded = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk: break
                out.write(chunk); downloaded += len(chunk)
                if downloaded % (20*1024*1024) < len(chunk):
                    print(f"Downloaded {downloaded/(1024*1024):.0f} MiB" + (f" / {int(total)/(1024*1024):.0f} MiB" if total else ""))
        if not zipfile.is_zipfile(partial):
            raise RuntimeError("Downloaded file was not a ZIP archive; check URL and connection")
        partial.replace(destination)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    return destination


def extract_database(archive: Path, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        print("Database already extracted:", destination)
        return destination
    with zipfile.ZipFile(archive) as zf:
        members = [m for m in zf.infolist() if Path(m.filename).name == "agent_skills_sample.db" and not m.is_dir()]
        if len(members) != 1:
            raise RuntimeError("Expected exactly one agent_skills_sample.db inside archive")
        # Copy the one expected file; do not extract arbitrary ZIP paths.
        with zf.open(members[0]) as inp, destination.open("wb") as out:
            while True:
                chunk = inp.read(1024 * 1024)
                if not chunk: break
                out.write(chunk)
    with destination.open("rb") as f:
        if f.read(16) != b"SQLite format 3\x00":
            destination.unlink(missing_ok=True)
            raise RuntimeError("Extracted file is not a SQLite database")
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=ROOT/"data")
    args = parser.parse_args()
    dest = args.outdir / "agent_skills_sample.db"
    archive = download(args.outdir / "agent_skills_sample.zip")
    dbfile = extract_database(archive, dest)
    db = sqlite3.connect(f"file:{dbfile.resolve()}?mode=ro", uri=True)
    try:
        row = db.execute("SELECT COUNT(*), COUNT(DISTINCT file_sha) FROM artifacts").fetchone()
    finally:
        db.close()
    print(f"Database ready: {dbfile}\nSkill occurrences: {row[0]:,}; distinct contents: {row[1]:,}")
    if row != (29786, 13000):
        print("WARNING: counts differ from documented July 2026 sample; verify dataset version.")

if __name__ == "__main__":
    main()
