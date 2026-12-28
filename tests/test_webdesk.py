from pathlib import Path
import tempfile
import threading
import http.client
import json
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import webdesk as w
import web_account as a


class Desk(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=patch.object(w,'HOME',Path(tmp.name))
        home.start()
        self.addCleanup(home.stop)

    def test_device(self):
        self.assertIsNone(a.parse('https://bad.example/codex/device ABCD-EFGH'))
        self.assertEqual(a.parse('https://auth.openai.com/codex/device ABCD-EFGH')['code'],'ABCD-EFGH')

    def test_container(self):
        with patch.object(a,'AUTH',w.HOME/'private'),patch.object(a.os,'getuid',return_value=1000,create=True),patch.object(a.os,'getgid',return_value=1000,create=True):
            cmd=a.box('auth','list',network=False)
            self.assertIn('none',cmd)
            self.assertIn('--read-only',cmd)
            self.assertEqual(cmd.count('--mount'),1)
            self.assertNotIn('/project',str(cmd))

    def test_decision(self):
        msg={'decision':'plan','message':'Add button'}
        raw=json.dumps({'type':'text','part':{'text':json.dumps(msg)}})
        self.assertEqual(a.parse_result(raw,'plan')[0],msg)
        with self.assertRaises(ValueError):a.parse_result(raw,'review')
        with self.assertRaises(ValueError):a.parse_result('{"type":"tool_use"}','plan')
        with self.assertRaises(ValueError):a.ask('x','other-provider','plan')

    def test_access(self):
        server=w.http.server.ThreadingHTTPServer(('127.0.0.1',0),w.Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True)
        t.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        def request(path,data=None,cookie='',host=w.HOST,origin='http://'+w.HOST):
            conn=http.client.HTTPConnection(*server.server_address,timeout=4)
            conn.request('POST' if data else 'GET',path,json.dumps(data) if data else None,
                         {'User-Agent':'Windows NT','Host':host,'Origin':origin,'Content-Type':'application/json','Cookie':cookie})
            r=conn.getresponse()
            r.read()
            conn.close()
            return r
        self.assertEqual(request('/state').status,401)
        self.assertEqual(request('/connect',{} or {'x':1}).status,401)
        self.assertEqual(request('/',host='example.com').status,403)
        self.assertEqual(request('/unlock',{'ticket':'bad'},origin='https://invalid').status,403)
        with patch('builtins.print') as pr:w.issue()
        body={'ticket':pr.call_args.args[0]}
        r=request('/unlock',body)
        self.assertEqual(r.status,200)
        cookie=r.getheader('Set-Cookie').split(';')[0]
        self.assertEqual(request('/unlock',body).status,400)
        with patch.object(w,'overview',return_value={}):
            self.assertEqual(request('/state',cookie=cookie).status,200)
        self.assertEqual(request('/logout',{'lock':1},cookie).status,200)
        self.assertEqual(request('/state',cookie=cookie).status,401)

    def test_invalid_flow(self):
        with self.assertRaises(ValueError):w.action('/build',dict(id='../private'))

    def test_project_consent(self):
        with patch.object(w,'catalog',return_value={'sample':dict(starter=True,revision='a')}),patch.object(w.e,'command') as cmd:
            for label,confirm in [('second',False),('../escape',True),('sample',True)]:
                with self.assertRaises(ValueError):
                    w.action('/create',dict(project='sample',label=label,revision='a',confirm=confirm))
            cmd.assert_not_called()

    def test_build_gate(self):
        key='abcdef123456'
        (w.HOME/'flows').mkdir()
        (w.HOME/'flows'/key).touch()
        with patch.object(w.e,'read',return_value=dict(digest='ok')),patch.object(w,'details',return_value=dict(
             phase='owner_approval',approved=False,job='test',trusted=False)),patch.object(w,'call') as call:
            for body in [dict(digest='wrong'),dict(digest='ok'),dict(digest='ok',images=True,container=True)]:
                with self.assertRaises(ValueError):w.action('/build',dict(id=key,**body))
            call.assert_not_called()


if __name__=='__main__':unittest.main()
