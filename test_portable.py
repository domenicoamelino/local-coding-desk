"""Configuration and installer contracts for a second Windows PC."""
from pathlib import Path
import tempfile,unittest,json,hashlib
from unittest.mock import patch
import backend,peers_runtime,setup_peers,desk

class Portable(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.conf=Path(tmp.name)/'config.json'
        self.addCleanup(backend.load.cache_clear)
    def cfg(self,profile='smartini',host='alice@host.example'):
        self.conf.write_text(json.dumps(dict(profile=profile,destination=host)))
        return backend.load(self.conf)
    def test_missing(self):
        with self.assertRaises(RuntimeError):backend.load(self.conf)
    def test_destination(self):
        with self.assertRaises(ValueError):self.cfg(host='-oProxyCommand=calc')
    def test_invalid_profile(self):
        with self.assertRaises(ValueError):self.cfg('other')
    def test_dedicated(self):
        cfg=self.cfg('dedicated-ollama')
        self.assertEqual(backend.remote_port(cfg),11434)
        with patch.object(backend,'load',return_value=cfg),patch('subprocess.run') as cmd:
            peers_runtime.admit(False)
            cmd.assert_not_called()
    def test_guard(self):
        cfg=self.cfg()
        self.assertEqual(backend.remote_port(cfg),11435)
        with patch.object(backend,'load',return_value=cfg),patch('subprocess.run') as cmd:
            cmd.return_value.returncode=1
            cmd.return_value.stderr='memory reserve'
            with self.assertRaises(peers_runtime.AdmissionError):peers_runtime.admit(False)
            args=cmd.call_args.args[0]
            self.assertIn('StrictHostKeyChecking=yes',args)
            self.assertEqual(args[-2],cfg['destination'])
            self.assertIn('guard.admit(41000,512)',args[-1])
    def test_config_pinned(self):
        self.cfg()
        self.assertEqual(self.cfg('dedicated-ollama')['profile'],'smartini')
    def test_install_path(self):
        self.assertEqual(desk.EXE,setup_peers.ROOT/f'tools/opencode-{setup_peers.VERSION}/package/bin/opencode.exe')
