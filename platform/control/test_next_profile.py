from unittest.mock import patch,Mock
from pathlib import Path
import tempfile,json,next_profile as nx,smart_bridge as bridge,conversation as c,architect,portal
def reject(fn):
 try:fn()
 except (ValueError,OSError):return
 raise AssertionError('Expected refusal')
p=dict(dependencies={'next':'^14.2.5','react':'18.3.1','react-dom':'18.3.1'},scripts=dict(build='next build',start='next start'))
def data(v):return json.dumps(v).encode()
assert nx.manifest(data(p))==p
for bad in ['git+ssh://server','file:abc','https://server','npm:abc@1']:
 reject(lambda:nx.manifest(data(dict(p,dependencies=dict(p['dependencies'],x=bad)))))
reject(lambda:nx.manifest(data(dict(p,scripts=dict(build='do something else')))))
entry=dict(version='14.2.35',resolved='https://registry.npmjs.org/next/-/next-14.2.35.tgz',integrity='sha512-YWJj')
lock=dict(lockfileVersion=3,packages={'':p,'node_modules/next':entry})
assert nx.verifylock(p,data(lock))=='14.2.35'
reject(lambda:nx.verifylock(dict(p,dependencies={}),data(lock)))
for bad in [dict(resolved='http://elsewhere'),dict(link=True),dict(integrity='')]:
 reject(lambda:nx.verifylock(p,data(dict(lock,packages={'':p,'node_modules/next':dict(entry,**bad)}))))
assert bridge.parse('environment')[0]=='profile'
assert bridge.parse('start next preview')[1]['operation']=='next-preview'
assert bridge.parse('start preview')[1]['operation']=='preview'
assert architect.safe('content/story.mdx')
assert nx.serve('demo','/api',b'x')[0]==405
assert nx.serve('demo','/../etc',None)[0]==404
with tempfile.TemporaryDirectory() as d,patch.object(nx.rt,'task',return_value=Path(d)),patch.object(nx.rt,'space',return_value=Path(d)),patch.object(c,'task',return_value=Path(d)),patch.object(c,'active',return_value='demo'),patch.object(c,'audit'),patch.object(c,'fingerprint',return_value='first') as fp,patch.object(nx,'execute') as run:
 w=Path(d);(w/'package.json').write_bytes(data(p));(w/'.env').write_text('private')
 reject(lambda:nx.proposal('demo','next-install'))
 reject(lambda:nx.proposal('demo','next-preview'))
 assert 'missing' in nx.describe('demo')
 assert nx.route('demo','packages')=='next-install' and nx.route('demo','preview')=='next-preview'
 assert nx.route('demo','stop')=='stop'
 assert nx.route('demo','db')=='db'
 with tempfile.TemporaryDirectory() as t:
  nx.snapshot('demo',Path(t));assert not (Path(t)/'.env').exists()
  (w/'link').symlink_to(w/'.env')
  with tempfile.TemporaryDirectory() as t2:reject(lambda:nx.snapshot('demo',Path(t2)))
  (w/'link').unlink()
 h=Mock();h.path='/action/'+c.propose('demo',dict(tool='environment',args={'operation':'next-resolve'})).split(c.target)[1].split(')')[0]
 from urllib.parse import urlencode
 fp.return_value='changed'
 c.action(h,urlencode(dict(csrf=c.csrf,phrase='APPROVE',decision='confirm')).encode())
 assert c.requests[h.path[8:]]['state']=='Blocked or failed'
 c.action(h,urlencode(dict(csrf=c.csrf,phrase='APPROVE',decision='confirm')).encode())
 assert h.reply.call_args.args[0]==409
 run.assert_not_called()
print('PASS profile detection, unsafe dependencies, lock drift, hidden files, links, approval binding, replay, read-only preview')
