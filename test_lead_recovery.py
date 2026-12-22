import unittest,time,json,threading,http.server
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import coordination,peers_supervisor as sup,peers_inference as pi

class LeadTests(unittest.TestCase):
 def setUp(self):
  self.w=coordination.Watch(Mock())
  self.b=Mock(hold='',dead=False,lock=threading.RLock())
  self.w.bridge=self.b
  self.server=NS(peers=NS(watch=self.w,role='tech-lead'))
  self.p={'messages':[dict(role='user',content='scope'),dict(role='tool',tool_name='read',content='x'*12000)]+[dict(role='tool',tool_name='edit',content='completed')]*3}
 def test_settings(self):
  cfg=self.w.limits
  for s in range(195):
   self.assertEqual(sup.decide('tech-lead',s,720,False,cfg,True),'Waiting for first token')
  self.assertEqual(sup.decide('tech-lead',330,720,False,cfg,True),'Stalled generation')
  self.assertEqual(sup.decide('tech-lead',2,720,False,cfg),'Progress review')
  self.assertEqual(sup.decide('tech-lead',500,720,True,cfg,True),'Approval or tool pending')
 def test_paused(self):
  self.b.hold='stop'
  with patch.object(pi,'stream') as f:
   with self.assertRaises(ValueError):pi.lead_turn(self.server,0,self.p)
   f.assert_not_called()
 def test_failure_budget(self):
  with patch.object(pi,'stream',side_effect=TimeoutError) as f:
   with self.assertRaises(TimeoutError):pi.lead_turn(self.server,0,self.p)
   self.assertEqual(f.call_count,2);self.assertEqual(self.b.hold,'pause')
 def test_guard(self):
  with patch.object(pi,'stream',side_effect=ValueError) as f:
   with self.assertRaises(ValueError):pi.lead_turn(self.server,0,self.p)
   self.assertEqual(f.call_count,1)
 def test_interrupted_stream(self):
  self.network(True)
 def test_network(self):
  self.network(False)
 def network(self,partial):
  calls=[]
  class Handler(http.server.BaseHTTPRequestHandler):
   def log_message(self,*a):pass
   def do_POST(self):
    calls.append(json.loads(self.rfile.read(int(self.headers['content-length']))))
    if len(calls)==1:
     if partial:
      self.send_response(200);self.end_headers()
      self.wfile.write(json.dumps(dict(done=False,message=dict(content='',tool_calls=[dict(function=dict(name='edit'))]))).encode()+bytes([10]))
     time.sleep(.6);return
    self.send_response(200);self.end_headers()
    self.wfile.write(json.dumps(coordination.answer('resumed')).encode()+b'\n')
  self.w.limits.update(first_token_seconds=.3,stall_seconds=.2)
  with http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as h,patch.object(pi.gc,'ensure_model'),patch.object(pi.gc,'model_state',return_value=dict(digest='pinned')):
   threading.Thread(target=h.serve_forever,daemon=True).start()
   try:out=pi.lead_turn(self.server,h.server_port,self.p)
   finally:h.shutdown()
  self.assertEqual(out['message']['content'],'resumed')
  self.assertFalse(out['message'].get('tool_calls'))
  self.assertEqual(len(calls),2)
  self.assertEqual(calls[1]['messages'][0],self.p['messages'][0])
  self.assertEqual(calls[1]['messages'][2:-1],self.p['messages'][2:])
  self.assertLess(len(calls[1]['messages'][1]['content']),1000)
  self.assertEqual(len(self.p['messages'][1]['content']),12000)

