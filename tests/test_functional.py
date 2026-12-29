import sys,unittest,tempfile,time,json,contextlib,io
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import engine as e,controller as c,desk_attention as d,acceptance as a,webdesk as w,workspace as ws,syncfiles as sf

class Functional(unittest.TestCase):
 def setUp(self):
    root=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
    for mod,key,val in [(e,'ROOT',root),(w,'HOME',root/'web'),(d,'BASE',root/'web')]:
        self.enterContext(patch.object(mod,key,val))
    self.enterContext(patch.object(e,'image',return_value='mock'))
    self.enterContext(contextlib.redirect_stdout(io.StringIO()))
    self.repo=root/'copies'/('1'*12)/'source'
    self.repo.mkdir(parents=True)
    (self.repo/'index.html').write_text('<button>Go</button>')
    self.sid=self.repo.parent.name
    self.h=root/'expert'/('2'*12)
    self.h.mkdir(parents=True)
    self.cfg=e.foundation.load(ROOT/'config/um870.json')
    self.cfg['expert']['model']=w.account.MODELS[0]
    self.cfg['expert']['max_reviews']=3
    self.spec=dict(prompt='Test clicking',snapshot=self.sid,edit=['index.html'],files=['index.html'],remove=[],create=[],redesign=False,
      baseline=dict(requirements=['Click changes button']),assertions=[dict(action='click',selector='button'),dict(action='check',selector='button',property='text',expected='Ok',requirement=1)],visual=dict(expected=[],protected=[],dynamic=[]))
    self.f=dict(spec=self.spec,repo=str(self.repo),revision=e.revision(self.repo),phase='owner_approval',functional=True,cfg=self.cfg,profile=e.foundation.snapshot(self.cfg)['fingerprint'],runs=[],replies=[],seen=[],instruction='Test it')
    sf.save(self.h/'profile.json',self.cfg)
    sf.save(self.h/'spec.json',self.spec)
    sf.save(self.h/'web.json',dict(sid=self.sid,roles={},project='test',disabled=[],trusted=False,developer=self.cfg['developer']['model']))
    sf.save(ws.meta(self.sid),dict(device='test',sid=self.sid,flow=self.h.name,status='working',base=e.inventory(self.repo)))
    sf.save(w.HOME/'flows'/self.h.name,{})
    self.j=e.create(self.repo,self.h/'spec.json',self.h/'profile.json')
    self.f.update(runs=[self.j.name],digest=e.fingerprint(e.read(self.j/'proposal.json')))
    sf.save(self.h/'state.json',self.f)
    self.b=dict(id=self.h.name,job=self.j.name,intent='start-build',images=True,digest=self.f['digest'],automatic=True,cycleConsent='summary-v1')
 def test_validation(self):
    for steps in [[],[{'action':'eval'}],[dict(action='repeat',steps=self.spec['assertions'],count=51)],[dict(action='check',selector='#go',property='text',expected='Ok',requirement=2)]]:
        with self.assertRaises(ValueError):e.check_plan(dict(self.spec,assertions=steps))
    e.check_plan(self.spec)
 def test_approval(self):
    for k in ('sync','stepSync','container'):
        with self.assertRaises(ValueError):d.authorize(self.h,self.f,dict(self.b,**{k:True}))
    with self.assertRaises(ValueError):d.authorize(self.h,self.f,{})
    d.authorize(self.h,self.f,self.b)
    self.f['spec']['edit']=[]
    d.drive(w,self.h,self.f,dict(job=self.j.name),d.grant(self.h))
    self.assertIn('Paused',d.grant(self.h)['status'])
 def test_privacy(self):
    r=dict(baseline=dict(requirements=['test']),steps=[dict(requirement=1,actual='PRIVATE',expected='other',property='text',**{'pass':False})])
    self.assertNotIn('PRIVATE',str(a.summary(r)))
    self.assertEqual(d.attention(dict(phase='question')),'Clarification needed')
    self.assertIsNone(d.attention(dict(phase='owner_approval',approved=True)))
 def test_cycle(self):
    def call(script,op,*args,**kw):
        f=e.read(self.h/'state.json')
        if script=='engine':
            self.assertEqual(op,'approve')
            e.approval(e.locate(args[0]),args[1],False)
            return
        if op=='collect':c.collect(self.h,f)
        elif op=='apply':c.apply(self.h,f,args[1])
        else:self.fail(op)
        sf.save(self.h/'state.json',f)
    for p in (patch.object(w,'call',side_effect=call),patch.object(w.account,'ask',return_value=({'decision':'revise','message':'Correct failed click'},dict(input_tokens=250,output_tokens=30))),patch.object(w.account,'connected',return_value=True),patch.object(e,'preflight'),patch.object(w.admin,'require')):
        self.enterContext(p)
    w.action('/build',self.b,'test')
    j=self.j
    (j/'project/index.html').write_text('partial')
    sf.save(j/'events.jsonl',dict(stage='verify',time=time.time()))
    sf.save(j/'report.json',dict(id=j.name,revision=self.f['revision'],duration=10,status='blocked'))
    sf.save(j/'evidence/runs/0/result.json',{})
    sf.save(j/'evidence/runs/1/result.json',dict(status='failed',steps=[dict(action='check',requirement=1,**{'pass':False})],baseline=dict(requirements=['Click changes button'],changes=[],diff=dict(percent=0),maxChangedPercent=0)))
    d.drive(w,self.h,self.f,w.details(self.h),d.grant(self.h))
    g=d.grant(self.h)
    self.assertEqual(g['round'],1)
    job=e.locate(g['job'])
    self.assertEqual(e.read(job/'approval.json')['digest'],g['digest'])
    import recovery
    recovery.restore(job,e.read(job/'proposal.json'))
    self.assertEqual((job/'project/index.html').read_text(),'partial')
    self.assertEqual((self.repo/'index.html').read_text(),'<button>Go</button>')
    self.assertFalse(e.read(self.h/'web.json')['return_job'])
    d.pause(self.h,'Paused')
    self.assertEqual(d.grant(self.h)['status'],'Paused')

