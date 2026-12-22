---
layout: default
title: Agents and supervision
---

# How one request moves through Peers

[Documentation home](index.md) · [Installation](setup.md)

## 1. Launch and isolation

OpenCode Peers.cmd starts peers.py. desk.py filters the selected source into sessions/peers-…/project. The launcher writes a temporary OpenCode profile, sets private XDG locations under state/desk and starts a password-protected local server. The live console attaches to that server. A new copy and fresh grants are created for every launch.

## 2. Two roles with one model

**Tech Lead** owns the original request, chooses an incremental plan, delegates a bounded change with a check, then reviews evidence. It can take over a repair. **Developer** works in a child chat with the same project copy and model. It reports edits, checks and blockers. The Lead should revise the next assignment from those results.

For example, a Settings feature might have one assignment to add the dialog, another to integrate styles and another for interactions. Verify that a real child launched, that its tool calls succeeded, and that behavior survived the change. A proposed plan or a polished report is insufficient.

Edit **Tech-Lead.md** to change sequencing and review criteria, **Developer.md** for execution and reporting, and **Lead-Coaching.md** for short recovery guidance. The coaching prompt uses the same model. Restart the launcher to load changes. Keep security rules in code. The role prompts cannot authorize new tools. Project AGENTS.md is separate from the launcher profiles.

## 3. Inference and evidence

OpenCode sends compatible chat messages to the local relay in turn.py. gemma_context.py and peers_inference.py translate them into native Ollama messages and tools. connection.py opens a loopback SSH forward. backend.py selects the fixed remote port. peers_runtime.py checks the protected server before initial use and cold loads. An idle unload can require a reload. The same tag, context and recorded model digest must still match. Model context, per-response output and request counts are different quantities.

coordination.py, lead_reads.py and engineering.py check actions, provide coaching, record snapshots and translate constrained edits. A stale patch can trigger a read before a new proposal. autonomous.py checks explicit grants and runtime and script hashes. recovery.py reads the local OpenCode database. activity.py records model timing and calls.

## 4. Supervisor and Agent Traffic

peers_supervisor.py runs an independent watchdog and connects to the OpenCode server. peers_power.py requests wakefulness during active work. workflow.py tracks one request, observes idle sessions and can deliver a bounded follow-up in the same project. peers_limits.json sets heartbeat and stall thresholds. Preserve manual stop, pending approvals and user cancellation when changing thresholds.

traffic.py and traffic.html provide a local browser view. **Send guidance** supplies context. **Retry differently** asks for a revised approach. **Request new Developer** instructs the Lead to delegate. Confirm the child appears in the activity stream. **Start fresh Lead** creates a new chat in the same copy. **Confirm complete** records the owner's assessment. It does not publish changes.

If the screen says Review required after an error, open the commands and changes. Match the last successful check to the last file edit. A syntax check does not exercise browser behavior. Closing the launcher stops the live monitor and leaves a private Agent Traffic.html snapshot. That page cannot resume a run.

## 5. Where to look

| Evidence | Local location |
|---|---|
| Request, status, guidance and bounded retries | sessions/peers-…/workflow.json |
| Role, active chat, power and progress | supervisor.jsonl inside that session |
| Assignment, decisions, operations, test results and snapshots | engineering/ inside that session |
| Edited files | project/ inside that session |
| Model latency, tool return and handoff events | activity/*.jsonl |
| Private OpenCode database | state/desk/data/opencode/opencode.db |

Keep all of these local. Avoid sharing screenshots containing session URLs, file contents or project paths.
