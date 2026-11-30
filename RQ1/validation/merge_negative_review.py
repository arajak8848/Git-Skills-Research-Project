#!/usr/bin/env python3
"""Non-destructively merge an AI-assisted negative-review draft into the
original RQ1 negative_review_sample.csv, keyed by file_sha.

This script never edits the input CSVs and does not convert an AI draft into a
human-verified label. If an original row already contains human annotations,
those are preserved. Python 3 standard library only.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

KEY = 'file_sha'
PRESERVE_COLUMNS = {
    'missed_obsolete_instruction', 'rule_id_or_new_rule', 'verification_notes',
    'human_reviewer', 'human_verdict', 'human_notes', 'review_status',
}

def load_csv(path):
    with Path(path).open('r', encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or KEY not in reader.fieldnames:
            raise ValueError(f'{path}: missing required {KEY} column')
        rows = list(reader)
        if len(rows) != len({r[KEY] for r in rows}):
            raise ValueError(f'{path}: duplicate {KEY} values')
        return rows, list(reader.fieldnames)

def merge(original_path, draft_path, output_path):
    original, original_cols = load_csv(original_path)
    draft, draft_cols = load_csv(draft_path)
    draft_by_sha = {r[KEY]: r for r in draft}
    original_shas = {r[KEY] for r in original}
    missing = original_shas - set(draft_by_sha)
    extra = set(draft_by_sha) - original_shas
    if missing or extra:
        raise ValueError(f'SHA mismatch: {len(missing)} original rows missing from AI draft; '
                         f'{len(extra)} AI draft rows missing from original. '
                         'Do not merge different samples.')
    cols = original_cols + [x for x in draft_cols if x not in original_cols]
    output = []
    preserved = 0
    for row in original:
        d = draft_by_sha[row[KEY]]
        m = dict(row)
        for col in draft_cols:
            if col == KEY:
                continue
            if col in ('occurrences','repo_count') and col in row:
                if row[col] and d[col] and str(row[col]) != str(d[col]):
                    raise ValueError(f'Dataset count mismatch for {row[KEY]}: {col}')
            if col in PRESERVE_COLUMNS and row.get(col, '').strip():
                preserved += 1
                continue
            if col in ('occurrences', 'repo_count') and row.get(col, '').strip():
                continue
            m[col] = d.get(col, '')
        output.append(m)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.resolve() in {Path(original_path).resolve(), Path(draft_path).resolve()}:
        raise ValueError('Output must not overwrite either input CSV')
    with output_path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=cols)
        writer.writeheader()
        writer.writerows(output)
    return {'status': 'AI-assisted draft, NOT a human-validated review',
            'rows':len(output),
            'ai_verdicts':dict(Counter(r.get('ai_review_verdict','') for r in output)),
            'preexisting_fields_preserved':preserved,
            'output':str(output_path)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original', required=True, help='Original negative_review_sample.csv')
    p.add_argument('--draft', required=True, help='RQ1_negative_AI_assisted_review.csv')
    p.add_argument('--out', required=True, help='New CSV output path')
    a=p.parse_args()
    print(json.dumps(merge(a.original,a.draft,a.out), indent=2))

if __name__=='__main__':
    main()
