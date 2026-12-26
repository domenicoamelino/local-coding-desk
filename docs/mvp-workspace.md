# Local Coding Desk workspace

[MVP.6F - New changes, stopping and restarting](mvp-lifecycle.md)

[MVP.6E - Expert checkpoints and token usage](mvp-expert-intervention.md)

[MVP.6D · New change and Continue / Fix](mvp-projects.md) · Reuse a project without choosing its folder again.

[Windows setup, pairing and execution monitoring](mvp-companion.md) · MVP.6C

[Private HTTPS and Windows companion](mvp-https.md) · Open Desk without a daily SSH tunnel.

## Keyboard and layout

Press **N** to open New Project, **H** for run history or **/** to search the sidebar. Shortcuts pause while editing a field or using the project dialog. Escape closes the dialog or dismisses the narrow-screen sidebar. Use Tab to move to the terminal and arrow keys to scroll through its history.

The warm stone instrument layout keeps the model and telemetry bars above the scrolling workspace. The Task panel totals available file counts. The Live Stream panel shows the selected run’s console and displays a safety-orange cursor during activity. Narrow windows stack the panels. Hover over the metrics for SMARTINI’s service state and model speed.

## Start a request

1. Start **Open Desk.cmd** on the paired laptop. Leave the launcher running. The Desk is available through the private SSH tunnel. Use **Account** to sign in to ChatGPT if needed.
2. Select **+ New project**. Choose a laptop folder with the native folder picker, select a pending upload, or choose a registered project. A registered starter can make a separate project. Confirm exactly what will be uploaded.
3. Choose the Expert and Developer. Only installed Developer models with verified context profiles are selectable. The model controls above an existing run show its locked configuration and open the new request dialog. They never switch an active job.
4. Expand **Tools and permissions** to restrict file creation, editing, deletion or trusted browser fallback for this request. These restrictions cannot override server permissions. Configure runtimes and permission ceilings in **Settings**. Existing approval controls for sharing, local images, browser fallback, development and synchronization remain separate.
5. Describe one user-visible outcome and how to verify it. Choose **Preview Expert request**, inspect the text, and approve sharing only when ready.
6. Review the proposed files and tests. Expand the separate Build area. **Approve Build** requires confirmation of the displayed job ID. A new Build runs the local Developer, even if a previous implementation passed. Never choose it just to accept existing work.

## Monitor a run

The sidebar groups recent requests by project. Expand a project, filter by name, goal or request ID and select a run. The menu button collapses the sidebar. For completed paired snapshots the file tree compares the selected output with the original uploaded source. Green and red numbers count added and removed line occurrences. Reordered lines do not count. Binary files and files above 500 KiB show names only. These numbers are not a Git diff.

The top bar shows service state, GPU, available RAM, load, resident models and request metrics. Active services alone cannot certify inference. Speed includes prompt processing. The animated stage shows where the selected run is working. Expand **Live Developer** for the OpenCode feed, **Attempts** for timings and test captures, and **Application preview** for saved browser frames. No project JavaScript runs in the Desk. Download JSON or text for a local report.

## Finish without starting another Build

When a completed version is available, check the exact ID in the decision bar. A newer unapproved proposal stays separate. If the Developer is still active, wait for the attempt to finish. Do not start a second request to recover a missing result.

- **Accept changes and sync** confirms the listed edits, closes the workflow and queues delivery to the paired laptop. It never submits a Build. Failed checks require an explicit acknowledgement and remain marked unverified.
- **Request Expert review** prepares evidence locally. A separate confirmation shares it. When a preview already exists, use its existing controls.
- **Request changes** creates a proposal within the remaining correction budget for eligible edit-only runs. Approval is still required.
- **Reject changes** ends the request without further delivery. Earlier transfers remain on the laptop.

Wait for the laptop status to show **synced**. A local copy alone does not mean you accepted it. See [sync and conflict recovery](mvp-sync.md) and [failed checks](mvp-failed-build.md). No decision commits or pushes changes.

## Operators

Stage the matching server Python files and web assets together. Test with the server suite and run `node tests/project-choice.cjs` and `node tests/traffic-ui.cjs` from the checkout with the browser kit installed. Back up the current installation before reloading the idle Desk. Preserve the private job, profile, pairing and account directories. Reopen the launcher after a reload. Old tabs cannot approve new Builds without a fresh, job-specific confirmation. The service journal records the action route, workflow ID, decision and outcome without request text or credentials.
