from pathlib import Path
import tempfile,sys,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import engine as e,controller as c,webdesk as w,brief_budget as bb

class Budget(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for obj,key,value in [(e,'ROOT',root),(w,'HOME',root/'web'),(w.admin,'STORE',root/'prefs')]:
            p=patch.object(obj,key,value)
            p.start()
            self.addCleanup(p.stop)
        self.name='abcd1234fffa'
        self.home=root/'expert'/self.name
        self.home.mkdir(parents=True)
        (w.HOME/'flows').mkdir(parents=True)
        (w.HOME/'flows'/self.name).touch()
        spec=e.read(ROOT/'examples/engine/plan.json')
        spec['prompt']='Before'
        flow=dict(spec=spec,repo='sample',revision='rev',cfg=dict(expert=dict(model='gpt-6.3-astra',reasoning='medium')),runs=[],replies=[])
        c.publish(self.home,flow)
        e.save(self.home/'state.json',flow)
        e.save(self.home/'web.json',dict(request='Before',project='test',model='gpt-6.3-astra'))

    def test_edit(self):
        def read():return w.details(self.home)['preview']
        goal='Return only JSON '+('z'*9982)+'!'
        self.assertEqual(len(goal),10000)
        body=dict(id=self.name,digest=read()['digest'],goal=goal)
        with patch.object(e,'revision',return_value='rev'),patch.object(w.account,'ask') as ask:
            with self.assertRaises(ValueError):w.action('/edit-brief',dict(body,goal='password: example'))
            with self.assertRaises(ValueError):w.action('/edit-brief',dict(body,goal=goal+'!'))
            w.action('/edit-brief',body)
            self.assertIn(goal,read()['text'])
            self.assertNotEqual(body['digest'],read()['digest'])
            with self.assertRaises(ValueError):w.action('/share',dict(body,consent=True))
            body.update(digest=read()['digest'])
            (w.admin.STORE).mkdir()
            e.save(w.admin.STORE/'current.json',dict(switches=dict(cloud=True)))
            with self.assertRaisesRegex(ValueError,'consent'):w.action('/share',body)
            e.save(w.admin.STORE/'current.json',dict(expertBudget=1024,switches=dict(cloud=True)))
            self.assertTrue(read()['estimate']['over'])
            with self.assertRaisesRegex(ValueError,'budget'):w.action('/share',dict(body,consent=True))
            ask.assert_not_called()
            self.assertFalse(list(self.home.glob('*.sent')))
            packet=e.read(self.home/'state.json')['packet']
            (self.home/(packet+'.sent')).touch()
            with self.assertRaises(ValueError):w.action('/edit-brief',body)

    def test_limits(self):
        self.assertFalse(bb.estimate('a'*5356,'gpt-6.3-astra')['over'])
        self.assertEqual(bb.estimate('abc','gpt-6.3-astra')['usd'],0.020808)
        self.assertTrue(bb.estimate('界'*10000,'other')['over'])
        self.assertIsNone(bb.estimate('hi','other')['usd'])
        with self.assertRaises(ValueError):w.pr.brief('a'*24,dict(goal='x'*10001),[])
