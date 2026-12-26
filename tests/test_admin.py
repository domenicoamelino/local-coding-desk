from pathlib import Path
import tempfile,unittest,sys,shutil
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import administration as a

class Admin(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        shutil.copyfile(ROOT/'config/um870.json',home/'folder-profile.json')
        for k,v in [('HOME',home),('STORE',home/'settings')]:
            p=patch.object(a,k,v)
            p.start()
            self.addCleanup(p.stop)

    def test_policies(self):
        for v in [dict(reserve=512),dict(output=12000),dict(corrections=20),dict(roles={'developer':'test'}),dict(endpoint='http://elsewhere')]:
            with self.assertRaises(ValueError):a.validate(dict(a.get(),**v))

    def test_history(self):
        v=a.get()
        v['switches']['delete']=False
        v['roles']['developer']='Test with keyboard too.'
        b=dict(value=v,version=a.settings()['version'])
        a.save(b)
        with self.assertRaises(ValueError):a.require('delete')
        with self.assertRaises(ValueError):a.save(b)
        self.assertEqual(a.get()['roles'],v['roles'])
        settings=a.settings()
        a.save(dict(restore=settings['history'][0]['id'],version=settings['version']))
        a.require('delete')
        self.assertEqual(a.get(),a.defaults())

    def test_models(self):
        with patch.object(a,'models',return_value={'sample:64k':65536,'unsupported':None}):
            v=dict(a.get(),developer='unsupported')
            with self.assertRaises(ValueError):a.validate(v)
            v.update(developer='sample:64k')
            a.save(dict(value=v,version=a.settings()['version']))
            cfg=a.base()
            a.configure(cfg,v)
            self.assertEqual(cfg['developer']['context'],65536)
            self.assertEqual(cfg['developer']['endpoint'],'http://127.0.0.1:11435/v1')

    def test_retention_consent(self):
        with self.assertRaises(ValueError):
            a.save(dict(value=dict(a.get(),retention=1),version=a.settings()['version']))
