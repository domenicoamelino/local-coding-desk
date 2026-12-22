import tempfile,unittest,os,json
from pathlib import Path
from unittest.mock import patch
import desk

class Checks(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name).resolve()
        self.src=self.folder/'my project'
        self.src.mkdir()
        self.copy=self.folder/'trial'/'project'
        self.copy.mkdir(parents=True)
        self.name='one.py'
        (self.src/self.name).write_text('first')
    def test_data_uri(self):
        self.assertTrue(desk.allowed(b'// check for ;base64, here'))
        self.assertFalse(desk.allowed(b'data:image/png;base64,abcdefghijk'))
    def test_snapshot(self):
        for name in ['.env','api-token.txt','secrets.json','opencode.json','bad.js','large.md','data.txt','AGENTS.md']:
            (self.src/name).write_bytes({'large.md':b'a'*65537,'bad.js':b'x'*1201,'data.txt':b'\0'}.get(name,b'ok'))
        os.link(self.src/'bad.js',self.src/'also.js')
        (self.src/'node_modules').mkdir()
        (self.src/'node_modules/app.js').write_text('skip')
        originals=desk.snapshot(self.src,self.copy)
        self.assertEqual(set(str(k) for k in originals),{'AGENTS.md','one.py'})
        (self.copy/self.name).write_text('second')
        self.assertEqual((self.src/self.name).read_text(),'first')
    def test_approval(self):
        originals=desk.snapshot(self.src,self.copy)
        (self.copy/self.name).write_text('second')
        (self.copy/'new.py').write_text('new')
        desk.apply_changes(self.src,self.copy,originals,lambda _: 'yes')
        self.assertFalse((self.src/'new.py').exists())
        self.assertEqual((self.src/self.name).read_text(),'first')
        desk.apply_changes(self.src,self.copy,originals,lambda _: 'APPLY')
        self.assertEqual((self.src/self.name).read_text(),'second')
        self.assertEqual((self.src/'new.py').read_text(),'new')
        self.assertEqual((self.copy.parent/'originals'/self.name).read_text(),'first')
    def test_stale(self):
        originals=desk.snapshot(self.src,self.copy)
        (self.copy/self.name).write_text('second')
        def change(_):
            (self.src/self.name).write_text('owner')
            return 'APPLY'
        desk.apply_changes(self.src,self.copy,originals,change)
        self.assertEqual((self.src/self.name).read_text(),'owner')
    def test_excluded(self):
        (self.src/'big.md').write_text('a'*1300)
        originals=desk.snapshot(self.src,self.copy)
        (self.copy/'big.md').write_text('changed')
        (self.copy/self.name).unlink()
        desk.apply_changes(self.src,self.copy,originals,lambda _:'APPLY')
        self.assertEqual((self.src/'big.md').stat().st_size,1300)
        self.assertTrue((self.src/self.name).exists())
    def test_menu(self):
        with patch.object(desk,'choose',return_value=self.folder),patch('builtins.input',return_value='Test project'):
            self.assertEqual(desk.project('1',{}),self.folder)
            self.assertTrue(desk.project('2',{}).is_dir())
        with patch('builtins.input',return_value='1'):
            self.assertEqual(desk.project('4',{'recent':[str(self.src)]}),self.src)
    def test_clone(self):
        self.assertEqual(desk.clone_url('https://github.com/user/repo.git'),('user','repo'))
        for url in ['file:///C:/test','https://github.com/a/b/../x','https://example.com/a/b']:
            with self.assertRaises(ValueError):desk.clone_url(url)
        with patch('builtins.input',side_effect=['https://github.com/user/repo','cancel']),patch.object(desk,'choose',return_value=self.folder),patch.object(desk.subprocess,'run') as command:
            desk.project('3',{})
            command.assert_not_called()
    def test_permissions(self):
        for mode in ('Review','Sandbox','Direct'):
            cfg=desk.profile(123,mode)
            self.assertEqual(cfg['default_agent'],'plan')
            self.assertEqual([x['effect'] for x in cfg['permissions'] if x['action']=='edit'],[] if mode=='Review' else ['ask'])
if __name__=='__main__':unittest.main()
