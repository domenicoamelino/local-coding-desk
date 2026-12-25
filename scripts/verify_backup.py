"""Check a private MVP.1 snapshot in place. Does not extract any files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def digest(stream):
    h = sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(block)
    return h.hexdigest()


def verify(root):
    metadata = json.loads((root / "snapshot.json").read_text(encoding="utf-8"))
    archive = root / "installation.tar.gz"
    with archive.open("rb") as file:
        observed = digest(file)
    expected = (root / "SHA256SUMS").read_text(encoding="utf-8").strip()
    if observed != metadata["sha256"] or expected != observed + "  " + archive.name:
        raise ValueError("Archive checksum mismatch")
    count = 0
    with tarfile.open(archive, "r|gz") as source, (root / "members.sha256").open(encoding="utf-8") as manifest:
        for entry in source:
            if not entry.isfile():
                continue
            with source.extractfile(entry) as stream:
                line = digest(stream) + "  " + entry.name + "\n"
            if line != manifest.readline():
                raise ValueError("Member checksum mismatch at entry " + str(count + 1))
            count += 1
        if not count or count != metadata["files"] or manifest.read(1):
            raise ValueError("Incomplete manifest")
    return {"regular_files": count, "skipped": len(metadata["skipped"]), "sha256": observed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    try:
        print(json.dumps(verify(parser.parse_args().snapshot), indent=2))
    except (OSError, KeyError, ValueError, tarfile.TarError) as error:
        parser.exit(1, "Verification failed: " + str(error))
