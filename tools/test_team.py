"""Portable checks. No running host, weights or real workspace required."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'platform/control'))
import routing


class Profiles(unittest.TestCase):
    def test_planner(self):
        for profile in ('mixed', 'adaptive', 'gemma'):
            cfg = routing.route(profile)
            self.assertNotEqual(cfg['validator'], cfg['model'])
            self.assertEqual(cfg['model'], cfg['roles']['Architect'])
            self.assertEqual(len(cfg['roles']), 5)
        self.assertEqual(routing.route('mixed')['repair_model'], routing.CODER)

    def test_reject_settings(self):
        for key, value in [('Tester', 'unknown'), ('permissions', 'allow'), ('Developer', routing.G)]:
            data = json.loads((routing.HERE / 'roles.json').read_text())
            data['mixed'][key] = value
            with self.assertRaises(ValueError):
                routing.validate(data)

    def test_approval_changes(self):
        before = routing.route('mixed')
        changed = list(routing.PROFILES['mixed'])
        changed[3] = routing.Q if changed[3] == routing.G else routing.G
        with patch.dict(routing.PROFILES, mixed=changed):
            self.assertNotEqual(before, routing.route('mixed'))
        self.assertEqual(before, routing.route('mixed'))

    def test_workshop(self):
        for args, result in [([], 'WAITING'), (['--answer', 'double(n)', '--wrong-api'], 'FAIL'),
                             (['--answer', 'double(n)'], 'PASS')]:
            output = subprocess.check_output([sys.executable, '-B', str(ROOT/'examples/orchestration/walkthrough.py'),
                                              *args], text=True)
            self.assertIn(result, output)


if __name__ == '__main__':
    unittest.main()
