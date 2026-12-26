from pathlib import Path
import tempfile,sys,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import engine as e,controller as c, webdesk as w


class Clarification(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h=Path(tmp.name)
        self.f=dict(spec=dict(prompt='Resize a column',files=['test.html','app.js','styles.css'],edit=[],create=[],remove=[],redesign=False,snapshot='123456789abc',baseline=dict(requirements=[]),assertions=[]),
            profile='p',cfg=dict(expert=dict(max_reviews=2,model='test',reasoning='medium')),repo='sample',revision='rev',replies=[],runs=[])
        e.save(self.h/'web.json',dict(project='sample'))
        c.publish(self.h,self.f)
        self.f.update(phase='question',replies=[dict(result=dict(decision='question',message='Resize?'))])
        for name,value in [('engine.revision','rev'),('engine.foundation.snapshot',dict(fingerprint='p'))]:
            p=patch(name,return_value=value)
            p.start()
            self.addCleanup(p.stop)

    def test_resume(self):
        q=self.f['packet']
        with patch.object(w.account,'ask') as ask,patch.object(e,'approval') as approve:
            c.answer(self.h,self.f,'Use the divider',q,w.preview)
            ask.assert_not_called()
            approve.assert_not_called()
        f=e.read(self.h/'state.json')
        self.assertEqual(f['phase'],'plan')
        item=w.details(self.h)
        self.assertIn('Use the divider',item['preview']['text'])
        self.assertFalse(item['sent'])
        self.assertEqual(f['spec']['edit'],[])
        self.assertEqual(e.read(self.h/'request-1.json')['brief']['candidates'],['app.js','styles.css'])
        with self.assertRaises(ValueError):c.answer(self.h,f,'repeat',q,w.preview)

    def test_stale(self):
        with self.assertRaises(ValueError):c.answer(self.h,self.f,'answer','old',w.preview)
        with patch.object(e,'revision',return_value='new'),self.assertRaises(ValueError):
            c.answer(self.h,self.f,'yes',self.f['packet'],w.preview)

    def test_sensitive(self):
        with self.assertRaises(ValueError):c.answer(self.h,self.f,'password: example',self.f['packet'],w.preview)
        self.assertFalse((self.h/'request-1.json').exists())

    def test_drag(self):
        p=dict(self.f['spec'],files=['index.html'],edit=['index.html'],baseline=dict(requirements=['Resized']))
        drag=dict(action='drag',selector='#handle',dx=60)
        p['assertions']=[drag,dict(action='check',property='width',selector='#col',expected='360px',requirement=1)]
        e.check_plan(p)
        for dx in [0,900,True,'60']:
            drag['dx']=dx
            with self.assertRaises(ValueError):e.check_plan(p)
        p['assertions']=[p['assertions'][1],dict(drag,dx=60)]
        with self.assertRaises(ValueError):e.check_plan(p)
