from pathlib import Path
import tempfile,time,sys,json,threading,unittest
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps/server'))
import intervention as iv,engine as e, syncfiles as sf

class Intervention(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        p=patch.object(e,'ROOT',root)
        p.start()
        self.addCleanup(p.stop)
        self.job=j=root/'runs'/('a'*12)
        self.home=h=root/'expert'/('b'*12)
        sf.atomic(root/'web/flows'/h.name,b'')
        self.source=j/'project/app.js'
        sf.atomic(self.source,b'original')
        m=dict(id=j.name,revision='r',files=e.inventory(j/'project'),plan=dict(edit=['app.js']))
        sf.save(j/'proposal.json',m)
        sf.save(j/'approval.json',dict(digest=e.fingerprint(m)))
        self.flow=f=dict(phase='owner_approval',spec=dict(prompt='Test resizing'),revision='r',digest=e.fingerprint(m),
            runs=[j.name],cfg=dict(expert=dict(model='test',reasoning='medium')))
        sf.save(h/'state.json',f)
        sf.save(h/'web.json',dict(disabled=[]))
        e.event(j,'developer')
        self.account=Mock(lock=threading.Lock())
        self.account.ask.return_value=({'decision':'revise','message':'Measure the difference.'},{'input_tokens':42,'output_tokens':10})
        self.admin=Mock()
        self.guard=threading.Lock()

    def dispatch(self,op,kind='intervention',**kw):
        return iv.dispatch('',dict(id=self.home.name,job=self.job.name,kind=kind,op=op,**kw),
                           self.guard,self.account,self.admin)

    def test_checkpoint(self):
        with patch.object(iv.time,'time',return_value=10000):
            self.assertFalse(iv.status(self.job,[dict(stage='developer',time=8201)],None)['due'])
            self.assertTrue(iv.status(self.job,[dict(stage='developer',time=8200)],None)['due'])
        iv.checkpoint(self.job)
        self.assertTrue((self.job/'checkpoint30.json').exists())
        self.account.ask.assert_not_called()

    def test_approval(self):
        packet=self.dispatch('preview')
        digest=packet['digest']
        for values in [dict(digest=digest),dict(consent=True,digest='invalid')]:
            with self.assertRaises(ValueError):self.dispatch('send',**values)
        with patch.object(iv.time,'time',return_value=packet['expires']+1):
            with self.assertRaises(ValueError):self.dispatch('send',digest=digest,consent=True)
        self.source.write_text('different')
        with self.assertRaises(ValueError):self.dispatch('send',digest=digest,consent=True)
        self.account.ask.assert_not_called()

    def test_handoff(self):
        packet=self.dispatch('preview')
        r=self.dispatch('send',digest=packet['digest'],consent=True)
        with self.assertRaises(ValueError):self.dispatch('send',digest=packet['digest'],consent=True)
        with self.assertRaises(ValueError):self.dispatch('queue',proof=r['digest'])
        self.dispatch('queue',proof=r['digest'],confirm=True)
        data=dict(messages=[])
        record=Mock()
        iv.inject(self.job,data,record,90)
        record.assert_called_once_with('expert_injected',number=90)
        self.assertIn('Measure the difference',data['messages'][0]['content'])
        self.assertFalse((self.job/'expert-advice.json').exists())
        with self.assertRaises(ValueError):self.dispatch('queue',proof=r['digest'],confirm=True)
        self.account.ask.assert_called_once()
        self.assertEqual(self.flow,e.read(self.home/'state.json'))

    def test_stale_delivery(self):
        p=self.dispatch('preview')
        r=self.dispatch('send',digest=p['digest'],consent=True)
        self.dispatch('queue',proof=r['digest'],confirm=True)
        self.source.write_text('new')
        data=dict(messages=[])
        iv.inject(self.job,data,Mock(),91)
        self.assertFalse(data['messages'])

    def test_timeout_review(self):
        j=self.job
        self.source.write_text('preserved')
        e.event(j,'stage_end',role='developer',success=False,seconds=7200)
        sf.save(j/'report.json',dict(id=j.name,revision='r',status='blocked'))
        f=dict(self.flow,phase='accepted_unverified')
        sf.save(self.home/'state.json',f)
        with self.assertRaises(ValueError):self.dispatch('preview')
        packet=self.dispatch('preview','timeout')
        self.account.ask.return_value=({'decision':'accept','message':'looks fine'}, {})
        r=self.dispatch('send','timeout',digest=packet['digest'],consent=True)
        self.assertEqual(r['decision'],'blocked')
        with self.assertRaises(ValueError):self.dispatch('queue','timeout',confirm=True,proof=r['digest'])
        self.assertEqual(f,e.read(self.home/'state.json'))
        self.assertEqual(self.source.read_text(),'preserved')

    def test_metrics(self):
        step=dict(action='check',property='width',actual='300px',selector='.sample')
        drag=dict(action='drag')
        log=self.job/'developer.log'
        def write(steps):
            with log.open('a') as f:
                out=json.dumps(dict(status='passed',steps=steps))
                f.write(json.dumps(dict(part=dict(tool='desk_playwright_validate',state=dict(status='completed',output=out))))+'\n')
        for _ in range(5):write([step,drag])
        write([dict(step,actual='400px')])
        self.assertEqual(iv.measure(self.job)['changed_width_checks_after_drag_in_same_call'],0)
        write([step,drag,dict(step,actual='400px')])
        self.assertEqual(iv.measure(self.job)['changed_width_checks_after_drag_in_same_call'],1)
        self.assertNotIn('.sample',self.dispatch('preview')['text'])

    def test_three_distinct_windows_and_budget(self):
        start=next(iv.events(self.job))['time']
        for n in range(1,4):
            with patch.object(iv.time,'time',return_value=start+1800*n):
                iv.checkpoint(self.job,n)
                info=iv.status(self.job,list(iv.events(self.job)),None)
                self.assertTrue(info['due'])
                self.assertEqual(info['minutes'],30*n)
                self.assertEqual(self.account.ask.call_count,n-1)
                packet=self.dispatch('preview')
                result=self.dispatch('send',digest=packet['digest'],consent=True)
                self.dispatch('queue',proof=result['digest'],confirm=True)
                messages=dict(messages=[])
                iv.inject(self.job,messages,Mock(),n)
                self.assertEqual(len(messages['messages']),1)
                self.assertEqual(len(list(iv.history(self.job))),n)
                with self.assertRaises(ValueError):self.dispatch('send',digest=packet['digest'],consent=True)
        self.assertEqual(iv.quota.status(self.home,self.flow)['used'],156)

    def test_budget_denies_before_marker(self):
        sf.save(self.home/'expert-budget.json',[dict(usage=dict(input_tokens=14000,output_tokens=200))])
        packet=self.dispatch('preview')
        with self.assertRaisesRegex(ValueError,'budget'):
            self.dispatch('send',digest=packet['digest'],consent=True)
        self.account.ask.assert_not_called()
        self.assertFalse(iv.file(self.job,iv.LIVE,'sent').exists())

    def test_verify_failure_review_without_timeout(self):
        j=self.job
        e.event(j,'verify')
        sf.save(j/'report.json',dict(id=j.name,revision='r',status='blocked'))
        (j/'verify.log').write_text("waiting for locator('#settings') private detail")
        text=self.dispatch('preview','timeout')['text']
        self.assertIn('#settings',text)
        self.assertNotIn('private detail',text)
        self.assertNotIn('timed out',text)

    def test_coder_no_images(self):
        from engine_gateway import payload
        for model in [e.CODER,'gemma4-opencode:128k','qwen36-opencode:128k']:
            dev=dict(model=model,context=131072,output=8192)
            profile=e.profile(dev,dict(edit=['app.js']))
            cfg=profile['providers']['local']['models'][model]
            self.assertEqual('image' in cfg['capabilities']['input'],model!=e.CODER)
            request=dict(model=model,messages=[dict(content=[dict(type='image_url')])])
            if model==e.CODER:
                with self.assertRaises(ValueError):payload(request,dev)
            else:self.assertEqual(payload(request,dev)['max_tokens'],8192)
