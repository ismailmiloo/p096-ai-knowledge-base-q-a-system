from pathlib import Path; import json; from retrieval import Store; data=json.loads(Path('corpus.json').read_text());
with Store(data['documents']) as s:
 a=s.answer('refund policy','public','kb'); s.update(dict(id='refund',version=2,acl=['public'],text='Refund policy: Refund requests are accepted within 7 days.')); assert not s.validate(a,'public','kb'); b=s.answer('refund policy','public','kb'); print(json.dumps(b,indent=2)); s.delete('refund'); assert not s.validate(b,'public','kb'); print(s.answer('refund policy','public','kb'))
