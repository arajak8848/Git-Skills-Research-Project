#!/usr/bin/env python3
"""Reproduce the July 2026 GitSkills RQ1 baseline and stage AI review drafts.

Always run this program from any directory: paths resolve relative to this file.
Writes only to ignored data/ and results/. Never executes skills' code.
"""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def step(*args: str) -> None:
    print('\n> ' + ' '.join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--skip-tests', action='store_true')
    p.add_argument('--skip-download', action='store_true', help='Require existing data/agent_skills_sample.db')
    p.add_argument('--skip-merges', action='store_true')
    args = p.parse_args()
    db = ROOT / 'data' / 'agent_skills_sample.db'
    if not db.exists():
        if args.skip_download:
            p.error(f'Database missing: {db}')
        step('download_sample.py')
    else:
        print('Using existing local database:', db, flush=True)
    if not args.skip_tests:
        step('-m', 'unittest', 'discover', '-s', 'tests', '-v')
        step('-m', 'unittest', 'discover', '-s', 'validation', '-p', 'test_*.py', '-v')
    step('rq1.py', '--db', 'data/agent_skills_sample.db', '--out', 'results/rq1', '--review-n', '150')
    if not args.skip_merges:
        step('validation/merge_ai_review.py', '--original', 'results/rq1/review_all.csv',
             '--draft', 'validation/ai_drafts/RQ1_ai_assisted_review.csv',
             '--out', 'results/rq1/review_all_with_ai_draft.csv',
             '--summary', 'results/rq1/ai_draft_summary.json')
        step('validation/merge_negative_review.py', '--original', 'results/rq1/negative_review_sample.csv',
             '--draft', 'validation/ai_drafts/RQ1_negative_AI_assisted_review.csv',
             '--out', 'results/rq1/negative_review_with_ai_draft.csv')
    print('\nCompleted. Outputs: ' + str(ROOT / 'results/rq1'), flush=True)
    print('AI classifications are drafts. Human sign-off is still required.', flush=True)


if __name__ == '__main__':
    main()
