import csv
import tempfile
import unittest
from pathlib import Path
from merge_negative_review import merge

class NegativeMergeTests(unittest.TestCase):
    def test_does_not_overwrite_existing_human_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig, draft, out = (root/x for x in ('original.csv','draft.csv','merged.csv'))
            with orig.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['file_sha','occurrences','repo_count','missed_obsolete_instruction','rule_id_or_new_rule','verification_notes'])
                w.writeheader();w.writerow(dict(file_sha='abc',occurrences=2,repo_count=2,missed_obsolete_instruction='yes',rule_id_or_new_rule='human_rule',verification_notes='human decided'))
            with draft.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['file_sha','occurrences','repo_count','missed_obsolete_instruction','rule_id_or_new_rule','verification_notes','ai_review_verdict','review_status'])
                w.writeheader();w.writerow(dict(file_sha='abc',occurrences=2,repo_count=2,missed_obsolete_instruction='no',rule_id_or_new_rule='',verification_notes='AI says no',ai_review_verdict='no_evidence_found',review_status='AI_draft_requires_human_verification'))
            r=merge(orig,draft,out)
            self.assertEqual(r['rows'],1)
            with out.open(newline='') as f:
                m=next(csv.DictReader(f))
            self.assertEqual(m['missed_obsolete_instruction'],'yes')
            self.assertEqual(m['verification_notes'],'human decided')
            self.assertEqual(m['ai_review_verdict'],'no_evidence_found')
            self.assertFalse(orig.read_text()==out.read_text())
    def test_rejects_mismatched_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); orig=root/'a.csv';draft=root/'b.csv'
            orig.write_text('file_sha,occurrences\na,1\n')
            draft.write_text('file_sha,occurrences\nb,1\n')
            with self.assertRaises(ValueError):merge(orig,draft,root/'c.csv')
if __name__=='__main__':unittest.main()
