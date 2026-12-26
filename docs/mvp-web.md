---
layout: default
title: MVP.4 Private WebUI and ChatGPT
---

# Open the private development desk

[Private HTTPS and Windows companion](mvp-https.md) · Open Desk without a daily SSH tunnel.

For new or existing laptop projects follow the [folder walkthrough](mvp-folders.md) and [Settings guide](mvp-settings.md). The registered project workflow below remains available.

[Documentation home](index.md) · [Agent Traffic](mvp-traffic.md) · [Linux engine](mvp-engine.md) · [Expert contract](mvp-expert.md)

The browser connects to your own server over SSH. The server runs two separate OpenCode environments. The online Expert uses a ChatGPT subscription to interpret a brief and evaluate concise evidence. The offline developer uses the registered local model and browser tools. The PC-side Codex CLI handoff from MVP.3 remains optional. There is no API-key fallback.

## Daily use on Windows

1. Double-click **scripts/Open Desk.cmd** in your clone. Keep the console open. If a previous launcher is still connected, use that tab or close the old console first.
2. Check the ChatGPT status. When disconnected, click **Sign in with ChatGPT**, open the official OpenAI link and enter the temporary code on that site. Authenticate there. Never send anyone the device code. If required, enable device code authentication in your ChatGPT security settings. The desk will update when OpenCode finishes. See [OpenCode provider instructions](https://opencode.ai/docs/providers/#chatgpt) and [OpenAI authentication](https://developers.openai.com/codex/auth/).
3. Select an existing registered project, or expand **Create a project from a starter** and confirm the named local copy. Starters create a private shallow Git repository with no remote, sharing the initial test contract. No new commit is made.
4. Choose the Expert model. The registered project determines the local developer model. Describe a single small change compatible with the listed files and checks. For the demo, use “Clicking Activate should change Idle to Ready. Keep the existing layout and colors.”
5. Click **Preview Expert request**. Review all the text, including filenames and expected values. Check the transfer box and press **Send to Expert** only if it is safe to share with OpenAI. Usage counts against your account. The provider may add its own instructions. Screenshots, source files and runtime logs are excluded from the generated summary. Anything you type into the brief is included.
6. Read the resulting plan, file list, assertions and revision. Confirm local screenshot permission before **Approve Build**. Only for a trusted synthetic fixture on a host blocking nested sandboxing, separately opt in to the offline browser container. The Linux engine guide explains the tradeoff. An approval expires after 15 minutes. A fresh request needs fresh approvals.
7. Watch the stage strip and expand local activity. The server job survives browser disconnection. To return, relaunch and select the request in history. If a job is incomplete, inspect its checks before requesting a fresh local retry. A retry starts at the same committed source and needs another Build approval. It keeps the original Expert plan without another cloud planning request.
8. Click **Prepare review locally**. Select the layout and color measurement option only for a single-click test that should change text without changing layout. Inspect the new summary and separately authorize the review. The Expert may ask a question, propose a revision or accept the evidence. Acceptance means ready for owner review. No automatic application to the source repository, sync, commit or push takes place.
9. **Lock desk** ends the current browser session. **Disconnect** asks OpenCode to sign out of its dedicated ChatGPT account. Closing the launcher closes the tunnel and leaves the server account connected. Other owner sessions remain separate.

## Install on another server

Use a private, trusted Linux x86-64 account and the same source revision on both machines. Follow the [MVP.2 setup](mvp-engine.md) through image build and fixture preparation. Verify Docker, Git, systemd user services, Python 3.12+, the local model endpoint and SSH key authentication. Supply your own private profile and committed project. The following commands run from the Linux checkout.

```sh
umask 077
export LCD_HOME="$HOME/.local/share/lcd-engine"
mkdir -p "$LCD_HOME/web"
# Dedicated server only. For shared UM870 use config/um870.json instead in both commands below.
cp -n config/standalone.json "$LCD_HOME/web/folder-profile.json"
python3 -B tests/test_webdesk.py
python3 -B apps/server/webdesk.py register --register example "$HOME/desk-sample" examples/engine/plan.json config/standalone.json --trusted-fixture --starter
sh scripts/engine-web.sh
```

Use the two optional flags only on a trusted synthetic fixture. Omit both for ordinary registered projects. A starter must list every tracked file. Register only trusted paths and configurations. The operator sets eligible files and acceptance checks in the JSON specification. The browser cannot browse arbitrary host folders. Changing the goal does not rewrite the registered test contract. Choose a separate label for each contract. For a shared UM870 deployment use config/um870.json and its protected gateway.

On the owner PC verify the server host key and configure SSH key access. From the PC checkout run the following, replacing the host and the two paths relative to the remote home directory.

```sh
python scripts/open-desk.py user@server local-coding-desk .local/share/lcd-engine
```

For double-click use save the following as config/desk.local.json on the PC. This file is ignored by Git.

```json
{"host":"user@server","root":"local-coding-desk","data":".local/share/lcd-engine"}
```

The launcher starts the user service on demand, forwards loopback port 18746, obtains a one-use 90-second ticket over SSH and opens the default browser. A direct visit without a session shows a locked desk. Tickets expire after one use and browser sessions last up to eight hours or until service restart. Use a single trusted owner account per installation. Do not expose this port through a public reverse proxy or shared browser. Other local software on the owner PC and server must be trusted.

## Operations and privacy

- The private user unit is lcd-web4. Inspect with `systemctl --user status lcd-web4`. Stop with `systemctl --user stop lcd-web4` when idle. The launcher can start it again. It does not configure automatic startup at boot.
- Store LCD_HOME outside the checkout with owner-only permissions. The web/account directory contains OpenCode credentials and conversation state. Never publish or copy it into a project. Locking a browser does not erase account data. Protect backups accordingly.
- The online Expert has its own network-enabled runtime and a dedicated account mount. It never mounts the developer workspace. Its Plan agent is configured with denied tool permissions. The developer retains the engine’s local gateway, file permissions and separate offline browser. Never authorize publishing private text in a brief.
- Activity is polled locally. The dashboard lists the latest 40 WebUI flows. Expert decisions report the token fields provided by OpenCode. These are not a price or a subscription balance. A failed transfer can consume usage. The desk marks the attempt before sending and does not automatically resubmit it.
- Run folders live at LCD_HOME/runs/JOB. Inspect project, report.json and evidence/runs before accepting output. A failed or expired sign-in can be retried on the desk. If an Expert call fails, verify the account and selected model before starting a fresh request.
- This milestone supports the existing static web engine and predefined contracts. Arbitrary backend stacks and a public HTTPS endpoint are outside this release.

## Live validation

The owner signed in through OpenCode’s ChatGPT device flow. A synthetic app.js change required one local retry after a baseline path mismatch. The successful attempt took 104.81 seconds. Independent browser measurements found four visible elements, no changes to position, dimensions or colors and one expected text change. GPT-6.3 Astra accepted the summary. OpenCode recorded 3,660 input and 131 output tokens across the two subscription calls, with zero cache reads. This is one small rehearsal.
