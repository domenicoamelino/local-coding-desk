from pathlib import Path
import tempfile,sys,unittest,json
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'apps/server'),str(ROOT/'scripts')]
import engine as e, syncfiles as sf, workspace as ws, companion, webdesk as w, controller as c


class Laptop(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name).resolve()
        self.pc=self.d/'folder'
        self.pc.mkdir()
        for module,attr,val in [(e,'ROOT',self.d/'server'),(w,'HOME',self.d/'server/web')]:
            p=patch.object(module,attr,val)
            p.start()
            self.addCleanup(p.stop)
        self.client=companion.Client(self.d/'state')
        self.key=self.client.device
        sf.save(w.HOME/'devices'/self.key,{})
        self.client.send=lambda op,**kw:ws.device(dict(op=op,secret=self.client.secret,**kw))
        self.client.tick()
        self.before={'index.html':b'hello','assets/app.js':b'initial','old.css':b'old'}
        self.after={'index.html':b'new','assets/app.js':b'updated','new.css':b'new'}
        self.arc=self.d/'archive'

    def test_waiting_heartbeat(self):
        import time,threading
        seen=threading.Event()
        send=self.client.send
        pulses=[]
        def record(op,**kw):
            self.assertEqual(op,'heartbeat')
            result=send(op,**kw)
            pulses.append(kw['pending'])
            if len(pulses)>=3:seen.set()
            return result
        self.client.send=record
        d=ws.devices[self.key]
        d['seen']=time.time()-30
        d['show']='test'
        with self.client.waiting('refresh',.03):
            self.assertTrue(seen.wait(3))
            state=ws.summary(self.key)
            self.assertTrue(state['online'])
            self.assertEqual(state['approval'],'refresh')
            self.assertIsNone(ws.summary('other')['approval'])
            with self.assertRaises(ValueError):ws.pick(self.key)
            self.assertEqual(d['show'],'test')
        self.assertIsNone(ws.summary(self.key)['approval'])
        self.assertEqual(pulses[-1],'')
        self.assertEqual(ws.records(),[])

    def test_waiting_expiry(self):
        import time
        with self.assertRaises(ValueError):self.client.send('heartbeat',pending='approve')
        for kind in ('pick','refresh','replace'):
            self.client.send('heartbeat',pending=kind)
            self.assertEqual(ws.summary(self.key)['approval'],kind)
            ws.devices[self.key].update(pulse=time.time()-21,seen=time.time()-21)
            self.assertIsNone(ws.summary(self.key)['approval'])
            self.assertFalse(ws.summary(self.key)['online'])

    def seed(self):
        for n,b in self.before.items():sf.atomic(self.pc/n,b)
        return self.client.stage(self.pc,self.before)

    def setup_step(self,jid='a'*12,auto=True,files=None):
        if not hasattr(self,'sid'):
            self.sid=self.seed()
            self.h=e.ROOT/'expert'/('e'*12)
            self.pair=lambda:ws.selected(self.key,self.sid)
            ws.update(self.pair(),flow=self.h.name,status='working')
            self.grants={}
            self.runs=[]
            self.enterContext(patch('administration.require'))
        self.runs.append(jid)
        files=files or self.after
        j=e.locate(jid)
        for n,b in files.items():sf.atomic(j/'project'/n,b)
        plan=dict(snapshot=self.sid,files=list(self.before),edit=['index.html','assets/app.js'],create=['new.css'],remove=['old.css'])
        m=dict(plan=plan,id=jid,created=123,files=sf.manifest(self.before),repository=str(ws.meta(self.sid).parent/'source'),revision='rev')
        self.digest=e.fingerprint(m)
        for name,obj in [('proposal',m),('approval',dict(digest=self.digest)),('developed',sf.manifest(files))]:
            sf.save(j/(name+'.json'),obj)
        if auto:self.grants[jid]=self.digest
        sf.save(self.h/'web.json',dict(sid=self.sid,step_grants=self.grants))
        self.flow=dict(runs=self.runs,digest=self.digest,phase='owner_approval',revision='rev')
        sf.save(self.h/'state.json',self.flow)
        return j

    def test_checkpoints(self):
        j=self.setup_step()
        sf.atomic(self.pc/'.git/HEAD',b'keep')
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.after)
        self.assertEqual(self.pair()['status'],'working')
        self.assertEqual(self.pair()['step']['deleted'],['old.css'])
        self.assertEqual((self.pc/'.git/HEAD').read_bytes(),b'keep')
        second=dict(self.after,**{'assets/app.js':b'fixed'})
        j2=self.setup_step('b'*12,files=second)
        self.client.tick()
        arc=self.client.home/'backups'/self.sid
        self.assertEqual((arc/j.name/'original/assets/app.js').read_bytes(),b'initial')
        self.assertEqual((arc/j2.name/'original/assets/app.js').read_bytes(),b'updated')
        self.assertEqual(sf.scan(self.pc)[0],second)
        ws.finish(self.h,dict(self.flow,phase='owner_review'))
        self.assertEqual(self.pair()['status'],'synced')

    def recovery(self,op):
        t=ws.transfer(self.pair())
        ws.manage(self.key,dict(op=op,sid=self.sid,proof=t['proof'],confirm=True))

    def test_clean_merge_replay(self):
        self.before['assets/app.js']=b'a\nb\nc\n'
        self.after['assets/app.js']=b'a\nb\nC\n'
        self.setup_step()
        sf.atomic(self.pc/'assets/app.js',b'A\nb\nc\n')
        self.client.tick()
        self.assertIn('assets/app.js',ws.transfer(self.pair())['issue'])
        self.recovery('merge-transfer')
        send=self.client.send
        def drop(op,**kw):
            if op=='step_ack':raise ConnectionError()
            return send(op,**kw)
        self.client.send=drop
        with self.assertRaises(ConnectionError):self.client.tick()
        self.client.send=send
        self.client.tick()
        self.assertEqual(self.pair()['step']['state'],'merged')
        self.assertEqual((self.pc/'assets/app.js').read_bytes(),b'A\nb\nC\n')
        self.assertIsNone(ws.transfer(self.pair()))
        self.assertNotIn('delivered',self.pair())

    def test_end_restart_overlap(self):
        self.setup_step()
        sf.atomic(self.pc/'assets/app.js',b'local')
        self.client.tick()
        original=sf.scan(self.pc)[0]
        self.recovery('merge-transfer')
        self.client.tick()
        self.assertIn('Overlapping',ws.transfer(self.pair())['issue'])
        self.assertEqual(sf.scan(self.pc)[0],original)
        t=ws.transfer(self.pair())
        self.recovery('end-transfer')
        self.client.tick()
        self.assertEqual(ws.transfer(self.pair())['state'],'terminated')
        with self.assertRaises(ValueError):ws.manage(self.key,dict(sid=self.sid,op='restart-transfer',confirm=True,proof=t['proof']))
        sf.atomic(self.pc/'assets/app.js',b'initial')
        self.recovery('restart-transfer')
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_checkpoint_conflict(self):
        j=self.setup_step()
        (self.pc/'old.css').write_bytes(b'mine')
        self.client.tick()
        self.assertEqual(self.pair()['step']['state'],'conflict')
        self.assertEqual((self.pc/'index.html').read_bytes(),b'hello')
        (self.pc/'old.css').write_bytes(b'old')
        ws.manage(self.key,dict(sid=self.sid,op='retry-step'))
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_checkpoint_reconnect(self):
        self.setup_step()
        send=self.client.send
        def drop(op,**kw):
            if op=='step_ack':raise ConnectionError()
            return send(op,**kw)
        self.client.send=drop
        with self.assertRaises(ConnectionError):self.client.tick()
        other=companion.Client(self.client.home)
        other.send=send
        other.tick()
        self.assertEqual(self.pair()['step']['state'],'synced')

    def test_checkpoint_manual(self):
        j=self.setup_step(auto=False)
        (j/'developed.json').unlink()
        sf.save(j/'events.jsonl',dict(stage='verify'))
        sf.save(j/'report.json',dict(id=j.name,revision='rev',status='blocked'))
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.before)
        b=dict(consent=True,digest=self.digest,snapshot=e.fingerprint(sf.manifest(self.after)))
        with self.assertRaises(ValueError):ws.request_step(self.key,self.h,self.flow,dict(b,consent=False))
        with self.assertRaises(ValueError):ws.request_step(self.key,self.h,self.flow,dict(b,snapshot='wrong'))
        ws.request_step(self.key,self.h,self.flow,b)
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_checkpoint_tamper(self):
        j=self.setup_step()
        (j/'project/index.html').write_bytes(b'other')
        self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.before)
        self.assertIn('changed',self.pair()['issue'])

    def test_path_on_request(self):
        sid=self.seed()
        self.assertNotIn('folder',ws.summary(self.key)['entries'][0])
        ws.manage(self.key,dict(sid=sid,op='show-folder'))
        self.client.tick()
        self.client.tick()
        self.assertEqual(ws.summary(self.key)['entries'][0]['folder'],str(self.pc))
        self.assertNotIn('folder',ws.summary('other')['entries'][0])

    def test_checkpoint_disabled(self):
        self.setup_step()
        with patch('administration.require',side_effect=ValueError('sync disabled')):
            self.client.tick()
        self.assertEqual(sf.scan(self.pc)[0],self.before)
        self.assertEqual(self.pair()['step']['state'],'conflict')

    def decision_fixture(self,passed=True):
        import owner,time
        j=self.setup_step(auto=False)
        sf.save(j/'events.jsonl',dict(stage='verify'))
        sf.save(j/'report.json',dict(id=j.name,revision='rev',status='owner_review' if passed else 'blocked',
            receipt=True,tests='passed',snapshot=sf.manifest(self.after)))
        time.sleep(.025)
        sf.save(j/'browser/runs/r/result.json',dict(completion=dict(status='ready for owner review')))
        sf.save(j/'evidence/runs/0/result.json',{})
        sf.save(j/'evidence/runs/1/result.json',dict(status='passed',steps=[{'action':'check','pass':True}],
            baseline={'changes':[],'diff':{'percent':0},'maxChangedPercent':0}))
        self.draft=e.locate('f'*12)
        self.draft.mkdir()
        self.flow['runs'].append(self.draft.name)
        self.flow.update(digest='draft',cfg={'expert':{'max_reviews':2}},replies=[])
        sf.save(self.h/'state.json',self.flow)
        a=owner.candidate(self.h,self.flow)
        self.assertEqual(a['passed'],passed)
        self.assertEqual(a['job'],j.name)
        return dict(proof=a['proof'],decision='accept',confirm=True,sync=True)

    def decide(self,b):
        import owner
        owner.decide(self.h,e.read(self.h/'state.json'),self.key,b)

    @unittest.skipUnless(sys.platform.startswith('linux'),'Linux workflow locking')
    def test_owner_route_with_pending_proposal(self):
        import owner
        self.decision_fixture()
        self.flow['spec']={'prompt':'demo'}
        sf.save(self.h/'state.json',self.flow)
        sf.save(w.HOME/'flows'/self.h.name,{})
        sf.save(self.draft/'proposal.json',dict(plan={},created=123,revision='rev'))
        a=w.details(self.h)['ownerChoice']
        body=dict(id=self.h.name,decision='accept',proof=a['proof'],confirm=True,sync=True)
        with patch.object(w,'call',side_effect=AssertionError('No Build or model call allowed')):
            with self.assertRaises(ValueError):w.action('/build',dict(body,digest='draft'),self.key)
            w.action('/owner',body,self.key)
        self.client.tick()
        self.assertEqual(self.pair()['status'],'synced')
        self.assertEqual(w.details(self.h)['phase'],'accepted')
        self.assertEqual(sf.scan(self.pc)[0],self.after)
        self.assertFalse((self.draft/'approval.json').exists())

    def test_final_transfer_recovery(self):
        self.decide(self.decision_fixture())
        (self.pc/'index.html').write_bytes(b'local')
        self.client.tick()
        self.assertEqual(self.pair()['status'],'conflict')
        self.recovery('end-transfer')
        self.client.tick()
        self.assertEqual(self.pair()['status'],'terminated')
        (self.pc/'index.html').write_bytes(b'hello')
        self.recovery('restart-transfer')
        self.client.tick()
        self.assertEqual(self.pair()['status'],'synced')
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_owner_accept(self):
        b=self.decision_fixture()
        for arg in [dict(confirm=False),dict(proof='wrong'),dict(sync=False)]:
            with self.assertRaises(ValueError):self.decide(dict(b,**arg))
        self.assertFalse((self.draft/'withdrawn').exists())
        self.decide(b)
        self.assertTrue((self.draft/'withdrawn').exists())
        self.assertEqual(e.read(self.h/'state.json')['phase'],'accepted')
        self.client.tick()
        self.assertEqual(self.pair()['status'],'synced')
        self.assertEqual(sf.scan(self.pc)[0],self.after)
        with self.assertRaises(ValueError):self.decide(b)

    def test_text_profile_needs_visual_confirmation(self):
        b=dict(self.decision_fixture(False),unverified=True)
        path=e.locate(self.flow['runs'][0])/'report.json'
        sf.save(path,dict(e.read(path),visual_pending=True))
        with self.assertRaisesRegex(ValueError,'screenshots'):self.decide(b)
        self.decide(dict(b,visualReviewed=True))
        self.assertTrue(e.read(self.h/'state.json')['owner_result']['visualReviewed'])

    def test_owner_unverified(self):
        b=self.decision_fixture(False)
        with self.assertRaises(ValueError):self.decide(b)
        self.decide(dict(b,unverified=True))
        self.client.tick()
        self.assertEqual(e.read(self.h/'state.json')['phase'],'accepted_unverified')
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_owner_reject(self):
        self.decide(dict(self.decision_fixture(),decision='reject'))
        self.client.tick()
        self.assertEqual(self.pair()['status'],'discarded')
        self.assertEqual(sf.scan(self.pc)[0],self.before)

    def test_owner_draft_started(self):
        b=self.decision_fixture()
        sf.save(self.draft/'approval.json',{})
        with self.assertRaises(ValueError):self.decide(b)
        self.assertEqual(self.pair()['status'],'working')

    def test_owner_transfer_changes(self):
        self.decide(self.decision_fixture())
        (e.locate('a'*12)/'project/index.html').write_bytes(b'changed')
        self.client.tick()
        self.assertEqual(self.pair()['status'],'conflict')
        self.assertEqual(sf.scan(self.pc)[0],self.before)

    def test_build_intent(self):
        item=dict(job='new',ownerChoice=dict(proof='previous'))
        for b in [dict(decision='accept'),dict(job='new',intent='start-build'),dict(intent='start-build',job='wrong',insteadOf='previous')]:
            with self.assertRaises(ValueError):w.require_build_intent(item,b)
        w.require_build_intent(item,dict(job='new',intent='start-build',insteadOf='previous'))

    def test_file_counts(self):
        j=self.setup_step()
        sf.save(j/'report.json',dict(status='blocked'))
        result=w.file_counts(self.h,dict(sid=self.sid,job=j.name))
        self.assertEqual(result['old.css'],[0,1])
        self.assertEqual(result['new.css'],[1,0])
        self.assertEqual(result['assets/app.js'],[1,1])

    def test_persistent_project(self):
        import projects as pr
        first=self.seed()
        old=ws.selected(self.key,first)
        old.pop('binding')
        old.pop('project_id')
        sf.save(ws.meta(first),old)
        self.client.tick()
        new=ws.selected(self.key,first)
        ident=pr.pid(new)
        self.assertIn('binding',new)
        other=self.d/'other'/'folder'
        other.mkdir(parents=True)
        other_id=self.client.stage(other,{})
        self.assertNotEqual(pr.pid(ws.selected(self.key,other_id)),ident)
        ws.update(new,status='synced')
        request=dict(pid=ident,sid=first,op='refresh')
        with self.assertRaises(ValueError):pr.manage('wrong',request,{})
        result=pr.manage(self.key,request,{})
        sf.atomic(self.pc/'assets/app.js',b'local edit')
        with patch.object(companion,'confirm_refresh',return_value=True):
            self.client.tick()
        project=pr.catalog(self.key,[],{})[ident]
        sid=project['sid']
        self.assertNotEqual(sid,first)
        self.assertEqual(ws.selected(self.key,sid)['refresh_id'],result['request'])
        self.assertEqual((ws.meta(first).parent/'source/assets/app.js').read_bytes(),b'initial')
        self.assertEqual((ws.meta(sid).parent/'source/assets/app.js').read_bytes(),b'local edit')
        with self.assertRaises(ValueError):pr.manage(self.key,request,{})
        pr.manage(self.key,dict(request,sid=sid),{})
        with patch.object(companion,'confirm_refresh',return_value=False):self.client.tick()
        self.assertEqual(pr.catalog(self.key,[],{})[ident]['sid'],sid)
        self.assertIn('cancelled',ws.summary(self.key)['issue'])

    def test_thread(self):
        import projects as pr
        self.setup_step()
        ident=pr.pid(self.pair())
        flag=w.HOME/'flows'/self.h.name
        flag.parent.mkdir(parents=True,exist_ok=True)
        flag.touch()
        sf.save(self.h/'state.json',dict(spec=dict(prompt='old'),phase='accepted_unverified',runs=[]))
        sf.save(self.h/'web.json',dict(sid=self.sid))
        body=dict(goal='follow up',parent=self.h.name)
        pr.save(ident,memory='Keep contrast',disabled=['delete'])
        with self.assertRaises(ValueError):pr.brief(ident,body,[])
        with self.assertRaises(ValueError):pr.brief('1'*24,body,[])
        prompt,thread=pr.brief(ident,body,['delete'])
        self.assertEqual(thread,self.h.name)
        self.assertIn('Keep contrast',prompt)
        self.assertIn('accepted_unverified',prompt)
        pr.save(ident,archived=True)
        with self.assertRaises(ValueError):pr.brief(ident,body,['delete'])

    def test_offline_snapshot(self):
        import projects as pr
        self.setup_step()
        i=self.pair()
        with self.assertRaises(ValueError):pr.offline(i,self.key)
        root=e.locate('a'*12)/'project'
        after=e.inventory(root)
        ws.update(i,status='synced',accepted_job='a'*12,after=after)
        sid=pr.offline(i,self.key)['sid']
        self.assertEqual(e.inventory(ws.meta(sid).parent/'source'),after)
        with self.assertRaises(ValueError):self.client.deliver(sid)
        self.assertEqual(sf.scan(self.pc)[0],self.before)

    def test_roundtrip(self):
        sid=self.seed()
        data=ws.selected(self.key,sid)
        self.assertEqual(e.inventory(ws.meta(sid).parent/'source'),data['base'])
        sf.atomic(self.pc/'local.txt',b'local')
        sf.apply(self.pc,data['base'],self.after,self.arc)
        sf.apply(self.pc,data['base'],self.after,self.arc)
        self.assertEqual(sf.scan(self.pc)[0],dict(self.after,**{'local.txt':b'local'}))
        self.assertEqual((self.arc/'original/old.css').read_bytes(),b'old')
        with self.assertRaises(ValueError):ws.selected('other',sid)
        ws.manage(self.key,dict(sid=sid,op='clean',confirm=sid))
        self.assertFalse(ws.meta(sid).exists())
        self.assertTrue((self.pc/'index.html').exists())

    def test_conflict(self):
        self.seed()
        (self.pc/'old.css').write_text('mine')
        with self.assertRaises(ValueError):sf.apply(self.pc,sf.manifest(self.before),self.after,self.arc)
        self.assertEqual((self.pc/'index.html').read_bytes(),b'hello')

    def test_ignore(self):
        self.seed()
        for n in ['.git/config','.env','node_modules/lib.js','AGENTS.md','opencode.json']:
            sf.atomic(self.pc/n,b'x')
        self.assertEqual(sf.scan(self.pc)[0],self.before)
        for n in ('../test.js','CON.js','a:b.js','X\\y.js','/root.html','dir/.env','a/.git/x.js'):
            with self.assertRaises(ValueError):sf.check(n)

    def test_offline(self):
        sid=self.seed()
        item=ws.selected(self.key,sid)
        ws.update(item,status='pending',after=sf.manifest(self.after))
        with self.assertRaises(ValueError):ws.manage(self.key,dict(op='clean',sid=sid,confirm=sid))
        other=companion.Client(self.d/'state')
        def send(op,**kw):
            if op=='download':return dict(files=sf.pack(self.after),base=item['base'],after=item['after'])
            return self.client.send(op,**kw)
        other.send=send
        other.tick()
        self.assertEqual(ws.selected(self.key,sid)['status'],'synced')
        self.assertEqual(sf.scan(self.pc)[0],self.after)

    def test_empty(self):
        sid=self.client.stage(self.pc,{})
        root=ws.meta(sid).parent/'source'
        plan=dict(files=[],edit=[],remove=[],create=['index.html','assets/app.js'],snapshot=sid,
            redesign=True,prompt='Hello',baseline={'requirements':['Greeting']},
            assertions=[dict(action='check',selector='h1',property='text',expected='Hello',requirement=1)])
        e.check_plan(plan)
        dest=self.d/'dest'
        e.export(root,plan,dest)
        before=e.inventory(dest)
        self.assertIn('index.html',before)
        self.assertEqual(len(e.changed_files(plan,before,{'index.html':'x','assets/app.js':'y'})),2)
        with self.assertRaises(ValueError):e.changed_files(plan,before,{'index.html':'x'})
        with self.assertRaises(ValueError):e.check_plan(dict(plan,create=['../index.html']))

    def test_deleted_scope(self):
        sid=self.seed()
        plan=dict(files=list(self.before),edit=['index.html','assets/app.js'],remove=['old.css'],create=['new.css'],snapshot=sid,
            redesign=False,prompt='Hello',baseline={'requirements':['Greeting']},
            assertions=[dict(action='check',selector='h1',property='text',expected='Hello',requirement=1)])
        e.check_plan(plan)
        self.assertEqual(len(e.changed_files(plan,sf.manifest(self.before),sf.manifest(self.after))),4)
        with self.assertRaises(ValueError):e.changed_files(dict(plan,remove=[]),sf.manifest(self.before),sf.manifest(self.after))


if __name__=='__main__':unittest.main()
