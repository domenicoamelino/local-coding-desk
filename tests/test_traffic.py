from pathlib import Path
import tempfile,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps/server'))
import traffic as t
import engine as e

class Traffic(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.flow=dict(phase='plan',packet='abc',cfg=dict(expert={}),
                       spec=dict(prompt='Test',files=['index.html'],snapshot='a'*12,redesign=False))
        self.press=dict(action='press',key='ArrowRight',selector='button')
        self.check=dict(action='check',property='width',expected='320px',selector='h1',requirement=1)
        self.result=dict(decision='plan',message='Resize',contract=dict(edit=['index.html'],create=[],remove=[],requirements=['Resize'],assertions=[self.press,self.check]))

    def test_alias_is_lossless(self):
        self.assertEqual(t.validate(self.flow,self.result)['assertions'][0]['value'],'ArrowRight')
        self.assertNotIn('value',self.press)

    def test_collision(self):
        self.press['value']='Escape'
        with self.assertRaisesRegex(ValueError,'conflicting'):t.validate(self.flow,self.result)

    def test_no_fake_visual_checks(self):
        for prop in ['visual','aria-valuenow']:
            self.check['property']=prop
            with self.assertRaisesRegex(ValueError,'measurable'):t.validate(self.flow,self.result)

    def test_no_scope_growth(self):
        self.result['contract']['edit'].append('private.html')
        with self.assertRaises(ValueError):t.validate(self.flow,self.result)

    def test_repair_budget(self):
        self.check['property']='visual'
        e.save(self.home/'abc.reply.json',dict(packet='abc',result=self.result))
        self.assertIn('digest',t.diagnose(self.home,self.flow))
        (self.home/'repair.sent').touch()
        self.assertTrue(t.diagnose(self.home,self.flow)['exhausted'])
        self.check['property']='width'
        e.save(self.home/'corrected.json',dict(packet='abc',result=self.result))
        self.assertTrue(t.diagnose(self.home,self.flow)['corrected'])

    def test_images(self):
        d=self.home/'evidence/runs/run-1'
        d.mkdir(parents=True)
        for f in ['after.png','index.html','secret.png']:(d/f).write_bytes(b'test')
        self.assertEqual(t.pictures(self.home),['run-1/after.png'])

    def test_console_filters(self):
        import json
        records=[dict(type='text',part=dict(text='Ready')),dict(type='reasoning',part=dict(text='private')),
                 dict(type='tool_use',part=dict(tool='edit',state=dict(input=dict(path='style.css',newString='private'),status='completed'))),
                 dict(type='text',part=dict(text='password: private'))]
        (self.home/'developer.log').write_text('raw private\n'+'\n'.join(map(json.dumps,records)))
        rows=str(t.console(self.home))
        self.assertIn('style.css',rows)
        self.assertIn('Ready',rows)
        self.assertNotIn('private',rows)

    def test_blocker(self):
        (self.home/'baseline.log').write_text('Chromium sandboxing failed')
        self.assertIn('sandbox',t.diagnosis(self.home,[dict(stage='baseline'),dict(stage='end')]))

    def test_policy_pin(self):
        from unittest.mock import patch
        with patch.object(e,'ROOT',self.home):
            self.assertEqual(e.browser_flags(),[])
            (self.home/'chromium-seccomp.json').write_text('{}')
            with self.assertRaises(ValueError):e.browser_flags()

    def test_active_label_clears(self):
        with self.assertRaises(ValueError):
            with t.working('job','Plan'):
                self.assertIn('job',t.running)
                raise ValueError()
        self.assertNotIn('job',t.running)
