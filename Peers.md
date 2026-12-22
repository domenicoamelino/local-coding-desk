# OpenCode Peers on Windows

Double-click **OpenCode Peers.cmd**. Select a trusted local project and check the number of files copied. Choose **START** to allow both the Tech Lead and Developer to edit ordinary files throughout this session’s disposable copy, or **ASK** for per-edit review. Choose **AUTO** for the same folder edits plus individually selected checks. All three modes send relevant excerpts to Gemma on the configured SSH host. Press Enter to cancel. Hidden files, agent instructions, protected configuration and paths outside the copy remain restricted. The smartini profile uses the protected RAM gateway. No cloud model is selected. Verify that **tech-lead** is selected in OpenCode. Start a fresh chat for the new project.

## Autonomous mode

Choose a trusted project, enter AUTO and review the numbered checks for this temporary copy. Confirm once with ALLOW followed by the numbers separated by spaces. Press Enter to cancel. A fresh launch requires new authorization. The current session never inherits a permission change.

For Gantt, if 1 is node tools/check.mjs and 2 is node --check assets/app.js, enter ALLOW 1 2. Check the actual numbering first. The same grants cover both roles. The launcher prints the project check script with line numbers and escaped characters so you can review it. Only trust scripts that read project files as data. Node permissions are defense in depth, not a sandbox for malicious code.

The automatic runner supports exact Node syntax checks on selected existing .js, .cjs and .mjs files, plus a self-contained tools/check.mjs using the permitted Node built-ins. It uses a pinned Node executable, a clean environment, a 45-second timeout and temporary copies of supported inputs present at startup. No new files or dependency folders are automatically included. The project script cannot automatically load local helper modules or packages. The syntax check parses updated source without running it. The project check runs the reviewed code. These checks do not prove browser behavior.

If the reviewed script changes or disappears, the runtime hash changes, or a check uses an unsupported dependency, its automatic permission is revoked. Review any later prompt separately. New commands, npm, Python and other test suites retain existing approval or denial rules. Git, installation, original-file transfer and other controls are unchanged. START still asks about commands. ASK also asks about edits.

Agent Traffic shows the session mode and grant counts. Under Engineering evidence, Permissions shows approved checks, revocations and ordinary review patterns. Commands shows recorded results. The guarded relay runs these checks locally without granting OpenCode a blanket shell permission. Successful session results are recorded as validation events and may not appear as native OpenCode shell calls.

## One prompt

Describe the user-visible result, location and important constraints. For example:

> Add a Back button beside Fit timeline. Undo up to 20 changes one at a time, including task, milestone and duration changes. Restore the corresponding project data too. Keep existing features working.

You can also ask for a different feature. No special syntax, file paths or separate planning command is required. The launcher supplies no feature-specific technical plan.

## Watch and steer

- Tech Lead reads and searches the copy, explains the proposed increments and delegates one item to Developer. Check the visible plan and assumptions. The lead can ask a functional question. It can start delegating immediately. The plan itself is not a separate approval gate.
- The subagent entry opens the child session in OpenCode. The parent shows a waiting notice after a recorded launch. You can inspect actions, results and concise decision summaries. The two roles use different conversation histories with the same Gemma 4 26B model. Inference is serialized.
- Either role can propose a focused edit, a write or a line-range patch that is converted to a normal OpenCode edit. In ASK mode review each edit and deny unexpected changes. In START mode review the accumulated changes before transferring them. The Tech Lead can take over using those same permissions. Denied actions may require a new instruction.
- Both roles may request selected Node or Python checks. Review commands individually, including project scripts. These commands run on Windows with your account's access. A copy protects against ordinary accidental edits, not hostile project code. Use only trusted projects. Do not approve installs, Git operations or commands outside the project. Network tools and direct Git commands are denied by this profile.
- The Lead should inspect changes and run final checks. Check the actual tool outputs. A syntax check cannot prove UI behavior. Ask for the missing evidence if the summary is unclear. There is no automatic browser testing in this profile.
- Keep the same OpenCode session for follow-up requests. Exit OpenCode to review changes outside the chat. Press Enter to leave the original alone. Type **REVIEW** to compare. For each file type **APPLY** only if you intend to change the original. Existing originals must still match their snapshots. Deletions are ignored. No automatic commit or push.

