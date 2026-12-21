"""Exercise real snapshots and team transitions with offline model and runner doubles."""
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
from contextlib import ExitStack
import team as t
import arch_fixture
import outcome
import completion_policy as policy
import recovery as rc
import architect as a


def simulate(kind):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        root = Path(tmp)
        tree = root/'tree'
        tree.mkdir()
        file = tree/'sample.py'
        file.write_text('existing = 42\n')
        def mock(obj, name, **kw):
            return stack.enter_context(patch.object(obj, name, **kw))
        mock(rc, 'ROOT', new=root)
        mock(t, 'root', new=root/'flows')
        t.root.mkdir()
        mock(t.p, 'active', return_value='trial')
        mock(t.p, 'task', return_value=tree)
        mock(a.rt, 'task', return_value=tree)
        mock(t.p, 'admit', return_value=dict(free=50000,reserve=12288))
        mock(t.p, 'audit')
        mock(t.p, 'fingerprint', side_effect=lambda s: t.pm.sha(t.rel.capture(s,[])))
        mock(t.pm, 'view', return_value=dict(revision='v'))
        mock(t,'api',return_value={})
        mock(t.rel,'wait')
        mock(t.rel,'suggestion',return_value='')
        stack.enter_context(arch_fixture.fake())
        mock(t,'model',return_value='PASS')
        runner=mock(t.sp,'run',return_value=Mock(returncode=0,stdout=b'OK',stderr=b''))
        prompt='Implement a constant in sample.py.'
        if kind=='scoped':prompt='Edit only sample.py. Add a constant.'
        job=dict(id='a'*20,decision_schema=1,project='trial',profile='mixed',suite='python',architecture=a.route('mixed'),
                 reliability=t.rel.configure(prompt),recoverable=True,state='queued',sessions=[],end=0)
        job['steps']=[dict(state='done')]+[t.node(job,i) for i in range(5)]
        digest=t.p.fingerprint('trial')
        rc.init(job,dict(prompt=prompt,memory_revision='v'),digest)
        def edit(j,msg,n):
            if kind=='denied':n['denied']=True
            if kind=='drift':t.pm.view.return_value=dict(revision='changed')
            if kind=='outside':(tree/'other.py').write_text('x=4')
            if kind=='partial' and dev.call_count==2:
                file.write_text('existing = 42\npartial = 1\n')
                raise t.q.Need('Which behavior should apply?')
            if kind=='recovered' and dev.call_count==2:
                assert 'No effective write' in msg
                file.write_text('existing = 42\ny = 2\n')
                return [], 'No snapshot'
            return ['sample.py'], 'Completed'
        dev=mock(t,'developer',side_effect=edit)
        assert t.lock.acquire(False)
        t.work(job,prompt,digest)
        print(kind,job['state'],dev.call_count,runner.call_count,job.get('outcome'),str(job.get('question',''))[:100])
        assert dev.call_count==(2 if kind in ('empty','scoped','recovered','partial') else 1),job['steps'][-3:]
        if kind=='partial':
            assert job['observed_files']==1 and 'Verification incomplete' in policy.summary(job)
        if kind=='drift':assert not job.get('no_op_retry')
        if kind=='recovered':
            assert job['observed_files']==1 and runner.called and job['state']=='review'
        elif kind in ('empty','scoped'):
            assert job['state']=='failed' and job['observed_files']==0 and job['no_op_retry']
            assert 'No net file changes' in policy.summary(job)
            assert not runner.called
        else:
            assert job['state']!='done' and not runner.called
        assert job['state']!='done'
        assert any(row.get('decision',{}).get('role')=='Developer' for row in job['timeline'])
        assert any(step.get('decision',{}).get('role')=='Architect' for step in job['steps'])


for case in ['empty','scoped','recovered','denied','outside','drift','partial']:
    simulate(case)
for gate,review,count,expected in [(True,'done',1,'done'),(False,'done',1,'review'),
                                   (True,'failed',1,'review'),(True,'done',0,'review')]:
    j=dict(state='done',observed_files=count,steps=[dict(name='Reviewer',state=review)],completion=dict(gate=gate))
    outcome.finalize(j)
    assert j['state']==expected
print('PASS independent deltas, bounded correction and verification vetoes')
