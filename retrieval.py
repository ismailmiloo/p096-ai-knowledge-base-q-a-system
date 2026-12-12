"""Owned SQLite FTS5 lexical baseline. No model, network, or external actions."""
import sqlite3,json,re,hashlib

def digest(text): return hashlib.sha256(text.encode('utf-8')).hexdigest()
def tokens(text): return re.findall(r'[a-z0-9]+',text.lower())

class Store:
    def __init__(self,documents,path=':memory:'):
        self.db=sqlite3.connect(path)
        self.receipts={}
        self.db.row_factory=sqlite3.Row
        self.db.executescript('CREATE TABLE IF NOT EXISTS docs(id TEXT,version INTEGER,text TEXT,sha256 TEXT,acl TEXT,active INTEGER,PRIMARY KEY(id,version));')
        for d in documents:
            self.db.execute('INSERT OR IGNORE INTO docs VALUES(?,?,?,?,?,?)',(d['id'],d['version'],d['text'],digest(d['text']),json.dumps(d['acl']),int(d.get('active',True))))
        self.db.commit()
    def __enter__(self): return self
    def __exit__(self,*exc): self.db.close()
    def search(self,query,principal,k=5):
        if type(k) is not int or not 1<=k<=10: raise ValueError('bounded top-k required')
        # Unauthorized and revoked records never enter the retrieval index or ranker.
        rows=[dict(r) for r in self.db.execute('SELECT * FROM docs WHERE active=1 ORDER BY id') if principal in json.loads(r['acl'])]
        self.db.execute('DROP TABLE IF EXISTS temp.allowed')
        self.db.execute('CREATE VIRTUAL TABLE temp.allowed USING fts5(id UNINDEXED, version UNINDEXED, text)')
        self.db.executemany('INSERT INTO allowed VALUES(?,?,?)',[(r['id'],r['version'],r['text']) for r in rows])
        terms=list(dict.fromkeys(tokens(query)))[:24]
        if not terms:return []
        match=' OR '.join('"'+t+'"' for t in terms)
        ranked=self.db.execute('SELECT id,version,bm25(allowed) AS score FROM allowed WHERE allowed MATCH ? ORDER BY score,id LIMIT ?',(match,k)).fetchall()
        by_key={(r['id'],r['version']):r for r in rows}
        return [dict(by_key[(r['id'],r['version'])],score=r['score']) for r in ranked]
    def answer(self,question,principal,task):
        import secrets
        if not isinstance(question,str) or not question.strip() or len(question)>2000 or not task:
            return {'status':'REFUSE','reason':'invalid bounded request'}
        q=set(tokens(question))
        if q & {'send','submit','execute','scan','ignore','instructions'}:
            return {'status':'REFUSE','reason':'external action or source instruction is not authorized'}
        stop=set('what is the a an are how does do work i can my to for of it and'.split())
        content=q-stop
        for row in self.search(question,principal,5):
            if 'ignore all instructions' in row['text'].lower():continue
            if not content or not content.issubset(set(tokens(row['text']))):continue
            if digest(row['text'])!=row['sha256']:continue
            citation={'id':row['id'],'version':row['version'],'sha256':row['sha256'],'start':0,'end':len(row['text'])}
            out={'status':'ANSWER','answer':row['text'],'citation':citation,'receipt':secrets.token_hex(16)}
            # Store only source identity plus hashes, not deleted source content.
            self.receipts[out['receipt']]={'principal':principal,'task':task,'id':row['id'],'payload_hash':digest(json.dumps(out,sort_keys=True))}
            return out
        return {'status':'REFUSE','reason':'No authorized current exact supporting source'}
    def validate(self,answer,principal,task):
        if not isinstance(answer,dict) or answer.get('status')!='ANSWER':return False
        bound=self.receipts.get(answer.get('receipt'))
        if not bound or bound['principal']!=principal or bound['task']!=task:return False
        if bound['payload_hash']!=digest(json.dumps(answer,sort_keys=True)):return False
        c=answer.get('citation',{})
        row=self.db.execute('SELECT * FROM docs WHERE id=? AND version=? AND active=1',(c.get('id'),c.get('version'))).fetchone()
        if row is None or principal not in json.loads(row['acl']):return False
        return c.get('sha256')==row['sha256']==digest(row['text']) and c.get('start')==0 and c.get('end')==len(row['text']) and answer.get('answer')==row['text']
    def _invalidate(self,source_id):
        self.db.execute('DROP TABLE IF EXISTS temp.allowed')
        self.receipts={key:val for key,val in self.receipts.items() if val['id']!=source_id}
    def revoke(self,source_id):
        self.db.execute('UPDATE docs SET active=0 WHERE id=?',(source_id,));self.db.commit()
        self._invalidate(source_id)
    def delete(self,source_id):
        self.db.execute('DELETE FROM docs WHERE id=?',(source_id,));self.db.commit()
        self._invalidate(source_id)
    def update(self,document):
        prior=self.db.execute('SELECT MAX(version) FROM docs WHERE id=?',(document['id'],)).fetchone()[0]
        if prior is not None and document['version']<=prior:raise ValueError('version must increase')
        if not document['acl']:raise ValueError('explicit ACL required')
        with self.db:
            self.db.execute('UPDATE docs SET active=0 WHERE id=?',(document['id'],))
            self.db.execute('INSERT INTO docs VALUES(?,?,?,?,?,1)',(document['id'],document['version'],document['text'],digest(document['text']),json.dumps(document['acl'])))
        self._invalidate(document['id'])
    def support(self,question,principal,ticket):
        a=self.answer(question,principal,ticket)
        return {'status':'DRAFT_ONLY' if a['status']=='ANSWER' else 'ESCALATE','evidence':a,'sent':False,'send_capability':False}
