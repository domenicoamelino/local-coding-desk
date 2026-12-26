from pathlib import Path
import tempfile,sys,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import engine as e,recovery as r

class Recovery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        mock=patch.object(e,'ROOT',home)
        mock.start()
        self.addCleanup(mock.stop)
        self.job=e.locate('a'*12)
        self.source=self.job/'project'
        self.source.mkdir(parents=True)
        self.plan=dict(prompt='resize',snapshot='c'*12,redesign=False,files=['index.html','app.js'],edit=['app.js'],
            create=[],remove=[],baseline=dict(requirements=['expand','restore']),assertions=[])
        for dx,n in [(100,1),(-100,2)]:
            self.plan['assertions']+=[dict(action='drag',selector='.divider',dx=dx),
                dict(action='check',property='width',selector='.column',expected='420px' if n==1 else '320px',requirement=n)]
        self.probe=dict(handle='.header',column='.header',dx=100,original='.divider')
        self.data=dict(originalMatches=0,samples=[dict(width=w,rows=3,aligned=True,label=w-100) for w in [300,400,300]])

    def test_invariants(self):
        checked=r.corrected(self.plan,self.probe,self.data)
        self.assertEqual(checked[1]['expected'],'400px')
        self.assertEqual(checked[3]['expected'],'300px')
        self.assertEqual(self.plan['assertions'][1]['expected'],'420px')
        self.assertEqual(checked[0]['dx'],100)
        self.assertTrue(r.meets(self.data,100))
        self.data['samples'][1]['label']=200
        self.assertFalse(r.meets(self.data,100))
        self.data['samples'][1]['width']=330
        self.assertIsNone(r.corrected(self.plan,self.probe,self.data))

    def test_preservation(self):
        for file in self.plan['files']:(self.source/file).write_text('before')
        before=e.inventory(self.source)
        (self.source/'app.js').write_text('partial')
        meta=dict(files=before,revision='r',plan=self.plan)
        digest=e.fingerprint(meta)
        e.save(self.job/'proposal.json',meta)
        e.save(self.job/'approval.json',dict(digest=digest))
        e.save(self.job/'report.json',dict(status='blocked'))
        draft=e.locate('b'*12)
        out=draft/'project'
        out.mkdir(parents=True)
        for file in self.plan['files']:(out/file).write_text('before')
        nextmeta=dict(meta,recovery=dict(id=self.job.name,snapshot=e.fingerprint(e.inventory(self.source)),digest=digest))
        r.restore(draft,nextmeta)
        self.assertEqual((out/'app.js').read_text(),'partial')
        self.assertEqual((self.source/'app.js').read_text(),'partial')
        (self.source/'app.js').write_text('conflict')
        with self.assertRaises(ValueError):r.restore(draft,nextmeta)

    def test_scope_and_hints(self):
        (self.source/'app.js').write_text('const privateText = "hidden"; const html = \'<div class="nameheader">\'')
        hints=r.hints(self.source,['app.js'])
        self.assertEqual(hints['observed_selectors'],['.nameheader'])
        self.assertNotIn('hidden',str(hints))
        self.data['originalMatches']=1
        self.assertIsNone(r.corrected(self.plan,self.probe,self.data))

    def test_failure_types(self):
        self.assertEqual(r.classify({},'baseline'),'infrastructure')
        self.assertEqual(r.classify({'issues':['page-error']},'verify'),'implementation')
        self.assertEqual(r.classify({'issues':['selector-or-visibility']},'verify'),'check mismatch suspected')
