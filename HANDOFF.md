# Restart here · Peers after G.8

## Where we stopped

The goal is a reliable local coding assistant with one natural-language request, visible tool calls, two collaborating roles, project-level edit consent, bounded recovery and functional questions only. The owner values reliability over speed and wants to run real acceptance tests personally. The current version runs on a Windows PC. The remote machine supplies Gemma. SMARTINI’s remains independent and must retain its workload protections. No automatic Git commits, pushes, service changes or transfers to the original project.

This is the **G.1–G.7 implementation after the G.8 field test**, with portable configuration and installation. G.8 did not pass. The Settings request ended idle with broken JavaScript. No repair, approval or new attempt was made during the export. Do not treat the dashboard label as acceptance.

## Restart checklist

1. Read README.md, docs/setup.md, docs/architecture.md and Peers.md. Use this checkout as the development source. On an existing PC leave any old session directories intact. Run Setup.cmd and Check connection.cmd. Confirm the selected host before sending project data.
2. Run the offline suite and verify_workflow.py using the documented prerequisites. The latter uses real OpenCode, Edge and scripted responses. A passing simulation does not establish model reliability.
3. Review private evidence from the owner if available. The project is separate from this repo. Use a copy of the clean baseline for a new acceptance run or a copy of the failed snapshot to reproduce the syntax problem. Keep the saved original and failed snapshot immutable. Never copy a launcher profile or grant database into the project.
4. Address the orchestration failures below before repeating the field test. Keep the recovery general purpose. Avoid supplying the model with a hand-crafted implementation plan for Gantt.
5. For a new trial choose AUTO only after reviewing the commands and source. Capture the workflow, activity and engineering logs and the last verified file state. Do not transfer a failing result.

## Why this architecture

- The earlier SMARTINI’s five-role team over-asked about technical details and repeatedly restarted work. A separate Codex CLI trial did not remove local-model tool and edit failures. Those server stacks and early pilots are outside this checkout.
- Use OpenCode's primary Tech Lead and one Developer at a time. Both use Gemma 4 26B with a 262144-token input context setting, 8192 response limit and no fixed session request count. A large window did not prevent malformed calls, oldString mismatches, output truncation or very slow prefill. Model comparisons and Muse Glimmer are parked.
- Earlier milestones added SSH and Windows copies, model and tool checks, Supervisor monitoring, the two role prompts, direct Lead editing, evidence capture, bounded read coaching, Windows power requests and session-level AUTO grants. The G changes added workflow identity, handling for stale reads, Lead wake-ups, guidance, recovery history and owner confirmation. Keep these controls intact.
- The intended contract is a confirmed tool result for each action. A text statement about starting a tool is only an intention. The watchdog is deterministic. A short coaching call may use the same local model.

## G.8 field evidence · 22 December 2026, local PC time

The functional request was a toolbar gear, Settings dialog, background color picker, immediate preview, Apply with persistence across reloads, Cancel restoring saved appearance and Reset restoring the original. Preserve Gantt functionality and avoid technical questions.

| Time | Recorded outcome |
|---|---|
| 19:15–19:20 | Developer added the gear and dialog to index.html. A project check exited 0. Lead stopped after a missing handoff. |
| 19:28–19:38 | Owner requested a new Developer. Lead read the HTML and delegated CSS. Developer added a background variable and preview styling. Lead again stopped on a missing handoff. |
| 19:47–19:51 | Owner requested another Developer with guidance. An initial missing handoff was followed by a confirmed child assignment for assets/app.js. |
| 19:53 | Intermediate checks passed before the final JS edit at 19:53:46. Operation 680 was followed by auto-10, node tools/check.mjs, exit 1. Unexpected end of input at line 1441. An invalid native tool call was blocked. |
| 19:56 | Lead recognized the error and announced takeover. Request 36 returned no tools. The Supervisor displayed Review required. |
| 20:02–20:09 | Owner selected Retry differently. Lead read app.js, ran node --check assets/app.js at 20:09:29 and reproduced the same error. A ten-line read followed. |
| 20:14 | Request 39 used 65585 prompt tokens and took about 301 seconds. A disconnect was recorded. Request 40 took about 23 seconds. Both returned zero tools despite action checks. |
| Last observation | Idle, Review required, three changed files. No further JS edit, successful post-edit check, repair assignment or browser acceptance. |

