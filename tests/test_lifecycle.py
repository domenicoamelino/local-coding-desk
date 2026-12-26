import sys,threading,unittest,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps/server'))
import lifecycle as lc,engine as e,workspace as ws,traffic

class Controls(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve()
        p=patch.object(e,'ROOT',root)
        p.start()
        self.addCleanup(p.stop)
        self.name=n='a'*12
        self.sid=s='b'*12
        self.job=j=e.locate('c'*12)
        self.home=h=root/'expert'/n
        src=ws.meta(s).parent/'source'
        for path in (root/'web/flows',h,src,j/'project'):path.mkdir(parents=True)
        (root/'web/flows'/n).touch()
        (src/'app.js').write_text('before')
        (j/'project/app.js').write_text('after')
        ws.update(dict(sid=s,device='pc',label='Test',machine='test',flow=n,base=e.inventory(src)),status='working')
        self.item=dict(phase='owner_approval',approved=True,job=j.name,runs=[j.name],sid=s,goal='Change',model='test',project='Test')
        e.save(h/'state.json',dict(repo=str(src),runs=[j.name],spec={}))
        e.save(h/'web.json',{})
        meta=dict(id=j.name,repository=str(src),files=e.inventory(src),plan=dict(edit=['app.js']))
        e.save(j/'proposal.json',meta)
        e.save(j/'approval.json',dict(digest=e.fingerprint(meta)))
        self.create=Mock(return_value={'id':'new'})
    def read(self,h):
        i=dict(self.item)
        if (self.job/'report.json').exists():i['report']=e.read(self.job/'report.json')
        return dict(i,lifecycle=lc.describe(h,i))
    def act(self,op,**kw):
        b=dict(id=self.name,op=op,confirm=True,proof=self.read(self.home)['lifecycle']['proof'])
        b.update(kw)
        return lc.handle('pc',b,threading.Lock(),self.read,self.create)
    def stop(self):
        with patch.object(e,'command',side_effect=[b'active',b'',b'inactive']) as cmd,patch.object(e,'cleanup') as cleanup:
            self.act('stop')
            self.assertEqual(cmd.call_args_list[1].args,('systemctl','--user','stop','lcd2-'+self.job.name+'.service'))
            cleanup.assert_called_once_with(self.job)
    def test_scoped_stop(self):
        for op in ('delete','resume','latest','original'):
            with self.assertRaises(ValueError):self.act(op)
        with self.assertRaises(ValueError):self.act('stop',proof='stale')
        self.stop()
        self.assertEqual(self.read(self.home)['lifecycle']['state'],'frozen')
        with self.assertRaises(ValueError):lc.check(self.home)
    def test_restart(self):
        self.stop()
        for op,value in [('original','before'),('latest','after'),('resume','after')]:
            self.act(op)
            payload=self.create.call_args.args[1]
            copy=ws.meta(payload['sid'])
            self.assertEqual((copy.parent/'source/app.js').read_text(),value)
            self.assertEqual(e.read(copy)['origin_base'],ws.selected('pc',self.sid)['base'])
            self.assertEqual(payload['parent'],self.name)
            self.assertNotIn('consent',payload)
            self.assertEqual((self.job/'project/app.js').read_text(),'after')
    def test_confirm_delete(self):
        self.stop()
        with self.assertRaises(ValueError):self.act('delete',typed='no')
        self.act('delete',typed=self.name)
        self.assertFalse(self.job.exists())
        self.assertFalse(self.home.exists())
        self.assertEqual(ws.selected('pc',self.sid)['status'],'linked')
    def test_scope_and_transfer(self):
        self.stop()
        (self.job/'project/other.js').write_text('no')
        with self.assertRaises(ValueError):self.act('latest')
        ws.update(ws.selected('pc',self.sid),step=dict(state='pending'))
        with self.assertRaises(ValueError):self.act('delete',typed=self.name)
    def test_waiting(self):
        self.item.update(approved=False)
        self.act('stop')
        self.act('resume')
        lc.check(self.home)
        self.create.assert_not_called()
    def test_expert(self):
        with traffic.working(self.name,'ChatGPT'):
            self.assertEqual(self.read(self.home)['lifecycle']['actor'],'ChatGPT')
            self.assertEqual(traffic.local.flow,self.name)
        self.assertIsNone(traffic.local.flow)
