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
        file = tree/'index.html'
        page='<h1>Original</h1><button>Go</button>'+' '*150000
        file.write_text(page)
        def mock(obj, name, **kw):
            return stack.enter_context(patch.object(obj, name, **kw))
        mock(t.p,'STATE',new=root)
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
        prompt='Edit only index.html. Update heading.'
        job=dict(id='a'*20,decision_schema=1,project='trial',profile='mixed',suite='node',architecture=a.route('mixed'),
                 site=t.web.proposal(tree,prompt),reliability=t.rel.configure(prompt),recoverable=True,state='queued',sessions=[],end=0)
        job['steps']=[dict(state='done')]+[t.node(job,i) for i in range(5)]
        digest=t.p.fingerprint('trial')
        rc.init(job,dict(prompt=prompt,memory_revision='v'),digest)
        def edit(j,msg,n):
            file.write_text(page.replace('Original','New')+('<script>throw Error()</script>' if dev.call_count==1 else ''))
            return ['index.html'],'Completed'
        dev=mock(t,'developer',side_effect=edit)
        assert t.lock.acquire(False)
        t.work(job,prompt,digest)
        print(job['state'],dev.call_count,str(job.get('question'))[:250])
        for step in job['steps']:print(step.get('state'),step.get('browser'),str(step.get('detail',''))[:150])
        assert dev.call_count==2 and job['state']=='review'
        receipts=[step['browser'] for step in job['steps'] if step.get('browser')]
        assert len(receipts)==2 and 'initial render' in receipts[0] and receipts[1].startswith('PASS')
        assert 'browser_baseline' not in job
        print('PASS standalone browser recovery')
simulate('browser')
