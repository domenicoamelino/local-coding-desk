import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_backup import verify


class Snapshot(unittest.TestCase):
    def test_verify_and_detect_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            file = root / "installation.tar.gz"
            content = b"example"
            with tarfile.open(file, "w:gz") as archive:
                item = tarfile.TarInfo("sample")
                item.size = len(content)
                archive.addfile(item, io.BytesIO(content))
            sha = hashlib.sha256(file.read_bytes()).hexdigest()
            (root / "snapshot.json").write_text(json.dumps(dict(files=1, skipped=[], sha256=sha)))
            (root / "SHA256SUMS").write_text(sha + "  installation.tar.gz")
            manifest = root / "members.sha256"
            manifest.write_text(hashlib.sha256(content).hexdigest() + "  sample\n")
            self.assertEqual(verify(root)["regular_files"], 1)
            self.assertFalse((root / "sample").exists())
            manifest.write_text("invalid\n")
            with self.assertRaisesRegex(ValueError, "Member checksum"):
                verify(root)
            file.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "Archive checksum"):
                verify(root)


if __name__ == "__main__":
    unittest.main()
