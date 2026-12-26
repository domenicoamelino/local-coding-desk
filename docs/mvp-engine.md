---
layout: default
title: MVP.2 isolated development engine
---

# Run a coding job on a Linux server

[MVP.6E - Expert checkpoints and token usage](mvp-expert-intervention.md)

[Documentation home](index.md) Â· [Server preflight](mvp-foundation.md) Â· [Backups](mvp-recovery.md)

This milestone runs one local OpenCode Build agent over SSH. The laptop can disconnect after submission. The owner reviews the proposed scope and later checks the resulting files and browser evidence. For optional planning and review see the [MVP.3 Expert guide](mvp-expert.md). There is no public listener, laptop sync or automatic merge.

## 1. Prepare the host

Use a trusted Linux x86-64 account with Python 3.12, Git, Docker with BuildKit, systemd user services and an existing local Ollama-compatible endpoint. Docker access is privileged. Use a dedicated operator account. Run the following in a fresh clone of local-coding-desk on the server. Check that the user manager survives logout before relying on unattended runs.

```sh
id -u
docker version
systemctl --user status
loginctl show-user "$USER" -p Linger
python3 -B tests/test_engine.py
sh scripts/engine-build.sh
```

Use a non-root account. If Linger is off, arrange persistent user services with the administrator first. Building downloads pinned layers and dependencies and sets the private image tag lcd-mvp2:2.6.6. Review the build script and Dockerfile before authorizing downloads. The script sends a restricted build context and prints Node, Git, Python, OpenCode and Playwright versions. Keep runtime data outside the repository. Use a short local path without commas, on a filesystem that supports Unix sockets.

## 2. Choose the model and capacity policy

On the UM870 keep config/um870.json and the protected 127.0.0.1 port 11435 gateway. The existing Ollama alias qwen36-opencode:128k has num_ctx 131072 and num_predict 8192. Check the alias and the current workload on the model host.

```sh
ollama show qwen36-opencode:128k --parameters
ollama ps
free -h
```

For another host copy config/standalone.json outside the checkout. Select the ollama developer provider, a loopback HTTP endpoint ending in /v1 with an explicit port and a tool- and image-capable model with matching context and output limits. The same port must serve /api/ps. Enable git, python, node, playwright, chromium and docker in capabilities. Keep approval rules intact. Use your profile path instead of config/um870.json below.

The engine allows one heavy job per LCD_HOME. It waits up to five minutes for admission, checks RAM and resident models again before each request and refuses a different resident model or context. A cold start requires 32 GiB above the profile reserve (12 GiB on UM870). This is a conservative estimate. The gateway retains final control. The engine cannot reserve RAM against another service starting later. It never evicts models or changes SMARTINIâ€™s policy.

## 3. Review a proposed job

For the example use a disposable Git repository containing the committed contents of examples/engine/page at its root. If creating one, obtain permission for the local fixture commit first. No remote is needed. Use trusted synthetic files without credentials. For an existing committed fixture set repo to its absolute path.

```sh
umask 077
export LCD_HOME="$HOME/.local/share/lcd-engine"
repo="$HOME/desk-sample"
desk() { python3 -B apps/server/engine.py "$@"; }
desk plan "$repo" examples/engine/plan.json --config config/um870.json
```

On the staged UM870 installation use the src directory under ~/lcd-mvp2-7ff9b47 and export LCD_HOME="$HOME/lcd-mvp2-7ff9b47/jobs" instead. Recreate the shell function and environment when reconnecting.

The printed proposal contains a run ID, digest, pinned image, profile, instructions, prompt, tests, revision and hashes. Check every item. The engine exports only named regular blobs from Git HEAD. It excludes working tree edits, Git metadata and untracked files. Use at most 150 simple relative paths totaling 8 MiB. Only existing files listed in edit may change. The static entry point must be index.html. Adjust the example JSON for a different trusted fixture. Specify visible requirements and matching numbered browser assertions with independent expected values.

## 4. Authorize once and disconnect

Replace ID and DIGEST with the proposal values. Approval expires after 15 minutes. Image consent applies only to the selected local model. Use the first command when Chromium can use its own sandbox.

```sh
desk approve ID DIGEST --allow-local-images
```

On Ubuntu hosts that block nested Chromium namespaces, a **separate explicit decision** allows the alternative below for trusted synthetic pages only. Do not use this fallback on unknown or production code. Choose only one command per proposal.

```sh
desk approve ID DIGEST --allow-local-images --trusted-offline-browser
```

This option disables Chromium's internal sandbox in the browser container. The non-root container has no external network, no inference socket, no capabilities and a read-only project. The developer runs separately with a private copy, restricted tools and a model relay over a Unix socket. It has no shell or Git authorization. Node syntax and Python parsing checks run separately. No commands install project dependencies or start application backends.

## 5. Reconnect and inspect

```sh
desk status ID
cd "$LCD_HOME/runs/ID"
cat report.json
tail -n 20 events.jsonl
```

Look for owner_review, the changed file list, tests passed and receipt true. The model must read a random five-digit footer and describe a screenshot. That proves image delivery but does not guarantee every visual detail is correct. The independent browser replays the approved actions against a fresh page and compares initial style and pixels to the pre-edit baseline. The example must show Idle before Activate and Ready afterwards. Inspect evidence/runs/*/review.html with adjacent PNGs, browser/runs for agent checks, project for outputs and developer.log for activity. Protect these files and the private OpenCode database as source data. Retention is manual. Never publish run folders.

## 6. Stop or retry

Return to the source directory. Use desk stop ID for an active job. After an interrupted host or failed launch use desk recover ID only after systemd confirms the unit is inactive. It records interruption and cleans up matching containers. Use desk retry ID --config config/um870.json after a completed or recovered attempt. This creates a fresh proposal from the original committed source, preserves the old evidence and requires a new owner approval. If HEAD changed, plan again. No approval is replayed. Local requests are counted without a fixed request cap. A job has 120 minutes for the Developer and a 150-minute total job ceiling including resource admission, browser setup, independent verification and cleanup.

## UM870 rehearsal

The synthetic run took 392.83 seconds and 20 successful inference responses. Qwen corrected an invalid screenshot ticket and a misread code before passing. Only app.js changed. A subsequent offline replay rejected the unchanged fixture and accepted the edited copy. This exercises a static interaction, not a full application backend or concurrent production load.
