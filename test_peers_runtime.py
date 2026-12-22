import unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
import peers_runtime as rt
import gemma_context as gc
import peers
class RuntimeTest(unittest.TestCase):
    def setUp(self):
        self.server=SimpleNamespace(activity=Mock(),resident=True,pinned_digest='abc')
    def test_idle(self):
        with patch.object(gc,'model_state',return_value=None),patch.object(rt,'admit') as guard:
            gc.ensure_model(self.server,123,gc.MODEL)
            guard.assert_called_once_with(False)
            self.server.activity.log.assert_called_once_with('reload',model=gc.MODEL)
    def test_busy(self):
        with patch.object(gc,'model_state',return_value=None),patch.object(rt,'admit',side_effect=rt.AdmissionError('memory reserve')):
            with self.assertRaises(rt.AdmissionError):gc.ensure_model(self.server,123,gc.MODEL)
    def test_version(self):
        with patch.object(gc,'model_state',return_value={'digest':'def'}):
            with self.assertRaises(rt.AdmissionError):gc.ensure_model(self.server,123,gc.MODEL)
    def test_wrong_model(self):
        with self.assertRaises(rt.AdmissionError):gc.ensure_model(self.server,123,'other')
    def test_race(self):
        with patch.object(gc,'model_state',side_effect=[None,ValueError('Wait for the other model or context to unload')]),patch.object(rt,'admit'):
            with self.assertRaises(ValueError):gc.ensure_model(self.server,123,gc.MODEL)
    def test_permissions(self):
        for name,agent in peers.profile(1)['agents'].items():
            rules=agent['permissions']
            self.assertTrue(any(r==peers.rule('shell','node tools/check.mjs','ask') for r in rules))
            self.assertFalse(any(r['action'] in ('shell','edit') and r['effect']=='allow' for r in rules))
    def test_healthy(self):
        with patch.object(gc,'model_state',return_value={'digest':'abc'}),patch.object(rt,'admit') as guard:
            gc.ensure_model(self.server,123,gc.MODEL)
            guard.assert_not_called()

