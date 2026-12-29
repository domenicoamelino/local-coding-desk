import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps/server'))
import traffic

class Costs(unittest.TestCase):
    def test_usage(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'events.jsonl'
            def read():
                st=p.stat()
                return traffic.local_usage(p,st.st_mtime_ns,st.st_size)
            p.write_text(json.dumps(dict(stage='inference'))+'\n')
            self.assertEqual(read()['calls'],0)
            with p.open('a') as out:
                print(json.dumps(dict(stage='model_reply',usage=dict(prompt_tokens=5,completion_tokens=9))),file=out)
                print(json.dumps(dict(stage='model_reply',usage={})),file=out)
            self.assertEqual(read(),dict(calls=2,input=5,output=9,missing=1))
