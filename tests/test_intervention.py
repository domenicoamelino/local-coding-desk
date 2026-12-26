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
            self.assertFalse(iv.status(self.job,[dict(stage='developer',time=4601)],None)['due'])
            self.assertTrue(iv.status(self.job,[dict(stage='developer',time=4600)],None)['due'])
        iv.checkpoint(self.job)
        self.assertTrue((self.job/'checkpoint90.json').exists())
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