The Lead claimed a literal fragment containing “fu ... n+” from an abbreviated diff was in the file. A direct search found no such fragment. Treat confusion between summarized evidence and source as a hypothesis. The exact missing syntax still requires a source comparison. Do not restore an entire file from model memory. The observed preview updated a swatch and Cancel closed the dialog. Full-page preview and rollback remain unverified. Verify the default color against the original computed style.

## Next engineering work, in order

1. **Reproduce the false review state offline.** Add a test with a completed edit, failed command and a Lead response announcing future work with zero tool calls. Inspect workflow.py tick, engineering.py checks and peers_inference.py action handling. Distinguish an informational chat from an implementation request. A failing relevant check must stay visible and unresolved even when a model turn succeeds.
2. **Require evidence for a handoff.** Match a subagent tool event to a real child and its assignment. A self-wait, missing delegation or promised takeover with no action should trigger a bounded recovery in the same workflow. Preserve existing manual holds, user cancellation, pending approvals and denial handling. When retries run out, show the concrete blocker and a useful owner choice. Never silently expand scope.
3. **Improve source fidelity.** Clearly mark truncated diffs, avoid combining snippets from different files and require fresh numbered lines or a verified checkpoint before modifying source. Inspect the final lines and diff against the last checked revision. Keep edits small and reject stale ranges. Preserve unrelated project initialization and data.
4. **Separate validation from narration.** Track checks by revision and purpose. A different successful shell command cannot erase a failing check. Require post-edit syntax and project checks plus independent browser evidence for the UI. A successful process exit does not prove a feature works.
5. **Measure latency and recovery.** Compare prompt size, first-token delay, generation rate, tool count, disconnects, retries and actual file changes. Inspect the approximately 300-second disconnect before changing timeouts. Avoid repeated whole-file reads. Distinguish active prefill from a stalled generation. Keep the same model per task and the host reserve.
6. **Run a clean owner-led field test.** Check original appearance, open/close, live preview, Cancel, Apply, reload, reset, invalid stored preferences and existing task/milestone interactions. Record autonomous success separately from owner-guided recovery. No project-specific shortcuts.

## Diagnostic map

- peers.py builds role permissions and handles tool translation. Tech-Lead.md, Developer.md and Lead-Coaching.md are operator-controlled prompts.
- turn.py, gemma_context.py and peers_inference.py own relay, model checks, streaming and action checks. coordination.py, lead_reads.py and engineering.py handle assignments, evidence and editing.
- peers_supervisor.py and workflow.py oversee liveness and request progress. Agent Traffic uses traffic.py and traffic.html. Check peers_limits.json before tuning. Defaults include 10-second heartbeats, a 310-second first-token threshold, 180-second generation stall threshold and 600-second progress review.
- Read engineering/assignments.jsonl, operations.jsonl, validation.jsonl, decisions.jsonl and snapshots.jsonl together with workflow.json and supervisor.jsonl. Compare times and validation after IDs. Use activity logs for provider requests and the read-only OpenCode database only if needed. Avoid logging private prompts to public issues.

## Validation boundary

The prior live two-file greeting smoke passed. The larger Gantt test exposed the failures above. During export the pinned installer, 107 retained and portability tests and a scripted real OpenCode/Edge recovery run passed on Windows. The separate dedicated Ollama profile has not been tested against live hardware. After Tailscale finished starting, the final checkout passed the protected SSH tunnel, model state and SMARTINI’s admission checks. No live inference or service change was requested during packaging. A clean second Windows machine remains untested. Recheck connectivity before the next live run. No production service restart is part of this procedure.
