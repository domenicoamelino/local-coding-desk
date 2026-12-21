"""Offline checks for metadata collection and signed-client progress formatting."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import repository_plan as repo
import delivery


class RepositoryTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(os,'fwalk'), 'Linux manager only')
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            tree=Path(d)
            (tree/'package.json').write_text('{"dependencies":{"react":"1","private":"hidden"}}')
            (tree/'app.ts').write_text('sensitive content')
            (tree/'other.ts').symlink_to(tree/'app.ts')
            (tree/'secrets.py').touch()
            (tree/'test_x.py').touch()
            (tree/'node_modules').mkdir()
            (tree/'node_modules/unrelated.js').touch()
            result=repo.inspect(tree,'Change app.ts')
            self.assertEqual(result['files'],['app.ts','test_x.py','package.json'])
            self.assertEqual(result['patterns'],['react','test_*.py'])
            self.assertNotIn('sensitive',str(result))

    @patch.object(repo,'inspect',return_value={'files':['a.py']})
    def test_changed_during_generation(self,inspect):
        c,ip=Mock(),Mock()
        c.active.return_value='trial'
        c.fingerprint.side_effect=['a','b']
        with self.assertRaises(repo.Changed):
            repo.plan(c,ip,'trial','Add tests','unittest')
        self.assertEqual(ip.generate.call_args.args[-1],inspect.return_value)

    def test_report(self):
        j=dict(id='a'*20,state='in-progress',end=0,steps=[
            dict(name='Architect',state='done',output='private output'),
            dict(name='Developer',state='in-progress'),
            dict(name='Tester',state='queued')])
        shown=delivery.progress(j,'host')
        self.assertTrue(shown.startswith('LIVE '))
        self.assertIn('Developer',shown)
        self.assertNotIn('private',shown)
        self.assertNotIn('Tester',shown)
        for state in ('done','failed','review','paused'):
            j.update(state=state,end=1)
            self.assertTrue(delivery.progress(j,'host').startswith('FINAL **'+state+'**'))

    def test_watch_isolation(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            path=root/('b'*20+'.json')
            path.write_text(json.dumps(dict(id=path.stem,watch='a'*32,source='SMARTINI',state='done',end=1)))
            with patch.dict('sys.modules',team=Mock(root=root),conversation=Mock(requests={},base='host')):
                self.assertEqual(delivery.poll('c'*32),'STOP')
                self.assertTrue(delivery.poll('a'*32).startswith('FINAL '))


if __name__=='__main__':
    unittest.main()
