from pathlib import Path
import http.client,json,os,socket,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'apps/server'),str(ROOT/'scripts')]
import desk_tail as tail,webdesk as web, syncfiles as sf,companion,engine
from email.message import Message


class TestTail(unittest.TestCase):
    def test_identity(self):
        headers=Message()
        cfg=dict(login='test@example.test',origin='https://demo.ts.net:8447')
        headers['Host']='localhost'
        headers['X-Forwarded-For']='100.85.1.1'
        self.assertIsNone(tail.peer(headers,cfg))
        headers['Tailscale-User-Login']=cfg['login']
        self.assertEqual(tail.peer(headers,cfg),'100.85.1.1')
        headers['Tailscale-User-Login']=cfg['login']
        self.assertIsNone(tail.peer(headers,cfg))

    def test_bad_endpoint(self):
        for url in ('http://demo.ts.net:8447','https://server.example:8447','https://demo.ts.net:8447/x'):
            with self.assertRaises(ValueError):companion.Client(Path('.'),url)

    @unittest.skipUnless(sys.platform.startswith('linux'),'Private Unix listener')
    def test_transport(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(web,'HOME',Path(tmp)/'web'),patch.object(engine,'ROOT',Path(tmp)):
            root=web.HOME
            root.mkdir(mode=0o700)
            device=sf.digest(b'fixture')
            sf.save(root/'devices'/device,{})
            url='https://desk.ts.net:8447'
            sf.save(root/'https.json',dict(device=device,login='owner',addresses=['100.85.1.1'],origin=url))
            srv=tail.start(root,web.Handler)
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)
            def call(path,body=None,token='',ip='100.85.1.1',origin=url,user='owner',agent='Windows NT'):
                conn=http.client.HTTPConnection('localhost',timeout=4)
                conn.sock=socket.socket(socket.AF_UNIX)
                conn.sock.connect(str(root/'desk.sock'))
                conn.request('POST' if body is not None else 'GET',path,json.dumps(body) if body is not None else None,
                    {'User-Agent':agent,'Origin':origin,'Content-Type':'application/json','Tailscale-User-Login':user,'X-Forwarded-For':ip,'X-Desk-Session':token})
                resp=conn.getresponse()
                data=resp.read()
                conn.close()
                return resp.status,json.loads(data)
            self.assertEqual(call('/state')[0],401)
            self.assertEqual(call('/tail-login',{},user='other')[0],403)
            self.assertEqual(call('/tail-login',{},origin='https://wrong')[0],403)
            self.assertEqual(call('/unlock',{})[0],403)
            mobile=call('/tail-login',{},agent='Safari iPhone')[1]['session']
            self.assertTrue(call('/state',token=mobile)[1]['viewOnly'])
            for path in ('/settings','/picture/foo','/DeskSetup.exe','/storage'):
                self.assertEqual(call(path,token=mobile)[0],403)
            for path in ('/new','/share','/edit-brief','/device','/pair-code','/lifecycle','/pick','/build'):
                self.assertEqual(call(path,{},mobile)[0],403)
            self.assertEqual(call('/logout',{},mobile)[0],200)
            key=call('/tail-login',{})[1]['session']
            self.assertEqual(call('/storage',token=key)[0],200)
            self.assertEqual(call('/storage',token=key,ip='100.85.1.2')[0],401)
            self.assertEqual(call('/device',dict(secret='bad',op='poll'))[0],403)
            self.assertEqual(call('/device',dict(secret='fixture',op='poll',label='pc'))[0],200)
            self.assertEqual(call('/logout',{},key)[0],200)
            self.assertEqual(call('/storage',token=key)[0],401)

            self.assertEqual(call('/DeskSetup.exe')[0],401)
            ip='100.85.1.3'
            token=call('/tail-login',{},ip=ip)[1]['session']
            self.assertEqual(call('/pair-code',{},token,ip)[0],200)
            secret='a'*64
            code=call('/pair-code',{},token,ip)[1]['code']
            req=dict(secret=secret,op='pair',code=code)
            self.assertEqual(call('/device',req,ip='100.85.1.4')[0],400)
            self.assertEqual(call('/device',req,ip=ip)[0],200)
            self.assertNotEqual(call('/device',req,ip=ip)[0],200)
            self.assertEqual(call('/pair-code',{},token,ip)[0],409)
            poll=dict(secret=secret,op='poll',label='pc')
            self.assertEqual(call('/device',poll,ip=ip)[0],200)
            self.assertEqual(call('/device',poll)[0],403)
            ip='100.85.1.5'
            token=call('/tail-login',{},ip=ip)[1]['session']
            req.update(code=call('/pair-code',{},token,ip)[1]['code'],secret='b'*64)
            call('/logout',{},token,ip)
            self.assertEqual(call('/device',req,ip=ip)[0],400)

    def test_limit_and_admission(self):
        from unittest.mock import MagicMock
        import engine_gateway as gw
        h=MagicMock()
        h.path='/v1/chat/completions'
        h.headers={'Content-Length':'2'}
        h.rfile.read.return_value=b'{}'
        h.server.count=60
        with patch.object(gw,'residents',return_value=[]),patch.object(gw,'available',return_value=20000),patch.object(gw,'endpoint',return_value=11434),patch.object(gw,'payload',return_value={'messages':[]}),patch.object(gw,'admission',side_effect=[None,'busy']),patch.object(gw.http.client,'HTTPConnection') as conn:
            response=conn.return_value.getresponse.return_value
            response.status=200
            response.read1.return_value=b''
            gw.Handler.do_POST(h)
            h.send_response.assert_called_once_with(200)
            gw.Handler.do_POST(h)
            h.send_error.assert_called_once_with(409,'busy')
            self.assertEqual(h.server.count,62)
            self.assertEqual(conn.return_value.request.call_count,1)

    def test_repeated_tools(self):
        import traffic
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state={'status':'completed','input':{'filePath':'sample'}}
            row=dict(type='tool_use',part=dict(tool='read',state=state))
            log=root/'developer.log'
            log.write_text((json.dumps(row)+chr(10))*5)
            monitor={}
            traffic.console(root,monitor)
            self.assertEqual(monitor['repeats'],5)
            row['part']['tool']='edit'
            with log.open('a') as out:out.write(json.dumps(row))
            traffic.console(root,monitor)
            self.assertEqual(monitor['repeats'],0)
