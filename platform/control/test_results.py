from unittest.mock import patch
import team,smart_bridge as b,tempfile,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d,patch.object(team,'root',Path(d)),patch.object(b.c,'active',return_value='demo'),patch.object(b.c,'propose',side_effect=AssertionError):
 assert 'No team runs' in b.respond('results')
 for i,s in enumerate(['demo','unrelated']):
  k=str(i)*20
  (Path(d)/(k+'.json')).write_text(json.dumps(dict(id=k,project=s,start=1,end=23,state='needs-input',title='private',steps=[dict(name='Tester',state='needs-input',output='secret')])))
 out=b.respond('results')
 assert '0'*20 in out and '1'*20 not in out and 'private' not in out and 'secret' not in out and 'Question inbox' in out
print('PASS read-only results, private fields omitted, active project isolation')
