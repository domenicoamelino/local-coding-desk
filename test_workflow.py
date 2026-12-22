import unittest,tempfile,time
from pathlib import Path
from unittest.mock import Mock,patch
import workflow as w,peers

class Monitor(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve()/'project';self.root.mkdir()
  self.ob=dict(sid='ses_012345678',user=1,text='Hello',idle=10,busy=9,outcome='failed',error='Read selected lines first',report='',active=False,extra=False,child=False)
  self.b=Mock(hold='',dead=False,generation={},status=dict(beat=time.time()))
  live=Mock(project=self.root,journal=Mock(last={},diffs={},rows=[]));live.journal.passed.return_value=False
  self.f=w.Workflow(live,self.b,1,'test')
  for key,val in [('observe',self.ob),('api','ses_fresh')]:
   ctx=patch.object(w,key,return_value=val);setattr(self,key,ctx.start());self.addCleanup(ctx.stop)
 def run_idle(self,**change):
  self.ob.update(change);self.f.tick();self.f.since=0;self.f.tick()
 def test_once(self):
  self.run_idle();self.run_idle();self.api.assert_called_once()
 def test_cancel(self):
  self.run_idle(outcome='interrupted');self.api.assert_not_called()
 def test_watchdog(self):
  self.f.interrupt=('12345678',1)
  self.run_idle(outcome='interrupted');self.api.assert_called_once()
 def test_block(self):
  self.run_idle(error='Permission denied stale patch');self.api.assert_not_called()
 def test_pause_resume(self):
  self.f.tick();self.b.hold='pause';self.f.tick();self.b.hold='';self.run_idle();self.api.assert_not_called()
 def test_pending(self):
  self.b.status['status']='Approval or tool pending';self.run_idle();self.api.assert_not_called()
 def test_busy(self):
  self.run_idle(active=True,child=True);self.api.assert_not_called()
 def test_idle(self):
  self.run_idle(outcome='succeeded',report='Waiting for Developer',error='');self.api.assert_called_once()
 def test_question(self):
  self.run_idle(outcome='succeeded',report='Which option?',error='')
  self.assertEqual(self.f.state['status'],'Needs input');self.api.assert_not_called()
 def test_budget(self):
  for i in range(1,5):self.run_idle(user=i,idle=10+i)
  self.assertEqual(self.api.call_count,2);self.assertEqual(self.f.state['status'],'Needs input')
 def test_uncertain(self):
  self.api.side_effect=TimeoutError()
  self.run_idle();self.run_idle();self.api.assert_called_once()
 def test_guide(self):
  self.run_idle(active=True)
  s=self.f.snapshot()
  self.assertTrue(self.f.command(dict(id=s['id'],rev=s['rev'],action='guide',note='Use original')))
  p=dict(messages=[]);self.f.inject(p);self.f.inject(p)
  self.assertEqual(len(p['messages']),1)
 def test_refresh(self):
  (self.root/'label.js').write_text('let x=1;')
  peer=Mock(root=self.root,can_refresh=True,role='developer')
  peer.path.return_value=self.root/'label.js'
  peer.watch.bridge=self.b;peer._after.side_effect=ValueError('Read selected lines first')
  fn=dict(name='patch_lines',arguments=dict(path='label.js',start=21))
  peers.Peers.after(peer,dict(tool_calls=[dict(function=fn)]))
  self.assertEqual(fn['name'],'read')
  self.assertEqual(fn['arguments']['offset'],11)
  self.assertEqual((self.root/'label.js').read_text(),'let x=1;')
 def test_fresh(self):
  self.run_idle(error='unknown')
  s=self.f.snapshot()
  self.assertTrue(self.f.command(dict(id=s['id'],rev=s['rev'],action='fresh')))
  self.assertEqual(self.api.call_count,2)
  self.assertFalse(self.f.charge('fresh'))
