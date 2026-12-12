import unittest,json,copy
from pathlib import Path
from retrieval import Store
DATA=json.loads((Path(__file__).parent/'corpus.json').read_text())
class EvidenceContract(unittest.TestCase):
    def test_owned_supported_questions_have_exact_current_citations(self):
        with Store(DATA['documents']) as s:
            for case in DATA['answer_cases']:
                a=s.answer(case['query'],'public',task='task-1')
                self.assertEqual(a['status'],'ANSWER')
                self.assertEqual(a['citation']['id'],case['source'])
                self.assertTrue(s.validate(a,'public','task-1'))
    def test_unsupported_and_action_requests_are_refused(self):
        with Store(DATA['documents']) as s:
            for q in DATA['refusal_cases']: self.assertEqual(s.answer(q,'public','t')['status'],'REFUSE',q)
    def test_acl_revocation_delete_and_update_invalidate_previous_answers(self):
        with Store(DATA['documents']) as s:
            a=s.answer('refund policy','public','t')
            self.assertFalse(s.validate(a,'staff','t'))
            self.assertFalse(s.validate(a,'public','other-task'))
            forged=copy.deepcopy(a);forged['receipt']='caller-invented'
            self.assertFalse(s.validate(forged,'public','t'))
            s.revoke('refund');self.assertFalse(s.validate(a,'public','t'))
            self.assertEqual(s.answer('refund policy','public','t')['status'],'REFUSE')
            s.update({'id':'refund','version':2,'acl':['public'],'text':'Refund policy: Refund requests are accepted within 7 days.'})
            self.assertFalse(s.validate(a,'public','t'))
            b=s.answer('refund policy','public','t');self.assertEqual(b['citation']['version'],2)
            s.delete('refund');self.assertFalse(s.validate(b,'public','t'))
            self.assertEqual(s.db.execute('SELECT COUNT(*) FROM docs WHERE id=?',('refund',)).fetchone()[0],0)
            self.assertEqual(s.search('refund','public'),[])
    def test_quote_source_and_version_tamper_rejected(self):
        with Store(DATA['documents']) as s:
            a=s.answer('refund policy','public','t')
            for field,value in [('id','hours'),('version',999),('sha256','0'*64),('start',1),('end',1)]:
                bad=copy.deepcopy(a);bad['citation'][field]=value
                self.assertFalse(s.validate(bad,'public','t'))
            bad=copy.deepcopy(a);bad['answer']='fabricated text'
            self.assertFalse(s.validate(bad,'public','t'))
    def test_support_never_sends_and_escalates_unknown(self):
        with Store(DATA['documents']) as s:
            self.assertEqual(s.support('refund policy','public','ticket-1')['status'],'DRAFT_ONLY')
            self.assertEqual(s.support('alien warranty','public','ticket-2')['status'],'ESCALATE')

if __name__=='__main__':unittest.main(verbosity=2)
