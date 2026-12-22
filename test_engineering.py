from unittest import TestCase
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile,engineering as en,peers,coordination,json,traffic
class TestEngineering(TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve()/'project';self.root.mkdir()
  self.file=self.root/'a.txt';self.file.write_bytes(b'First\r\nOld\r\nLast\r\n')
  p=self.p=peers.Peers(self.root,Mock(),False)
  p.journal=en.Journal(self.root);p.journal.checks=['node --check *']
  p.role='tech-lead';p.ranges={self.file:{1,2,3}};p.snap={self.file:self.file.read_bytes()}
 def call(self,name,**a):
  f=dict(name=name,arguments=dict(path='a.txt',**a));self.p.after(dict(tool_calls=[dict(function=f)]))
  self.assertEqual(f['name'],'edit')
  return f['arguments']
 def test_insert(self):
  for key,expected in [('insert_before','A\r\nOld'),('insert_after','Old\r\nA')]:
   self.assertIn(expected,self.call(key,line=2,text='A')['newString'])
 def test_patch(self):
  self.assertIn('New',self.call('apply_patch',diff='@@ -2 +2 @@\n-Old\n+New')['newString'])
  for diff in ['@@ -2 +2 @@\n-mismatch\n+New','@@ -2,5 +2 @@\n-Old\n+New','oops']:
   with self.assertRaises(ValueError):self.call('apply_patch',diff=diff)
 def test_controlled(self):
  a=self.call('shell_edit',start=2,end=2,replacement='New & echo abc')
  self.assertIn('New & echo abc',a['newString'])
  self.assertEqual(self.file.read_bytes(),self.p.snap[self.file])
 def test_restore(self):
  self.file.write_bytes(b'Edited\n');self.p.journal.refresh()
  self.p.snap[self.file]=self.file.read_bytes()
  self.assertIn('Old',self.call('restore_checkpoint')['newString'])
  self.p.journal.folder=True
  with self.assertRaises(ValueError):self.call('restore_checkpoint')
 def test_hash_stale(self):
  self.file.write_bytes(b'Other\n')
  with self.assertRaises(ValueError):self.call('insert_before',line=2,text='extra')
 def test_unseen(self):
  self.p.ranges[self.file]={1}
  with self.assertRaises(ValueError):self.call('insert_after',line=2,text='extra')
 def test_mismatch(self):
  self.p.role='developer'
  msg=dict(tool_calls=[dict(function=dict(name='edit',arguments=dict(path='a.txt',oldString='Old!',newString='New')))])
  self.assertIn('2: Old',en.fault(self.p,msg))
  self.assertIn('Old!',str(self.p.journal.report()))
 def test_claim(self):
  for s in ['I am running a shell command','Waiting for shell command result','I have edited the file','Tests passed','The task is complete']:
   self.assertTrue(en.fault(self.p,dict(content=s)),s)
 def test_approval(self):
  for command in ['node --check a.js && dir','node --check ../outside.js','node --check /app.js','git push','node script.js']:
   self.assertIn('Rejected',en.fault(self.p,dict(tool_calls=[dict(function=dict(name='shell',arguments=dict(command=command)))])))
 def test_reverification(self):
  self.p.journal.rows=[dict(tool='shell',exit=0,status='completed')]
  self.assertTrue(self.p.journal.passed())
  self.p.journal.rows.append(dict(tool='edit',status='completed'))
  self.assertFalse(self.p.journal.passed())
 def test_report(self):
  self.file.write_text('Different')
  self.p.journal.refresh()
  self.assertIn('+Different',self.p.journal.inspect('changes')['a.txt'])
  self.assertNotIn('engineering',[p.name for p in self.root.iterdir()])
 def test_role(self):
  p=dict(messages=[dict(role='user',content='review')],options={},tools=[dict(function=dict(name=n)) for n in ('edit','subagent')])
  self.p.before(p,p)
  self.assertEqual(self.p.role,'tech-lead')

