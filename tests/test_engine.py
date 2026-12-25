import sys
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import engine as e
import engine_gateway as gateway


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.plan=e.read(ROOT/'examples/engine/plan.json')
        self.cfg=e.foundation.load(ROOT/'config/um870.json')
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.job=Path(temp.name)/'0123456789ab'
        self.job.mkdir()
        self.meta=dict(id=self.job.name,created=time.time(),plan=self.plan)
        e.save(self.job/'proposal.json',self.meta)

    def test_scope(self):
        e.check_plan(self.plan)
        for f in ('../outside.js','/file.js','.git/config','opencode.json','AGENTS.md','node_modules/a.js','not-listed.js'):
            with self.assertRaises(ValueError):
                e.check_plan(dict(self.plan,edit=[f]))
        with self.assertRaises(ValueError):
            e.locate('../other')

    def test_owner(self):
        with self.assertRaises(FileNotFoundError):
            e.worker(self.job)
        with self.assertRaises(ValueError):
            e.approval(self.job,'bad',True)
        digest=e.fingerprint(self.meta)
        e.approval(self.job,digest,False)
        with self.assertRaises(FileExistsError):
            e.approval(self.job,digest,True)
        self.plan['edit'].append('index.html')
        e.save(self.job/'proposal.json',self.meta)
        with self.assertRaises(ValueError):
            e.worker(self.job)

    def test_expired(self):
        self.meta['created']-=901
        e.save(self.job/'proposal.json',self.meta)
        with self.assertRaises(ValueError):
            e.approval(self.job,e.fingerprint(self.meta),True)

    def test_gateway(self):
        dev=self.cfg['developer']
        self.assertEqual(gateway.endpoint(self.cfg),11435)
        self.assertEqual(gateway.payload(dict(model=dev['model'],messages=[],max_tokens=99999),dev)['max_tokens'],8192)
        with self.assertRaises(ValueError):
            gateway.payload(dict(model='other',messages=[]),dev)
        with patch.object(gateway,'residents',return_value=[]) as r, patch.object(gateway,'available',return_value=30000):
            self.assertTrue(gateway.admission(self.cfg))
            r.return_value=[dict(name='other')]
            self.assertTrue(gateway.admission(self.cfg))
            r.return_value=[dict(name=dev['model'],context_length=32768)]
            self.assertTrue(gateway.admission(self.cfg))
            r.return_value[0]['context_length']=131072
            self.assertFalse(gateway.admission(self.cfg))

    def test_policy(self):
        profile=e.profile(self.cfg['developer'],self.plan)
        self.assertEqual(profile['permissions'][0]['effect'],'deny')
        self.assertEqual([x['resource'] for x in profile['permissions'] if x['action']=='edit'],['app.js'])
        self.assertNotIn('bash',str(profile['permissions']))

    def test_browser_isolation(self):
        with patch.object(e.os,'getuid',return_value=1000,create=True), patch.object(e.os,'getgid',return_value=1000,create=True):
            box=e.box(self.job,dict(image='sha',container_browser=True),'browser',[])
            self.assertIn('none',box)
            self.assertIn('--read-only',box)
            self.assertNotIn('/inference',str(box))
            self.assertIn('dst=/project,readonly',str(box))
            self.assertIn('dst=/data,readonly',str(box))

    def test_stale_evidence(self):
        r=self.job/'browser/runs/test/result.json'
        r.parent.mkdir(parents=True)
        e.save(r,dict(completion=dict(status='ready for owner review')))
        (self.job/'project').mkdir()
        (self.job/'project/app.js').write_text('changed')
        self.assertFalse(e.receipt_valid(self.job,['app.js']))


if __name__=='__main__':
    unittest.main()
