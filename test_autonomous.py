from unittest import TestCase
from unittest.mock import patch,Mock
import autonomous as auto,desk,peers,engineering,shutil,tempfile,io,contextlib,os
from pathlib import Path
class SessionTests(TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve()/'project';(self.root/'tools').mkdir(parents=True)
  self.script=self.root/'tools/check.mjs';self.script.write_text('import {readFileSync} from "node:fs"; console.log(readFileSync("demo.js","utf8"));')
  self.file=self.root/'demo.js';self.file.write_text('console.log(123)')
  self.node=shutil.which('node.exe')
  self.g=self.make()
 def make(self,answer='ALLOW 1 2'):
  g=auto.Grants(self.root,self.node,{p.relative_to(self.root):p.read_bytes() for p in (self.script,self.file)})
  with contextlib.redirect_stdout(io.StringIO()):g.approve(lambda _:answer)
  return g
 def test_session(self):
  self.assertFalse(self.make('').selected)
  self.assertFalse(self.make('ALLOW 1 999').selected)
  self.assertFalse(self.make('yes').selected)
  self.assertNotIn(auto.TEST,self.make('ALLOW 2').selected)
  with self.assertRaises(ValueError):peers.session(self.root.parent,folder=True,grants=self.g)
 def test_changed(self):
  original=self.script.read_bytes()
  self.script.write_text('throw Error("unreviewed")')
  with patch.object(auto.subprocess,'run') as r:
   with self.assertRaises(ValueError):self.g.execute(auto.TEST)
   self.script.write_bytes(original)
   with self.assertRaises(ValueError):self.g.execute(auto.TEST)
   r.assert_not_called()
  self.assertIn(auto.TEST,self.g.revoked)
 def test_runtime(self):
  self.g.pin='different'
  with self.assertRaises(ValueError):self.g.execute(auto.TEST)
  self.assertFalse(self.g.selected)
 def test_dependency(self):
  (self.root/'tools/helper.mjs').write_text('console.log("unexpected")')
  self.script.write_text('import "./helper.mjs"')
  g=self.make()
  code,out=g.execute(auto.TEST)
  self.assertNotEqual(code,0)
  self.assertIn(auto.TEST,g.revoked)
 def test_approval_scope(self):
  for cmd in ['node tools/check.mjs && whoami','node --check ../outside.js','node --check demo.js --help','npm test','git push','node tools/check.mjs ']:
   with self.assertRaises(ValueError):self.g.execute(cmd)
  for role in peers.profile(1,folder=True)['agents'].values():
   self.assertTrue(all(r['effect']=='ask' for r in role['permissions'] if r['action']=='shell'))
 def test_syntax(self):
  self.file.write_text('throw Error("never run")')
  self.assertEqual(self.g.execute('node --check demo.js')[0],0)
  self.file.write_text('function ()')
  self.assertNotEqual(self.g.execute('node --check demo.js')[0],0)
 def test_env(self):
  with patch.dict(os.environ,{'NODE_OPTIONS':'--require=nonexistent','OPENCODE_SERVER_PASSWORD':'private'}):
   self.assertEqual(self.g.execute(auto.TEST)[0],0)
 def test_link(self):
  self.script.unlink()
  os.link(self.file,self.script)
  self.g.refresh()
  self.assertIn(auto.TEST,self.g.revoked)
 def test_mixed_calls(self):
  p=Mock(role='tech-lead');p.journal.grants=self.g
  c={'function':{'name':'shell','arguments':{'command':auto.TEST}}}
  self.assertIsNone(auto.handle(p,{'tool_calls':[c,c]}))
 def test_readonly(self):
  self.script.write_text('import {writeFileSync} from "node:fs";writeFileSync("demo.js","unexpected")')
  self.assertNotEqual(self.make().execute(auto.TEST)[0],0)
  self.assertEqual(self.file.read_text(),'console.log(123)')

