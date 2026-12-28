---
layout: default
title: Start from a laptop folder
---

# Start from an empty or existing folder

[MVP.6D · New change and Continue / Fix](mvp-projects.md) · Reuse a project without choosing its folder again.

[Setup and sign-in](mvp-web.md) · [Settings](mvp-settings.md)

Use the same Desk revision on both computers. Install Python 3.12+ with Tk and OpenSSH on the laptop. Verify the SSH host key and configure key authentication first. On Windows, run `python -m tkinter` to check the native dialog support.

1. Launch **scripts/Open Desk.cmd** on the laptop after [configuring the server](mvp-web.md). Keep its window open. The browser uses a private tunnel on port 18746. The launcher pairs this laptop with the server and handles local file access.
2. Click **Choose laptop folder**. Create a new empty directory in the native picker or choose an existing small static site. Review the upload and confirm. Only mark your own disposable synthetic samples as trusted. Never mark a real repository as a test fixture.
3. Check the folder label and file count in the project selector. For a first exercise try “Create index.html with a visible Hello Desk heading, inline CSS and no external dependencies.” Leave redesign off to preserve an existing site’s appearance.
4. Preview the text destined for the Expert. Approve planning only after checking filenames and the request for sensitive details. Review the proposed creations, edits, deletions and browser checks. Reject unexpected scope. A blank site can start with a temporary HTML scaffold on the server.
5. Approve the Build, including local images if needed. Choose [development sync](mvp-sync.md) for early copies or select return after acceptance for verified delivery. Monitor the stages, open the test results and prepare the review locally. Approve the compact review separately. A proposed correction requires a new Build approval.
6. Choose **Accept changes and sync** yourself or use the Expert review path. After authorizing delivery, wait for **synced** in Storage. Open the delivered page locally and review the diff. Git remains under your control. Use **+ New change** under the project and confirm the refreshed snapshot.

## What travels

The launcher transfers a filtered source snapshot, up to 150 files and 8 MiB total. The supported types include HTML, CSS, JS, MJS, TS, JSX, TSX, JSON, Python, Markdown, MDX, text, common web images and fonts. A supported file type does not imply a working compiler or backend. Requests support up to 10,000 characters. Check the [Expert budget and draft editor](mvp-briefs.md) before sharing.

Git history, hidden files, dependencies and sensitive filenames are excluded or rejected. Avoid links and unusual filenames. Review the folder yourself because secrets embedded in ordinary files can escape detection. The server receives source files. The online Expert receives only the approved summaries. Keep screenshots local.

## Reconnect or recover

- If the laptop sleeps, reopen the same launcher and SSH alias. Pending returns wait for the paired device. Closing the browser alone does not stop a server job. For a held return use the retry control in Storage after checking the result.
- If a changed target conflicts, save the laptop edits separately, restore that target to its original state and retry. Alternatively keep your edits and start from a new snapshot. Never replace the selected directory while delivery is pending.
- The launcher prints the backup root. Under `~/.local-coding-desk/<connection>/backups/<copy>/<job-or-accepted>/`, consult `manifest.json` and `original/` before restoring affected files. Save current files elsewhere first. Review new files separately. Replacement is atomic per file. An interruption can leave a partly delivered tree.
- The local connection directory also contains device credentials and folder mappings. Keep it private. Server cleanup leaves laptop files and backups in place.

If Chromium cannot start its sandbox, follow the [browser profile setup](mvp-traffic.md) before retrying. The separate offline browser fallback requires explicit approval for trusted synthetic pages only. Do not disable sandboxing for an ordinary project.
