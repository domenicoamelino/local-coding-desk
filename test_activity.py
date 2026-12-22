import json, tempfile, threading, unittest, http.client, http.server
from pathlib import Path
from unittest.mock import patch
import desk, gemma_context, activity

def history(outcomes):
    messages=[dict(role='user',content='private prompt')]
    for i,content in enumerate(outcomes):
        fn=dict(name='edit',arguments=json.dumps({'path':'private.py','newString':'sensitive'}))
        messages.extend([dict(role='assistant',tool_calls=[dict(id=str(i),function=fn)]),dict(role='tool',tool_call_id=str(i),content=content)])
    return messages

class Guards(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),desk.Quiet)
        self.server=server
        server.activity=activity.Activity(Path(temp.name),'Review',Path(temp.name))
        server.gate=threading.Lock()
        threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.02},daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
    def send(self,messages):
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=4)
        try:
            conn.request('POST','/v1/chat/completions',json.dumps(dict(model=desk.model,messages=messages)))
            res=conn.getresponse()
            res.read()
            return res.status
        finally:conn.close()
    def test_capacity(self):
        for mode in ['Review','Sandbox','Direct']:
            config=desk.profile(1,mode)
            self.assertEqual(config['providers']['local']['models'][desk.model]['limit'],dict(context=262144,output=8192))
        self.assertEqual(gemma_context.request(dict(messages=history([])))['options'],dict(num_ctx=262144,num_predict=8192))
    def test_productive(self):
        def fake(handler,data,port):
            handler.server.activity.complete({'total_tokens':33},'stop',[])
            handler.send_response(204)
            handler.end_headers()
        with patch.object(gemma_context,'respond',fake):
            for i in range(125):self.assertEqual(self.send(history(['successful'])),204)
        self.assertEqual(self.server.calls,125)
        data=self.server.activity.path.read_text()
        self.assertNotIn('private',data)
        self.assertNotIn('sensitive',data)
        self.assertEqual(sum(json.loads(line)['event']=='response' for line in data.splitlines()),125)
    def test_failures(self):
        msg=history(['Error: oldString not found']*3)
        with patch.object(gemma_context,'respond') as send:
            self.assertEqual(self.send(msg),400)
            send.assert_not_called()
        self.assertEqual(activity.last_failures(msg+[dict(role='user',content='try another approach')]),0)
        self.assertEqual(activity.last_failures(history(['Error','Error','successful','Error'])),1)
        msg[-2]['tool_calls'][0]['function']['arguments']='{}'
        self.assertEqual(activity.last_failures(msg),1)
    def test_replayed_results(self):
        monitor=self.server.activity
        for _ in range(3):monitor.observe(history(['Success','Error: missing file']))
        rows=[json.loads(line) for line in monitor.path.read_text().splitlines() if json.loads(line)['event']=='tool_result']
        self.assertEqual([r['status'] for r in rows],['returned','failure detected'])
        self.assertNotIn('private.py',monitor.path.read_text())
    def test_provider_errors(self):
        with patch.object(gemma_context,'respond',side_effect=TimeoutError):
            self.assertEqual([self.send(history([])) for _ in range(3)],[503,503,400])
if __name__=='__main__':unittest.main()
