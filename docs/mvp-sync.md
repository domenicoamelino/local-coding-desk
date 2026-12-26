# Sync development changes to your laptop

[MVP.6D · New change and Continue / Fix](mvp-projects.md) · Reuse a project without choosing its folder again.

[Private HTTPS and Windows companion](mvp-https.md) · Open Desk without a daily SSH tunnel.

For projects paired with [Choose laptop folder](mvp-folders.md). Update the Desk server and restart the matching laptop launcher together while idle. Keep the launcher open. No new service is needed. Old Build approvals never authorize early sync.

## Decide what to do with a completed version

Open the paired request. The [workspace decision bar](mvp-workspace.md) identifies the completed job, changed files, measured behavior and any newer unapproved proposal. Check the job ID and laptop destination. If a newer draft exists, taking a decision withdraws it and keeps its ID in the history. An active Build cannot be replaced this way.

- **Accept changes and sync** closes the workflow and queues the displayed files for the paired computer. Confirm the file list and any deletions. The Desk checks the approved scope and current hashes again. No Expert request, Build, commit or push is made. Failed or incomplete checks require a separate acknowledgement and remain marked unverified. Missing approval, changed evidence or unsafe paths cannot be overridden.
- **Request Expert review** prepares a local preview. Use **Send to Expert** only after inspecting the text. A request for additional evidence may produce a proposal, which still needs approval. Optional geometry measurement is offered only for compatible single-click checks.
- **Request changes** records a correction within the existing scope and prepares a fresh proposal starting from the saved edits. This option is available for edit-only attempts within the retry budget. Review the new proposal before approving it.
- **Reject changes** closes the request without delivery. History remains available until explicit server cleanup. This does not roll back earlier laptop syncs.

After accepting, wait for **Laptop sync · synced**. Acceptance and file delivery are separate events. In case of conflict, use Storage to retry final delivery after reconciling local changes. If the private Desk restarted, close the previous launcher and reopen it using the same profile to obtain a fresh browser session.

## Choose when to receive changes

1. Open a paired request and check the laptop name and folder. **Show laptop path** requests the full path from the paired companion for display on your private server for one minute. It is excluded from Expert requests.
2. On each Build or correction, review the file list and select **Sync this Build after development** to receive unverified files. Leave it off for acceptance-only operation and select the separate return after successful tests option. Close local auto-run tools before receiving unverified code.
3. Once the Developer exits and the file set, scope and size pass inspection, the engine saves a manifest before syntax and browser tests. The companion polls roughly every three seconds. A failed test does not undo a transfer. Incomplete or out-of-scope output does not automatically transfer.
4. Check **Laptop sync** for the job, changes, last successful transfer and any conflict. Verify and Review still determine acceptance. Finish any pending transfer before approving the next Build. A disconnected laptop can reconnect through the same launcher and SSH profile.
5. For a saved attempt made before this update, open its existing request, inspect the changes and choose **Sync a copy without accepting**. Confirm the listed edits and deletions. This does not start a Build or send anything to an Expert.

## Protect your work

This is one initial upload followed by scoped returns, not continuous two-way mirroring. Each return compares touched paths with the last acknowledged version. Unrelated laptop files and Git metadata are left alone. New laptop edits are not uploaded automatically. Re-pair a fresh snapshot for a new request.

A conflicting local change stops the transfer. Preserve your edits elsewhere, reconcile the named file with the last synced version, then click **Retry after resolving conflict**. Check Settings if sync or file permissions were disabled. A correction cannot silently revert files outside its approved scope.

The launcher's private backup directory contains `backups/<copy>/<job>/` for early transfers and `backups/<copy>/accepted/` for final delivery. Read `manifest.json` and restore affected files from `original/` after saving your current work separately. Newly created files have no previous version. Writes are atomic per file. After a disconnect, restart the same launcher to resume. Never commit the device directory or backup files.

No sync action commits, pushes, runs the returned code or accepts the implementation. Server cleanup does not remove laptop backups.
