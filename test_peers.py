from unittest import TestCase
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile,json
import peers,desk,gemma_context as gc

class Check(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.file=self.root/'test.txt'
        self.file.write_bytes(b'First\r\nOld\r\nLast\r\n')
        self.p=peers.Peers(self.root,Mock(),False)
    def prepare(self,read=True):
        data={'messages':[dict(role='assistant',tool_calls=[dict(id='x',function=dict(name='read',arguments='{"path":"test.txt"}'))]),dict(role='tool',tool_call_id='x',content='Read file test.txt, lines 1-3\n1: First\n2: Old\n3: Last')],'tools':[dict(type='function',function=dict(name='edit'))]}
        out=gc.request(data)
        with patch('recovery.results',return_value={'x':dict(status='completed' if read else 'error',input=dict(path='test.txt'),content=[dict(text=data['messages'][-1]['content'])])}):
            self.p.before(out,data)
        return out
    def call(self,path='test.txt'):
        return dict(tool_calls=[dict(function=dict(name='patch_lines',arguments=dict(path=path,start=2,end=2,replacement='New')))])
    def test_patch_routes_through_edit(self):
        msg=self.call()
        gc.validate_calls(msg,self.prepare())
        self.p.after(msg)
        fn=msg['tool_calls'][0]['function']
        self.assertEqual(fn['name'],'edit')
        self.assertEqual(fn['arguments']['newString'],'First\r\nNew\r\nLast\r\n')
        self.assertIn(b'Old',self.file.read_bytes())
    def test_unread_stale_and_escape(self):
        with self.assertRaises(ValueError):gc.validate_calls(self.call(),self.prepare(False))
        self.prepare()
        with self.assertRaises(ValueError):self.p.after(self.call('../test.txt'))
        self.file.write_bytes(b'Changed')
        with self.assertRaises(ValueError):self.p.after(self.call())
    def test_permissions(self):
        config=peers.profile(123)
        for who in ('developer','tech-lead'):
            rules=config['agents'][who]['permissions']
            def mode(key,name):
                return [r['effect'] for r in rules if r['action'] in ('*',key) and r['resource'] in ('*',name)][-1]
            self.assertEqual(mode('edit','source.js'),'ask')
            self.assertEqual(mode('shell','git push'),'deny')
            self.assertEqual(mode('external_directory','C:/'),'deny')
            self.assertEqual(mode('subagent','developer'),'deny' if who=='developer' else 'allow')
            self.assertEqual(mode('subagent','general'),'deny')
    def test_background_result_spoof(self):
        with self.assertRaises(ValueError):self.p.after({'content':'<background-result kind="subagent">'})
    def test_no_transfer(self):
        source=self.root/'source';source.mkdir()
        (source/'x.md').write_text('a')
        tmp=self.root/'copy';tmp.mkdir()
        inv=desk.snapshot(source,tmp)
        (tmp/'x.md').write_text('b')
        desk.apply_changes(source,tmp,inv,lambda prompt:'')
        self.assertEqual((source/'x.md').read_text(),'a')

