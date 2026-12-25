import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import controller as c
import expert
import engine as e


class ExpertTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.flow=dict(spec=e.read(ROOT/'examples/engine/plan.json'),
                       cfg=e.foundation.load(ROOT/'config/um870.json'),
                       runs=[],replies=[],seen=[],phase='plan',packet='abc',instruction='build')
        self.reply=self.home/'reply.json'
        output=contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__,None,None,None)

    def answer(self,decision,message='test',digest='abc'):
        e.save(self.reply,dict(packet=digest,result=dict(decision=decision,message=message)))
        c.apply(self.home,self.flow,self.reply)

    def test_selective_export(self):
        self.flow['spec']['files'].append('private.py')
        self.flow['repo']='/secret/path'
        msg=expert.prompt(c.packet(self.flow))
        self.assertNotIn('private.py',msg)
        self.assertNotIn('/secret/path',msg)
        self.assertNotIn('helpers.py',msg)
        self.assertLess(len(msg.encode()),expert.LIMIT)

    def test_limits(self):
        for text in ('x'*5000,'api_key=example','Bearer sample','-----BEGIN KEY'):
            self.flow['spec']['prompt']=text
            with self.assertRaises(ValueError):expert.prompt(c.packet(self.flow))

    def test_model_drift(self):
        packet=c.packet(self.flow)
        packet['role']='changed'
        with self.assertRaises(ValueError):expert.prompt(packet)

    def test_preview_and_one_shot(self):
        p=self.home/'request.json'
        data=c.packet(self.flow)
        e.save(p,data)
        with patch.object(expert,'invoke',return_value=({'decision':'plan','message':'test'},{})) as invoke:
            expert.send(p)
            with self.assertRaises(ValueError):expert.send(p,'wrong')
            invoke.assert_not_called()
            expert.send(p,e.fingerprint(dict(packet=data,prompt=expert.prompt(data),schema=expert.SCHEMA)))
            with self.assertRaises(FileExistsError):expert.send(p,e.fingerprint(dict(packet=data,prompt=expert.prompt(data),schema=expert.SCHEMA)))
            invoke.assert_called_once()

    def test_geometry_veto(self):
        self.flow.update(phase='review',runs=['0123456789ab'],evidence={'passed':True},
                         geometry={'preservation_passed':False})
        with patch.object(c,'evidence',return_value={'passed':True}):
            with self.assertRaises(ValueError):self.answer('accept')

    def test_first_review_measurements(self):
        self.flow.update(phase='owner_approval',runs=['0123456789ab'])
        info={'passed':True}
        with patch.object(c,'evidence',return_value=info),patch.object(c,'geometry',return_value=dict(info,measured=True)):
            c.collect(self.home,self.flow,True)
        self.assertTrue(e.read(self.home/'request-0.json')['evidence']['measured'])

    def test_budget(self):
        self.flow.update(phase='review',replies=[{}]*3)
        self.answer('revise')
        self.assertEqual(self.flow['phase'],'stalled')

    def test_stale(self):
        with self.assertRaises(ValueError):self.answer('plan',digest='old')
        with self.assertRaises(ValueError):self.answer('accept')
        with self.assertRaises(ValueError):self.answer('plan','x'*1051)

    def test_questions_stop(self):
        self.answer('question')
        self.assertEqual(self.flow['phase'],'question')
        with self.assertRaises(ValueError):self.answer('plan')

    def test_no_override(self):
        self.flow.update(phase='review',evidence={'passed':False},runs=['0123456789ab'])
        with self.assertRaises(ValueError):self.answer('accept')

    def test_changed_evidence(self):
        self.flow.update(phase='review',evidence={'passed':True},runs=['0123456789ab'])
        with patch.object(c,'evidence',return_value={'passed':False}):
            with self.assertRaises(ValueError):self.answer('accept')

    def test_correction_ceiling(self):
        self.flow.update(phase='review',runs=['a','b','c'])
        self.answer('revise')
        self.assertEqual(self.flow['phase'],'stalled')

    def test_repeated_feedback(self):
        self.flow.update(phase='review',replies=[{'result':{'message':'Test'}}])
        self.answer('revise')
        self.assertEqual(self.flow['phase'],'stalled')

    def test_repeated_failure(self):
        info={'passed':False}
        self.flow.update(phase='owner_approval',runs=['0123456789ab'],seen=[e.fingerprint(info)])
        with patch.object(c,'evidence',return_value=info):
            c.collect(self.home,self.flow)
        self.assertEqual(self.flow['phase'],'stalled')
        self.assertEqual(list(self.home.iterdir()),[])


if __name__=='__main__':
    unittest.main()
