"""Merge AI-assisted decisions into user's original GitSkills review_all.csv.

Does not overwrite the original. Human validation is still required.
Run from the RQ1 repository directory after copying the draft CSV locally.
"""
from __future__ import annotations
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

KEYS=('file_sha','rule_id','line_number','match')
REVIEW_FIELDS=('review_verdict','reviewer','verification_notes','source_checked_as_of_2026_07')

def load_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        return list(reader),list(reader.fieldnames or [])

def key(row):
    return tuple(str(row.get(k,'')).strip() for k in KEYS)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--original',type=Path,required=True)
    a.add_argument('--draft',type=Path,required=True)
    a.add_argument('--out',type=Path,default=Path('results/rq1/review_all_with_ai_draft.csv'))
    a.add_argument('--summary',type=Path,default=Path('results/rq1/ai_draft_summary.json'))
    args=a.parse_args()
    if args.original.resolve()==args.out.resolve():
        raise SystemExit('Refusing to overwrite original review_all.csv')
    original,cols=load_csv(args.original)
    draft,_=load_csv(args.draft)
    if not original or not draft: raise SystemExit('Empty input CSV')
    if not all(k in cols for k in KEYS+REVIEW_FIELDS):
        raise SystemExit('Unexpected original CSV headers; check review_all.csv schema')
    look={}
    for r in draft:
        k=key(r)
        if k in look and any(r.get(field)!=look[k].get(field) for field in REVIEW_FIELDS):
            raise SystemExit('Conflicting draft decisions for same key: '+str(k))
        look[k]=r
    missing=[]
    for r in original:
        k=key(r)
        if k not in look:
            missing.append(k); continue
        for field in REVIEW_FIELDS:
            r[field]=look[k][field]
    if missing:
        raise SystemExit(f'No output written; {len(missing)} unmatched original rows, e.g. {missing[:3]}')
    if len(original)!=78 or len({r['file_sha'] for r in original})!=37:
        print('WARNING: Input differs from the 78-row, 37-skill dataset reviewed here; please reconcile before citation')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(original)
    sha_info={}
    for r in original:
        sha=r['file_sha']
        n=int(r.get('occurrences') or 0)
        if sha in sha_info and sha_info[sha]['occurrences']!=n:
            raise SystemExit(f'Inconsistent occurrences for SHA {sha}')
        sha_info.setdefault(sha,{'occurrences':n,'confirmed':False,'uncertain':False})
        if r['review_verdict']=='confirmed_recommended':sha_info[sha]['confirmed']=True
        if r['review_verdict']=='uncertain':sha_info[sha]['uncertain']=True
    total_distinct=13000
    total_occurrences=29786
    confirmed_shas=[s for s in sha_info.values() if s['confirmed']]
    summary={
        'status':'AI-assisted draft, not human-validated findings',
        'review_rows':len(original),
        'verdicts':dict(Counter(r['review_verdict'] for r in original)),
        'unique_candidate_skills':len(sha_info),
        'unique_provisionally_confirmed_skills':len(confirmed_shas),
        'provisional_unique_skill_fraction':len(confirmed_shas)/total_distinct,
        'provisional_unique_skill_percent':100*len(confirmed_shas)/total_distinct,
        'occurrences_of_provisionally_confirmed_skills':sum(s['occurrences'] for s in confirmed_shas),
        'provisional_occurrence_fraction':sum(s['occurrences'] for s in confirmed_shas)/total_occurrences,
        'provisional_occurrence_percent':100*sum(s['occurrences'] for s in confirmed_shas)/total_occurrences,
        'warnings':['These figures require human sign-off and are restricted to the rule set.',
                    'Do not infer sensitivity from reviewed positives without inspecting negative sample.',
                    'An occurrence reflects a dataset copy, not observed execution or ongoing use.']
    }
    args.summary.parent.mkdir(parents=True,exist_ok=True)
    args.summary.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))
    print('Saved:',args.out)
    print('Saved:',args.summary)

if __name__=='__main__':main()
