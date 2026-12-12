import unittest,json,tempfile
from pathlib import Path
from retrieval import Store
DATA=json.loads((Path(__file__).parent/'corpus.json').read_text())
class PersistenceContract(unittest.TestCase):
    def test_deleted_source_not_in_durable_or_temporary_index(self):
        path=Path(tempfile.gettempdir())/('D-kb-state-test-'+__import__('uuid').uuid4().hex+'.sqlite')
        if path.exists():path.unlink()
        try:
            with Store(DATA['documents'],str(path)) as s:
                self.assertTrue(s.search('refund','public'))
                s.delete('refund')
                self.assertFalse(s.db.execute("SELECT name FROM sqlite_temp_master WHERE name='allowed'").fetchall())
            with Store([],str(path)) as s:
                self.assertFalse(s.search('refund','public'))
        finally:
            if path.exists():path.unlink()

if __name__=='__main__':unittest.main(verbosity=2)