## Watch the agents

Agent Traffic opens in your browser when OpenCode starts. If needed, use the local link printed in the terminal. Keep it private. Switch between Tech Lead and Developer, search by file, and select an event to inspect an assignment, tool result or report. Return to OpenCode for approvals. The live page has Supervisor controls. Only the saved snapshot is read-only. It shows recorded activity and decision summaries. On normal exit open the saved Agent Traffic.html beside the project folder. Treat it as private project data. The timeline keeps the last 400 tool and text records plus up to 150 control events.

An independent Supervisor polls every two seconds and logs a heartbeat every ten seconds without spending model tokens. A heartbeat confirms the monitor is alive. Look for actual output chunks, tool changes or test results to establish progress. After 90 seconds of quiet generation check the status. Quiet alone never cancels work. A pending command may need your approval.

## When progress stalls

**Tech Lead read recovery.** Agent Traffic shows Lead read review after two completed reads cover at least 85% of the larger requested range in the same file. The relay compares the last ten reads in this investigation. It keeps the latest source and omits identical duplicate outputs from the model input only. Lead read redirected means the proposed repeated call was withheld before execution. The Lead can choose a narrower range, another file, a search, a verified edit or an approved check. After a second rejected read, the next correction has no read tool. If the Lead continues to repeat, it reports a blocker instead of retrying indefinitely. New owner turns, edits, commands and delegations reset the read history. Existing permissions and non-read safeguards still apply. Launch a new Peers session for changes to take effect.

The monitor checks completed Developer tool calls between turns. At three overlapping reads it asks for a different action. At five it consults the Tech Lead using the assignment and recent tool metadata through the same Gemma connection. At eight it returns the blocker and preserves partial work for Lead review. Three identical non-read operations can also return control. Two blocked handoffs prevent another delegation until owner input. A claim of waiting without a confirmed handoff gets one correction attempt. If that fails, check the last report in OpenCode.

The consultation runs in sequence, without a second resident model. The separate Windows Supervisor can interrupt stalled OpenCode sessions. It cannot approve actions. Tune thresholds in peers_limits.json and guidance in Lead-Coaching.md before the next launch.

## Supervisor controls and F.8

Start a fresh launcher after an update. One private, password-protected OpenCode server and a Python Supervisor run on this PC for this launch. Keep the terminal open. The browser link is a private control link. Do not share it. The saved HTML has no controls.

1. Select the original trusted project, choose START or ASK and confirm the Tech Lead is selected. Wait for the Supervisor heartbeat.
2. Submit the Settings request once. Watch assignments, select a handoff for its recorded child events, and expand Changed files to see paths relative to the copy. A completed delegation alone does not establish feature completion.
3. Review any allowed command prompts in OpenCode. A pending permission or command suspends automatic interruption. The monitor cannot distinguish every pending tool from a permission wait.
4. Use **Return to Lead** to interrupt just the current Developer. Check for the interrupted event and the Lead report. Partial edits stay in the copy.
5. **Pause workflow** interrupts active work. **Enable resume** unlocks the relay. Give the Lead a new instruction to inspect progress and continue. **Stop workflow** locks this launch permanently. Exit OpenCode to review partial work. An interrupted tool may already have written changes.
6. Verify behavior yourself before REVIEW and APPLY. Exit the terminal normally to save the private archive. The session folder also contains supervisor.jsonl for heartbeats and interruptions. If the Supervisor is unavailable or interruption is unconfirmed, check OpenCode and avoid starting a second assignment.

The first-token window defaults to 310 seconds. The gateway can time out at 300 seconds. Waiting for the first token includes prompt processing. It does not prove a freeze. After output begins, 90 seconds of silence triggers a warning and 180 seconds triggers stall handling. A 600-second progress review alone no longer interrupts a streaming Lead. The Developer still has bounded handback rules.

