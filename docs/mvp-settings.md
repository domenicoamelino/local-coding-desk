---
layout: default
title: Desk settings and storage
---

# Configure the private Desk

[MVP.6H - Expert budgets, editing and phone access](mvp-briefs.md)

[MVP.6D · New change and Continue / Fix](mvp-projects.md) · Reuse a project without choosing its folder again.

[Windows setup, pairing and execution monitoring](mvp-companion.md) · MVP.6C

[Installation](mvp-web.md) · [Laptop walkthrough](mvp-folders.md)

Open **Settings** in the paired browser. Review and save preferences before creating a new request. Keep the previous revision available for rollback.

| Section | What to check |
| --- | --- |
| General | Desk name and correction budget |
| Servers & connections | Check connectivity. Change the SSH alias and server directories through the laptop dialog, then relaunch. |
| Models & providers | Select the Expert and effort, and a local Developer profile with its verified context. Output is capped at 8,192 tokens. |
| Agents | Add role guidance of up to 900 characters per role. Restore a previous settings revision if needed. Base agent instructions and mandatory approvals remain in force. |
| Tools & runtimes | Enable installed tools. Disabling required tools blocks the corresponding operation. This panel does not install packages. |
| Permissions | Restrict cloud, Build, local images, file operations and delivery. Enabling a capability still requires the applicable approval. |
| Storage & workspaces | Inspect server paths, usage, free disk space, transfer state and cleanup controls. |
| Devices & sync | Check the connected laptop before requesting a return. |
| Usage & resources | Inspect host load, memory, GPU where available and reported Expert usage. Token counts are not subscription balances. |

## Server operator

Before starting the WebUI, install a private `$LCD_HOME/web/folder-profile.json` as described in [server setup](mvp-web.md). On the shared UM870 retain the protected gateway, one heavy job at a time and at least 12,288 MiB reserved. Do not point the shared deployment directly at Ollama.

The base Developer profile is available when installed. Optionally add `$LCD_HOME/web/models.json` with an object such as `{"qwen36-opencode:128k":131072}`. Check each installed alias using `ollama show MODEL --parameters` first. The mapping declares the context for selection. It does not configure Ollama or guarantee memory or image support. Prefer a small synthetic rehearsal after changing providers.

## Clean up safely

Copies live in `$LCD_HOME/copies/<copy>/source`. Builds work in `$LCD_HOME/runs/<job>/project`. Inspect the result, local backup and sync status before confirming removal of an individual server copy. Avoid discarding unfinished work. Automatic retention defaults to zero (disabled). A positive duration in days applies to synced copies only. Registered Git projects are outside this cleanup. Protect the private data directory, including account and device records.
