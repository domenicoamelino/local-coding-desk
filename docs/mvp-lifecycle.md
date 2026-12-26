---
layout: default
title: Change controls
---

# Create, stop and restart a change

## Start another feature in the same project

1. Expand the project and choose **+ New change**. A separate blank draft opens. If you have an unsent draft, confirm before discarding it.
2. Enter the feature in the bottom prompt. Keep **New change** selected. The Desk retains project settings and explicit project memory. It does not append recent tasks.
3. Choose **Refresh folder** if offered. Approve the laptop upload and wait for **Folder ready**. Refresh alone creates no request.
4. Choose **Preview request**. This creates a separate request in Plan. Check the goal before sharing. Confirm sending to the Expert only when ready. Build and delivery still require their own permissions.

To work on a previous request instead, open that specific row and select **Continue / Fix**. See [project and folder controls](mvp-projects.md).

## Monitor and stop

An orange dot, stage and elapsed clock identify active work even while you view another change. The project and change expand when work begins. A pending owner prompt is not a running model.

Choose **Stop** in the sidebar or beside the project heading and confirm. The Desk targets the selected worker and its browser or Expert client. It cannot recall data already sent, undo a transfer or guarantee that a remote provider stops billing immediately. Allow preflight and cleanup to finish. If Stopping persists, retry Stop. Frozen preserves partial edits and logs. A frozen change cannot approve a Build, send evidence or request a new transfer.

## Choose a starting point

- **Resume** reopens a waiting approval or question when possible. Interrupted execution uses a linked request with saved work and a progress note. It cannot restore a model process. Inspect the new preview and approve the next steps separately.
- **Restart · original** starts a linked plan from the original server snapshot.
- **Restart · latest** starts a fresh plan from the last approved attempt's saved files in a folder project. Incomplete or out-of-scope files may block this. Review the files and require tests. Registered Git projects use their unchanged registered revision. Use a paired folder for latest-file restarts.
- **Delete change** requires typing the request ID. It removes that request, its logs and its private workspaces. Other requests, your laptop files, the registered repository and Git history remain intact. Resolve pending transfers first.

After a restart the original attempt stays in history. Delivery remains subject to approved scope, file integrity and laptop conflict checks. No automatic commit, push or approval occurs.

## Regression checks

Run `python -B -m unittest discover -s tests` and `node tests/projects.cjs` with the Windows Edge browser kit. Deploy the server and web files together while idle. No new companion installation is required.