When the Tech Lead hits a timeout, connection loss, incomplete stream or gateway 502/504 before delivery, Peers discards the undelivered response and retries inference once in the same session. Only older large read outputs are shortened for that retry. The full history stays on disk. A second transport failure pauses work. Check Agent Traffic, then enable resume and send an instruction if appropriate. Security checks and operator stops do not authorize a retry. The independent watchdog retains an additional 15 seconds of grace before a hard pause if the relay itself is unresponsive. Restart Peers for these settings to take effect. Existing copies remain in their session folders and are never automatically merged. File hashes reflect ordinary files up to 1 MiB. Progress detection is heuristic. The monitor checks for new regions, commands, results and changed file content. It does not evaluate functional correctness. Repeated assignments are checked for matching or nearly identical wording. A rephrased request may still repeat the same mistake.

## Scope and troubleshooting

The printed sessions/peers-…/project path is a new copy each launch. You can open its index.html in your browser. The existing snapshot filter skips hidden files, lockfiles, dependencies, unsupported formats, large files and some long lines. Text limit is 64 KiB per file and 1,200 characters per line. A skipped file may prevent proper tests.

Gemma can unload while you review a prompt. Peers checks capacity and automatically requests the same Gemma model and 256K context on the next inference. It checks the model digest again before releasing the response. A competing model, context mismatch or failed admission stops the turn. Wait until available and ask the Lead to resume from the last verified action. Never approve a duplicate edit just to restore an idle model. Do not restart SMARTINI's. OpenCode history is local. The printed activity JSONL contains request counts and tool metadata. Protect the project copies and history like source code.

Edit Tech-Lead.md and Developer.md beside the launcher to tune the roles for future sessions. These instructions are separate from the permissions in peers.py. Use a new session after changes.

## What was validated

A live disposable Gemma run with the Supervisor changed two authorized files and passed the fixed Node syntax check. The test permitted that exact check automatically. Interactive launches still ask about test commands. A separate live consultation used a simulated blocker. Offline replay of the Settings trace triggered the three, five and eight read thresholds. Edge checks covered the live and archived views, role switching, search, details and narrow layout. The interrupt checks used real OpenCode, a simulated stalled provider and disposable files. Edge triggered the manual return. The automatic case used a simulated quiet interval. Settings is reserved for E.5. Run python -B verify_interrupt.py with Playwright available for the integration checks. Run python -B verify_e_smoke.py only for an intentional Gemma test. For the current rollback instructions see the F.8 section below.

## Runtime discovery

Restart the launcher after an update. Peers prints the detected Node, Python and npm availability before OpenCode starts. It checks the inherited PATH, the standard Node installation and the existing Codex runtime. It changes only the child process environment. Node can be present without npm. No packages are installed. A cold start can add time after a long permission review. Look for cold_start or reload in the activity log. Test permission prompts and per-file transfer approvals remain separate.
## F.1–F.7 · How the agents work together

The Lead can delegate a focused assignment, investigate a failure, take over an edit or make a small change directly. A direct Lead edit is legitimate. In START, either role can edit ordinary files in the new session copy. In ASK, both use OpenCode edit review. Shell tests still require separate permission unless explicitly selected at AUTO startup. Only use trusted projects. Approving a project test runs project code with your Windows account. This is a working copy, not an operating-system sandbox.

### Evidence and handback

The launcher reads the current project's recorded OpenCode tools and checkpoints ordinary supported text files. At a handback it supplies recent Developer actions, the latest failure, attempted target, nearby source where available, command outcomes and a summary of actual differences. Nearby text is diagnostic only. Both agents can call inspect_evidence for developer, failures, commands, changes, permissions and assignments. The relay limits the size of that response. After a blocked assignment the Lead can take over with a verified edit and check the new result. A failed operation is not proof of a permission denial.

### Editing and permission boundaries

- Use insert_before or insert_after relative to a verified line. Use patch_lines for a short replacement or apply_patch for exact unified hunks in one file. Read the affected range first. The span must fit within 150 lines. Mismatches and ambiguous replacements must be corrected before applying.
- shell_edit runs a fixed isolated Python command on data supplied through standard input. It computes a replacement in memory. OpenCode performs the actual edit through the normal permission gate. Neither agent gets arbitrary Windows shell commands, a script interpreter for model code or direct writes to the original.
- In ASK mode the Lead may propose restore_checkpoint for a changed existing file. This proposes the original session-start text, not an automatic rollback. Check the full diff before accepting. A restore can discard other edits in that file. Checkpoints of intermediate revisions remain in engineering/checkpoints, indexed by snapshots.jsonl.
- The independent watchdog handles liveness and interruption. A deterministic guard in the local inference relay checks tool calls before delivery. It prompts for a real operation or blocker if the model claims it is waiting on a missing command. It checks matching command permissions, current changes and recent test results and limits correction attempts. This uses wording patterns and recorded events. It cannot certify every natural-language assertion or prove the feature works.

