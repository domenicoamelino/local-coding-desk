import unittest,tempfile,time
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
import peers,coordination as co,traffic,peers_inference as pi

class Checks(unittest.TestCase):
 def setUp(self):
  self.w=co.Watch(Mock())
  self.s=NS(peers=NS(watch=self.w,role="developer"))
  self.p={"messages":[]}
  self.ids={};self.h=[];self.records={}
 def step(self,start):
  key=str(len(self.h))
  self.ids[key]="read"
  self.h.append(dict(role="tool",tool_call_id=key))
  self.records[key]=dict(status="completed",input=dict(path="a.css",offset=start,limit=50))
  return self.w.before("developer",self.p,self.h,self.ids,self.records)
 def test_overlap(self):
  for i in range(8):
   result=self.step(1110+i%3)
   if i==2:self.assertIn("Stop rereading",self.p["messages"][-1]["content"])
   if i==4:self.assertTrue(self.w.coach)
   if i<7:self.assertIsNone(result)
  self.assertIn("BLOCKED",result["message"]["content"])
 def test_paging(self):
  for i in range(10):self.assertIsNone(self.step(1+i*50))
  self.assertFalse(self.w.log.log.called)
 def test_budget(self):
  self.w.handoff("stuck","a");self.w.handoff("stuck","a")
  self.assertEqual(self.w.blocks,1)
  self.w.handoff("stuck","b")
  r=dict(tool_calls=[dict(function=dict(name="subagent"))])
  self.w.allow_delegation(r)
  self.assertNotIn("tool_calls",r)
  self.assertIn("owner input",r["content"])
 def test_consult(self):
  for i in range(5):self.step(1)
  with patch.object(pi,"stream",side_effect=[co.answer("Search for a symbol"),co.answer("OK")]) as stream:
   pi.infer(self.s,1,self.p)
   self.assertEqual(stream.call_count,2)
   self.assertIn("Search for a symbol",self.p["messages"][-1]["content"])
 def test_wait(self):
  self.s.peers.role="tech-lead"
  with patch.object(pi,"stream",side_effect=[co.answer("Waiting for Developer") for i in range(2)]) as stream:
   self.assertIn("Paused",pi.infer(self.s,1,self.p)["message"]["content"])
   self.assertEqual(stream.call_count,2)
 def test_paths(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve()
   co.guard_path(root,"assets/app.js")
   for k in ("../outside",".git/config","AGENTS.md","opencode.json","a.js:stream",".env","CON"):
    with self.assertRaises(ValueError):co.guard_path(root,k)
 def test_permissions(self):
  for folder in (True,False):
   a=peers.profile(1234,folder=folder)["agents"]
   self.assertIn(peers.rule('edit','*','allow' if folder else 'ask'),a['tech-lead']['permissions'])
   dev=a["developer"]["permissions"]
   self.assertIn(peers.rule("edit","*","allow" if folder else "ask"),dev)
   self.assertTrue(all(x["effect"]=="ask" for x in dev if x["action"]=="shell"))
 def test_startup(self):
  peer=peers.Peers(Path.cwd(),Mock(),False)
  for tool,role in [("edit","developer"),("subagent","tech-lead"),("glob","system")]:
   p=dict(messages=[dict(role="user",content="hello")],options={},tools=[dict(function=dict(name=tool))])
   peer.before(p,p)
   self.assertEqual(peer.role,role)
 def test_idle_approval(self):
  t=traffic.Traffic(Path.cwd(),self.w,True)
  with patch.object(traffic,"records",return_value=([("abc","parent",1,None,None)],[dict(sid="abc",role="Developer",tool="edit",status="pending",ts=1)])):
   t.update();self.assertIn("approval",t.data["status"])
   t.active=("developer",5,time.time()-100);t.update()
   self.assertIn("No recent output",t.data["status"])
   self.assertEqual(self.w.blocks,0)
