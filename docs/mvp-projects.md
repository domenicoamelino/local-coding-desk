---
layout: default
title: Persistent projects and changes
---

# Work on the same project again

[MVP.6H - Expert budgets, editing and phone access](mvp-briefs.md)

[MVP.6F - New changes, stopping and restarting](mvp-lifecycle.md)

[MVP.6E - Expert checkpoints and token usage](mvp-expert-intervention.md)

Use **+ New project** once to authorize a folder or select a registered repository. Use **+ New change** under its name for subsequent work. An accepted version can still be marked unverified. A synced label confirms delivery only.

## Your next change

1. Open Desk over [private HTTPS](mvp-https.md). Check **Settings → Devices & sync** on the paired Windows PC. Use the updated companion for folder projects.
2. Expand the project in the left rail. Select **+ New change**. A blank draft replaces the previous task. Check the project name above the empty prompt. Write one outcome and how to verify it. Choose **Allow redesign** only for intentional visual changes.
3. Click **Refresh folder**. When **Waiting for laptop approval** appears, use Alt+Tab to open **Refresh project snapshot** and review the upload on the laptop. The companion checks the original directory identity, scans the allowed source files and shows how many have changed. You do not need to browse for the folder again. A new snapshot is isolated from earlier versions. This sends files to your Desk server, without authorizing a cloud call.
4. When **Preview request** appears, click it. Ctrl+Enter also triggers the current action. If you already have a pending uploaded snapshot, the preview uses that snapshot. To include edits made since the upload, use **••• → Synchronize now** first. Registered repositories use their existing server revision and file contract.
5. Inspect the exact Expert preview, including context. Follow the existing sharing, Build, browser and delivery approvals. To take a finished version use **Accept changes and sync**. Check the [sync receipt](mvp-sync.md) and review the local diff. No automatic Git commit or push occurs.

For example, ask to add an Undo button next to Fit Timeline and retain the last 20 changes. After accepting and synchronizing, select that change, choose **Continue / Fix** and request keyboard support. A different feature belongs under **+ New change**.

## Continue a change

Expand the change title, then select the dated request to inspect its messages, attempts, checks, file counts and decision. The newest linked request appears first. Titles are shortened from your prompt. Drafts are held in page memory, separately by project and follow-up. Reloading clears unsent drafts.

- An unfinished version eligible for **Request changes** offers **Prepare correction**. Confirm the exact job. The existing proof, file scope and correction budget apply. A pending proposal may be withdrawn. Review the new proposal before authorizing a Build.
- For completed work, **Continue / Fix** links a new request to the selected thread. The new snapshot supplies the actual code. The earlier request and outcome supply context. This does not restore an old version.
- When there is outstanding work and no eligible correction, Desk asks before starting from the laptop. Cancel to resolve the outstanding version with its existing owner controls. Never assume unaccepted edits are on the laptop. Earlier conflicts stay attached to their own attempts.

## Project controls

**•••** opens project settings. Choose models, restrict tools, and record up to 600 characters of durable project instructions. Save before starting another change. Server permissions remain the ceiling. Turning off a required tool may prevent a Build. Pending runs keep their original approvals. Project model defaults are remembered after preview.

New requests use project memory but omit automatic summaries of earlier requests. Follow-ups include the previous goal, status and available check outcome. Review the content before sharing. Keep secrets out of memory. A registered repository does not automatically absorb uncommitted changes from a different checkout.

- **Synchronize now** uploads a fresh laptop snapshot. It never accepts a server result.
- **Change local folder** requires selecting and approving a new folder. Old attempts keep their original delivery targets.
- **Archive** hides the composer and moves the entry to Archived. Clear the checkbox to restore it.
- **Remove server workspace** opens Storage. Check the exact snapshot ID before deletion. Only eligible copies can be removed. Deleting a copy removes its associated history. Automatic retention skips the latest snapshot per project. Manual removal of the final copy removes that folder from navigation.
- When offline, explicitly confirm use of the last synchronized server snapshot. Unsynced versions are ineligible. On reconnection the companion checks the original receipt and directory before delivering. Resolve conflicts in Storage. No automatic merge occurs.

## Installation and migration

Deploy matching server Python files (including projects.py), web assets (including projects.js), and [companion](mvp-companion.md). Back up server source, private copy metadata and approval records before reloading the idle Desk. For script installations update scripts/companion.py and restart only the paired helper using the existing shortcut. Standalone users must quit the old tray process and update using the new installer on their existing profile.

The companion returns a keyed folder identifier derived from the normalized local path and filesystem identity. The raw path is not required for migration. Snapshots of the same directory on the same paired device are grouped. A matching display name alone cannot join projects. Other devices’ records stay read-only. Missing local mappings require authorization of a new snapshot. Preserve the laptop profile, server web/project-settings, copies, flows, expert and runs directories in private backups. Do not put these in Git.

The project workspace is a logical set of versioned snapshots. Build containers continue to work on isolated copies. Metadata links related requests without changing historical approval receipts.

## Regression checks

Run the following from the repository root with the documented browser dependencies installed. The browser test uses simulated routes and does not request live approvals.

```text
python -B -m unittest discover -s tests
node tests/projects.cjs
node tests/project-choice.cjs
node tests/traffic-ui.cjs
node tests/onboarding.cjs
```
