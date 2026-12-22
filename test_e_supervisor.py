import tempfile,unittest
from unittest.mock import Mock
from pathlib import Path
import coordination as co,peers_supervisor as sup
class TestSupervisor(unittest.TestCase):
 def setUp(self):
  self.w=co.Watch(Mock())
  self.cfg=self.w.limits
 def test_timer(self):
  for quiet,expected in [(30,'Monitoring'),(90,'Quiet generation'),(180,'Stalled generation')]:
   self.assertEqual(sup.decide('developer',quiet,0,False,self.cfg),expected)
 def test_approval(self):
  self.assertEqual(sup.decide('developer',600,700,True,self.cfg),'Approval or tool pending')
 def test_progress(self):
  self.assertEqual(sup.decide('tech-lead',5,610,False,self.cfg),'Progress review')
 def test_idle(self):
  self.assertEqual(sup.decide('',500,0,False,self.cfg),'Monitoring')
 def test_busy(self):
  self.assertEqual(len(sup.busy([('lead',None,5,6,''),('dev','lead',7,None,'')])),1)
 def test_replan(self):
  def assign(content):
   r=dict(tool_calls=[dict(function=dict(name='subagent',arguments={'prompt':content}))])
   self.w.allow_delegation(r)
   return 'tool_calls' in r
  self.assertTrue(assign('Update example file'))
  self.w.handoff('blocked','id')
  self.assertFalse(assign('UPDATE example file!'))
  self.assertTrue(assign('Verify the greeting before changing the documentation'))
 def test_hash(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/'file.txt';p.write_text('foo')
   (root/'.env').write_text('private')
   cache={};base=sup.fingerprint(root,cache)
   self.assertEqual(list(base),['file.txt'])
   p.write_text('longer')
   self.assertNotEqual(base,sup.fingerprint(root,cache))
   p.write_text('foo')
   self.assertEqual(base,sup.fingerprint(root,cache))
 def test_invalid_id(self):
  with self.assertRaises(ValueError):sup.interrupt(1,'','../another')