### Inspecting the run

Expand **Engineering evidence** in Agent Traffic. Choose Changes for source differences, Failures for errors and unsuccessful targets, Commands for exit codes and captured output, or Permissions for the profile's shell patterns. Open an assignment or event for recorded details. A successful command before the last edit does not validate the current code. Use the actual browser to check UI behavior.

The engineering folder beside project stores local, private JSONL records for requirements, assignment instructions, decisions, operations, changes, failures, validation, permissions and snapshots. Files appear as events occur. The folder also contains copies of supported source files. Keep it private along with the session archive. Historical events and tool outputs can be truncated in the browser. Evidence applies to one session. Plans are visible as Lead reports and decision records. There is no global project memory across new launches.

### F.8 · Independent trial

Close the old launcher and start OpenCode Peers.cmd again. Choose the original source folder for a from-scratch test. Choose AUTO, START or ASK and give the Tech Lead one functional request. Inspect any approval prompts. Check the diff and independently verify the feature in the disposable copy before REVIEW or APPLY. There is no automatic commit or push.

### Validation and rollback

Use python -B -m unittest -b test_engineering test_peers test_coordination for targeted checks. verify_takeover.py exercises real OpenCode with scripted model responses and synthetic files. verify_e_smoke.py is a separate live Gemma test. verify_interrupt.py uses the local Edge and Playwright setup. verify_evidence.cjs takes the saved takeover snapshot as a file URL. With Peers closed, use a separate checkout of a known good revision for rollback. Leave sessions and originals alone.

 
## Windows idle sleep

Start a fresh Peers launcher to load this change. The Supervisor requests system availability while an OpenCode session is busy or inference is active, including time waiting on an approval in a busy session. It releases the request on idle or exit. The screen may turn off and Windows can still lock. Check the Supervisor panel for "System awake requested" or "Idle sleep allowed". The request status is recorded in supervisor.jsonl. Acceptance by Windows does not guarantee every power policy will honor the request.

Use AC power and keep the lid open for unattended work. Modern Standby can end power requests on battery five minutes after the idle timeout. Manual sleep or closing the lid can override the request. This does not reconnect a broken SSH tunnel or resume an interrupted task automatically. No persistent power plan changes are made. See [Microsoft PowerSetRequest](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-powersetrequest).

## G · Supervisor recovery and owner guidance

Launch **OpenCode Peers.cmd** again for the updated controls. Select a folder and choose ASK, START or AUTO. Review any AUTO command grants. Keep the launcher open. In Agent Traffic, expand the request and recovery history. The Lead's numbered plan is a proposal. Files and command results are independent evidence. A successful command can be just a syntax check.

A stale patch can turn into a short read of the same approved file. No edit is applied by that conversion. A confirmed stalled generation, missing final report or recognized failed turn can wake the same Lead after idle verification. Two stale refreshes, two repeated-tool recoveries and one context recovery are allowed per blocker, subject to three automatic Lead wake-ups per request. A new checked file state can reset blocker counts. A slow active response alone, pending approval, manual pause, stop or cancellation does not trigger a retry.

* **Send guidance** while working queues one note for a Lead turn. At **Needs input**, read the issue and send your answer to resume. Handle permission prompts in OpenCode. Guidance cannot grant permissions.
* **Retry differently** requests a new approach. **Request new Developer** asks the Lead to delegate. **Start fresh Lead** creates one new chat in the same project copy. Follow the new session in OpenCode. Check the original chat before retrying uncertain delivery.
* **Review required** means the Lead returned a report. Verify behavior yourself. **Confirm complete** records your decision. It does not copy files, authorize a command or change Git history. Use the existing REVIEW and APPLY steps separately.
* Closing Peers ends supervision. The local session folder retains workflow.json and Agent Traffic.html for review. These contain prompts, guidance and project evidence. Keep them private. Saved pages cannot restart work.
