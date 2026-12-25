import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/server"))
import foundation as api


class Foundation(unittest.TestCase):
    def setUp(self):
        self.cfg = api.load(ROOT / "config/um870.json")

    def test_examples(self):
        for name in ("um870", "standalone"):
            cfg = api.load(ROOT / f"config/{name}.json")
            self.assertEqual(cfg["site"], name)
            self.assertEqual(api.snapshot(cfg), api.snapshot(dict(reversed(list(cfg.items())))))

    def test_snapshot_is_detached(self):
        snap = api.snapshot(self.cfg)
        self.cfg["expert"]["model"] = "other"
        self.assertNotEqual(snap["fingerprint"], api.snapshot(self.cfg)["fingerprint"])
        self.assertEqual(snap["profile"]["expert"]["model"], "account-default")

    def test_policy_is_fixed(self):
        for key in api.POLICY:
            with self.subTest(key=key):
                cfg = dict(self.cfg, approvals={**api.POLICY, key:"auto"})
                with self.assertRaises(ValueError):
                    api.validate(cfg)

    def test_incompatible_values(self):
        for group, key, bad in [
            ("expert", "max_reviews", 3), ("expert", "api_key", "forbidden"),
            ("developer", "output", 131072), ("developer", "context", True),
            ("developer", "endpoint", "http://127.0.0.1:11434/v1"),
            ("resources", "integration", "standalone"),
            ("resources", "heavy_slots", 2), ("resources", "min_available_mib", 1),
            ("storage", "projects", "../repo"), ("storage", "runs", "state"),
            ("storage", "state", "C:\\work"), ("storage", "runs", "con")]:
            with self.subTest(field=key, bad=bad):
                cfg = {**self.cfg, group:{**self.cfg[group], key:bad}}
                with self.assertRaises(ValueError):
                    api.validate(cfg)

    def test_endpoint_rules(self):
        cfg = api.load(ROOT / "config/standalone.json")
        for value in ("http://remote/v1", "https://x:y@remote/v1", "https://remote/v1?token=x", "https://remote:99999/v1"):
            cfg["developer"]["endpoint"] = value
            with self.assertRaises(ValueError):
                api.validate(cfg)
        cfg["developer"]["endpoint"] = "https://example.invalid/v1"
        api.validate(cfg)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"key":1,"key":2}', object_pairs_hook=api.unique)

    def test_fresh_layout_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "data with spaces"
            dest = api.initialize(self.cfg, directory)
            self.assertEqual(set(x.name for x in dest.iterdir()), {*api.LAYOUT, "foundation.json"})
            marker = dest / "projects" / "existing"
            marker.write_text("owner")
            with self.assertRaises(ValueError):
                api.initialize(self.cfg, directory)
            self.assertEqual(marker.read_text(), "owner")

    def test_no_source_writes(self):
        with self.assertRaises(ValueError):
            api.initialize(self.cfg, ROOT / "must-not-exist")

    def test_doctor_is_offline(self):
        with patch("sys.argv", ["foundation", "doctor"]), patch("socket.socket", side_effect=AssertionError), patch("builtins.print") as out:
            api.main()
            self.assertEqual(json.loads(out.call_args.args[0])["cloud"], "not contacted")


if __name__ == "__main__":
    unittest.main()
