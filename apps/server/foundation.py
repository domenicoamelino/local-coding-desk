"""Local Coding Desk MVP.1 configuration preflight. No listeners or model calls."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
POLICY = {
    "plan": "owner",
    "dependencies": "owner",
    "preview": "owner",
    "database": "owner",
    "cloud_transfer": "owner",
    "images": "owner",
    "commit": "owner",
    "push": "owner",
    "sync_pairing": "owner",
    "conflicts": "stop",
    "host_changes": "owner",
    "primary_checkout": "read-only"
}
LAYOUT = ("projects", "workspaces", "runs", "state")
TOOLS = ("git", "python", "node", "playwright", "chromium", "docker")
ROLES = ("expert", "developer")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "Duplicate configuration key")
    return data


def keys(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "Expected fields: " + names)


def positive(value, upper):
    require(type(value) is int and 0 < value <= upper, "Integer outside supported range")


def label(value):
    require(type(value) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,119}", value),
            "Use a short identifier, without credentials")


def validate(cfg):
    keys(cfg, "schema site expert developer resources storage approvals capabilities")
    require(type(cfg["schema"]) is int and cfg["schema"] == 1, "Unsupported schema")
    require(cfg["approvals"] == POLICY, "Owner controls cannot be changed in a profile")
    label(cfg["site"])
    expert, dev, resources = cfg["expert"], cfg["developer"], cfg["resources"]
    keys(expert, "provider model reasoning max_reviews")
    require(expert["provider"] in ("codex_interactive", "openai_api", "local"), "Unknown expert")
    require(expert["reasoning"] in ("low", "medium", "high"), "Unknown effort")
    positive(expert["max_reviews"], 2)
    keys(dev, "provider model endpoint context output")
    label(expert["model"])
    label(dev["model"])
    require(dev["provider"] in ("ollama", "compatible"), "Unknown developer")
    positive(dev["context"], 1048576)
    positive(dev["output"], dev["context"] - 1)
    keys(resources, "integration min_available_mib heavy_slots")
    positive(resources["min_available_mib"], 1048576)
    positive(resources["heavy_slots"], 1)
    require(resources["integration"] in ("standalone", "smartinis"), "Unknown integration")
    endpoint = dev["endpoint"]
    require(type(endpoint) is str and endpoint.isascii() and all(32 < ord(c) < 127 for c in endpoint),
            "Expected an endpoint without whitespace")
    url = urlsplit(endpoint)
    require(url.hostname and url.netloc and url.path == "/v1" and not url.username
            and not url.password and not any(ch in endpoint for ch in "@?#\\")
            and (url.port is None or url.port > 0) and
            (url.scheme == "https" or (url.scheme == "http" and url.hostname in ("127.0.0.1", "::1"))),
            "Use HTTPS or a loopback HTTP endpoint ending in /v1 without credentials")
    if resources["integration"] == "smartinis" or cfg["site"] == "um870":
        require(resources["integration"] == "smartinis" and endpoint == "http://127.0.0.1:11435/v1",
                "Shared host requires the SMARTINI gateway")
        require(resources["min_available_mib"] >= 8192, "Below shared host minimum")
    caps = cfg["capabilities"]
    require(type(caps) is list and all(x in TOOLS for x in caps) and len(caps) == len(set(caps)),
            "Unknown or duplicate capability")
    keys(cfg["storage"], " ".join(LAYOUT))
    dirs = list(cfg["storage"].values())
    require(all(type(v) is str and re.fullmatch("[a-z][a-z0-9_-]{0,47}", v)
                and not re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]", v) for v in dirs)
            and len(set(dirs)) == len(dirs), "Storage must use distinct portable child names")
    return cfg


def load(file):
    return validate(json.loads(Path(file).read_text(encoding="utf-8-sig"), object_pairs_hook=unique))


def snapshot(cfg):
    # Version pins are inputs to a future run, never executable authorization.
    instructions = {}
    for role in ROLES:
        f = ROOT / "agents" / role / "AGENTS.md"
        instructions[role] = hashlib.sha256(f.read_text(encoding="utf-8").encode()).hexdigest()
    value = {"profile": validate(cfg), "instructions_sha256": instructions}
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return {"fingerprint": hashlib.sha256(raw).hexdigest(), **json.loads(raw)}


def initialize(cfg, directory):
    snap = snapshot(cfg)
    dest = Path(directory).expanduser().resolve()
    require(dest.parent.is_dir() and not dest.exists(), "Use a new folder under an existing parent")
    require(not dest.is_relative_to(ROOT), "Keep runtime data outside this repository")
    dest.mkdir(mode=0o700)
    for name in cfg["storage"].values():
        (dest / name).mkdir(mode=0o700)
    with (dest / "foundation.json").open("x", encoding="utf-8") as out:
        json.dump(snap, out, indent=2)
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "doctor", "init"])
    parser.add_argument("--config", type=Path, default=ROOT / "config/standalone.json")
    parser.add_argument("--data-root", type=Path)
    args = parser.parse_args()
    cfg = load(args.config)
    result = {"profile_valid": True, "site": cfg["site"], "fingerprint": snapshot(cfg)["fingerprint"]}
    if args.command == "init":
        require(args.data_root, "Specify --data-root for init")
        result["created"] = str(initialize(cfg, args.data_root))
    elif args.command == "doctor":
        names = ["opencode", "codex", "npm", *cfg["capabilities"]]
        result.update(host=platform.system(), python_version=platform.python_version(),
                      on_path={n: bool(shutil.which(n) or (n == "python" and shutil.which("python3"))) for n in names},
                      deployment="not attempted", cloud="not contacted")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError) as exc:
        sys.exit("Preflight failed: " + str(exc))
