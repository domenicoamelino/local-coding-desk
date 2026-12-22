---
layout: default
title: Install Local Coding Desk
---

# Install and run

[Documentation home](index.md) · [Agent architecture](architecture.md)

## 1. Choose one server

The Windows app expects Ollama's native /api/ps and streaming /api/chat, tool calls, a model digest and the exact model tag **gemma4:26b**. The relay requests 262144 context tokens and up to 8192 generated tokens. Model memory and prompt time can be substantial. A generic OpenAI-compatible chat URL alone is insufficient.

### Existing SMARTINI’s / UM870

Use **smartini** for the existing shared server. Leave its services, routes and policies unchanged. This client requires the working private SSH account, its existing guarded gateway on remote loopback port 11435, and the same account's ~/planbuild-pilot/service.py exposing service.guard.admit. The launcher checks health and resources before the session and before cold loads. Inspect a refusal and wait for idle capacity. Never switch to the dedicated profile on this shared machine to bypass a refusal. Do not start a second Ollama daemon.

A clean Windows client needs no SMARTINI’s installation. This repository does not provision the shared gateway, meeting services or their guard. If building a new server independently, use the following supported alternative.

### Separate dedicated Linux machine

Use hardware with enough available memory for this model at 256K. Choose a trusted server dedicated to inference with SSH access and local port forwarding enabled. A private LAN or VPN is sufficient. Install [Ollama for Linux](https://docs.ollama.com/linux) using the official instructions. Check the [model listing](https://ollama.com/library/gemma4:26b). As the server operator, run

```sh
ollama --version
ollama pull gemma4:26b
ollama list
curl -fsS http://127.0.0.1:11434/api/ps
```

If no service is running, start `OLLAMA_HOST=127.0.0.1:11434 ollama serve` in another terminal first. Keep Ollama on loopback. Do not expose port 11434 publicly. See the [Ollama network guide](https://docs.ollama.com/faq). A response with an empty models array means the server is idle. A loaded different model or context blocks the client until it unloads. The **dedicated-ollama** profile uses port 11434 and has no SMARTINI’s workload protection. It retains the client permissions, model and digest checks. This profile requires a live test on your own hardware.

## 2. Prepare Windows

Use Windows 11 x64, a normal user account and a short local folder path. Install [Git for Windows](https://git-scm.com/download/win), [Python 3.12](https://www.python.org/downloads/windows/) with Tcl/Tk and PATH enabled, [Node.js 24](https://nodejs.org/en/download) including npm, and Windows OpenSSH Client from Optional Features. Install Edge for the optional dashboard automation. If your server uses Tailscale, sign this PC in to the same authorized private network.

Open **Command Prompt** and verify

```bat
git --version
python --version
python -c "import tkinter, sqlite3"
node --version
ssh -V
```

Use a dedicated key for the new PC. Check for an existing key first. Never overwrite one or copy private keys into Git. If needed, create a new key with `ssh-keygen -t ed25519`, install only its public .pub file in the remote user's authorized_keys through a trusted channel, and load a passphrase-protected key into your SSH agent. [Microsoft's key guide](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_keymanagement) covers this setup.

Replace alice@host.example with your actual account and private host. Verify the host fingerprint independently before accepting the first connection.

```bat
ssh -F none alice@host.example exit
ssh -F none -o BatchMode=yes -o StrictHostKeyChecking=yes alice@host.example exit
```

The second command must exit successfully without prompting. The client uses port 22, ignores SSH config aliases and disables agent and X11 forwarding. Use the same hostname or IPv4 address in both the test and configuration.

## 3. Install OpenCode and the local app

After the owner has published this revision, run the following from the parent directory. For an existing checkout containing Setup.cmd, skip clone and open its directory.

```bat
git clone https://github.com/domenicoamelino/local-coding-desk.git
cd local-coding-desk
Setup.cmd
notepad backend.local.json
```

Setup downloads @opencode/cli-windows-x64 2.6.6 from the npm registry, checks the pinned SHA-512 archive digest and SHA-256 executable digest, and installs only package/bin/opencode.exe below tools/opencode-2.6.6. A second run verifies the installed binary and preserves configuration. No Python packages are needed for ordinary use. A global OpenCode is ignored. Do not upgrade this binary in isolation. The launcher depends on its server API, tool schema and SQLite format.

Use exactly one of these JSON objects. Replace the sample destination. The file is local to this checkout and loaded once per launcher process.

**Shared protected server**

```json
{"profile":"smartini","destination":"alice@host.example"}
```

**Separate dedicated server**

```json
{"profile":"dedicated-ollama","destination":"alice@host.example"}
```

Open **Check connection.cmd**. It starts a temporary private tunnel, verifies model state and checks admission on the shared server. It submits no prompt. A successful idle check does not prove a large model can load. If SSH times out, check VPN status and retry the two SSH commands. If the check reports another model, wait. If configuration changes, restart the launcher.

## 4. Validate before using real work

Run from the checkout in Command Prompt. Use the same Python as Setup.cmd.

```bat
python -B -m unittest discover -b
python -B verify_autonomous.py
```

The second test uses real OpenCode, scripted model outputs and a synthetic project with narrowly scoped test permissions. To exercise Agent Traffic in installed Edge with real OpenCode and scripted responses, optionally install the browser driver locally.

```bat
npm install --no-save --package-lock=false --ignore-scripts playwright-core@1.62.1
python -B verify_workflow.py
python -B verify_interrupt.py
```

Expect passing assertions for recovery, owner guidance and confirmation. No browser binary download is needed with Edge installed. For a live inference test when the server is idle, run `python -B verify_e_smoke.py`. This authorizes a disposable two-file greeting edit and a fixed Node syntax check. Inspect both outputs and the logs. The test does not exercise Settings, long conversations or a real website.

## 5. Work on one project

1. Double-click **OpenCode Peers.cmd**. Pick a trusted source folder outside this checkout. Each launch makes a separate copy. Review skipped files. Text over 64 KiB, lines over 1200 characters, hidden paths, lockfiles and dependencies can be excluded. Limits include 3000 files and 64 MiB total.
2. Enter **ASK** for edit review, **START** for session edits in the copy, or **AUTO** for the same edits plus selected checks. For AUTO, read the numbered command list and any printed script before entering ALLOW followed by your chosen numbers. Numbers vary. Other commands still need review or are denied. A copied project is not a security sandbox. Never run untrusted project code.
3. In OpenCode check that tech-lead is selected. Try “Add a Settings button that opens a dialog. Keep the existing appearance unchanged. Verify opening and closing before reporting.” Watch the live URL printed by the launcher. Keep it private.
4. In Agent Traffic inspect assignment, changed files, commands and exit codes. A waiting message alone is insufficient evidence of delegation. Verify that tests ran after the final edit. If the agent needs help, send a short answer or request a new Developer. Check the history before repeating a command.
5. Open the copy and validate the feature. After leaving OpenCode, press Enter to keep changes in the copy only. Alternatively type REVIEW and review each diff before typing APPLY for that file. Backups of replaced files stay in the session. Git publication remains manual.

## Move to another PC

Clone the published repository or transfer its source through a private channel, then repeat setup, SSH enrollment and checks. Recreate backend.local.json privately. Do not move the tools, state or credentials folders. The selected application's Git repo and unfinished copy travel separately.

To resume unfinished work, copy only the chosen session's project directory to a private folder **outside** the new checkout. Exclude generated opencode.json, databases, secrets and logs. Preserve an untouched baseline. Select the migrated folder with Peers and use a new chat. It becomes the source for REVIEW and APPLY. Compare to the real project separately. Previous chat IDs, approvals, running tasks and authentication are never restored from a clone. Keep the old snapshot and evidence for reference.

## Documentation hosting

For GitHub Pages use the docs directory on main as the publishing source. The Markdown pages include Jekyll front matter. The repository home links to the local troubleshooting guide. Never publish an Agent Traffic snapshot or the runtime directories.
