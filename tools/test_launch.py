import unittest
from unittest.mock import patch
import launch


class Controller(unittest.TestCase):
    @patch.object(launch,"run")
    def test_remote(self, run):
        launch.remote("owner@lab",["check"])
        self.assertIn("StrictHostKeyChecking=yes",run.call_args.args)
        self.assertIn("python3 -B tools/launch.py check",run.call_args.args[-1])
        for bad in ["-V","test;exit","user@-host","x y"]:
            with self.assertRaises(SystemExit):
                launch.remote(bad,["check"])
        launch.remote("lab",["install","foo;exit"])
        self.assertIn("'foo;exit'",run.call_args.args[-1])

    @patch.object(launch,"run")
    def test_clone(self,run):
        launch.remote("lab",["clone"])
        self.assertIn("git clone -- https://github.com/",run.call_args.args[-1])


    def test_owner(self):
        import chat
        form='<pre>Only sample.py</pre><strong>APPROVE</strong><input name="csrf" value="test">'
        with patch.object(chat.sys.stdin,"isatty",return_value=True), patch.object(chat.sys.stdout,"isatty",return_value=True):
            with patch.object(chat,"owner",return_value=(200,form,None)) as owner, patch("builtins.input",return_value="yes"):
                self.assertEqual(chat.review("/action/test"),"/action/test")
                self.assertEqual(owner.call_count,1)
            with patch.object(chat,"owner",side_effect=[(200,form,None),(200,"<h2>Queued</h2>",None)]) as owner, patch("builtins.input",return_value="APPROVE"):
                self.assertIsNone(chat.review("/action/test"))
                self.assertIn("csrf=test",owner.call_args.args[1])
                self.assertIn("decision=confirm",owner.call_args.args[1])
        with self.assertRaises(ValueError):
            chat.owner("https://example.org")
        self.assertNotIn(chr(27),chat.safe(chr(27)+"[31mHello"))

    def test_signed(self):
        import chat
        import tempfile
        import json
        import hmac
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d,patch.object(chat,"STATE",Path(d)),patch.object(chat,"exchange",return_value=(200,'{"reply":"status"}',None)) as ex:
            (Path(d)/"smartini.key").write_bytes(bytes(32))
            self.assertEqual(chat.ask("status","a"*64),"status")
            port,path,headers,raw=ex.call_args.args
            self.assertEqual(json.loads(raw)[2:],["status","a"*64])
            self.assertEqual(headers["X-Signature"],hmac.digest(bytes(32),raw,"sha256").hex())


if __name__=="__main__":
    unittest.main()
