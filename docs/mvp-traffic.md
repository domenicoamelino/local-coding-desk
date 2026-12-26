---
layout: default
title: Agent Traffic and plan recovery
---

# Monitor a request

[MVP.6F - New changes, stopping and restarting](mvp-lifecycle.md)

[MVP.6E - Expert checkpoints and token usage](mvp-expert-intervention.md)

[Open the Desk](mvp-web.md) · [Laptop projects](mvp-folders.md) · [Settings](mvp-settings.md)

1. Launch **scripts/Open Desk.cmd**. After a private service reload, close the old launcher and reopen it to establish a new browser session. Keep the same connection and laptop for pending deliveries.
2. In Run history, filter the latest 40 requests by project, goal, ID or state. Select a match. Keep the folder selector for new work separate from the history selector.
3. Read the goal, transfer state and Agent Traffic. The progress strip tracks Plan, Build, Verify and Review. Approval waits and failed attempts are separate from accepted results. A working snapshot alone says nothing about whether the model has started.
4. Expand **Attempts, timing and browser previews**. Each attempt has a job ID and a server project location relative to LCD_HOME. Finished-job time sums reported job durations including tooling. Expert time sums recorded calls. Neither includes your approval waits. Open **Local activity** for latest-job model requests, timestamps and stage durations. Times are only available where the runtime recorded them.
5. Inspect the final checks and screenshots. Previews are authenticated PNGs from completed jobs, including before, after and differences when available. They are static evidence. No project JavaScript runs in the Desk origin. Verify behavior outside the scripted checks separately.
6. Download JSON for analysis or TXT for reading. Reports include goals, decisions, timing, check results, evidence references and latest-job event metadata. Store them privately. Images and project source are not embedded. Download before removing a workspace.

[Review a failed Build and preserve edits](mvp-failed-build.md)

## MVP.5C Answer and resume

1. Open the existing request in Run history using the same paired laptop. Amber **Waiting for your input** means the Expert needs a decision. No model is working while it waits.
2. Enter a short functional answer (up to 600 characters) in the amber box. Example: “Let users drag the divider in either direction. Keep rows aligned and preserve the original appearance. Choose the technical details and test the result.”
3. Click **Answer and resume**. The Desk saves the clarification on the same request and prepares a local preview. Check the answer and filenames before consenting to **Send to Expert**. Never include credentials. No additional subscription call happens until you approve sharing.
4. Check the proposed files, requirements and tests before separately approving a Build. A reply is never permission to edit, delete, publish or return changes. The original decision budget still applies. Up to two clarifications are possible within that budget. A repeated question or exhausted budget requires a revised request.
5. The pulsing **LIVE** badge identifies the active model or local tool. The matching stage pulses during execution. Reduced-motion mode keeps a static highlight. Activity is polled, so very brief steps can complete between refreshes.

For laptop snapshots, the Desk suggests likely files using the goal, source filenames and common entry points. The Expert receives the approved inventory and can propose the smallest suitable changes. Suggestions do not grant edit rights. Registered repositories retain their existing scope.

### Test a drag interaction

Playwright moves the mouse from a visible selector’s center with the primary button held, then releases it. Use signed pixel offsets (maximum 800 per axis), keep the endpoint in the viewport and follow the drag with a numbered, measurable check. For example, on a synthetic 300 px column:

```json
[
  {"action":"drag","selector":"#divider","dx":60},
  {"action":"check","selector":"#column","property":"width","expected":"360px","requirement":1}
]
```

Deploy the matching browser-kit/run.mjs, schema.mjs and server.mjs with the server code. These modules mount read-only in browser containers. Run `node tests/drag.mjs` after installing the browser kit to verify a disposable resize and restore. Verify the actual project’s selectors, alignment and distances separately.

## MVP.5B live monitoring

The banner names the current actor. **Owner** means the next action is yours. **ChatGPT** appears during an approved Expert request. **Browser setup** runs locally before Qwen starts. **Develop** is OpenCode using the selected local model. **Verify** runs independent checks. **Stopped** means the job ended. A laptop copy reserved for a request is not a running model.

Open **Live Developer** to follow the most recent attempt. The owner browser polls every three seconds. The console displays up to 80 recent visible messages, completed tool calls, file paths, edit sizes, timings and errors from the last 1.5 MB of structured output. It omits hidden reasoning, raw tool arguments, file bodies and image data. Filtering and truncation reduce exposure but cannot guarantee removal of every secret. Keep the Desk private. Older plain-text logs cannot be replayed as structured events.

The resource strip reports the server load, available memory, GPU busy percentage where supported, resident model names and the meetings and RAM gateway service state. Active services do not establish that a meeting job is running. Prompt tokens are for the latest reported local call. Speed includes prompt processing and loading. A dash means no measurement. The last event age helps distinguish an extended model call from a stopped job. The previous attempts retain their own status and evidence.

### Browser setup on a Linux server

From the same Linux checkout as the service, set LCD_HOME to the existing private data directory. On hosts blocking Chromium namespaces in Docker, run:

```sh
python3 -B scripts/browser-profile.py
```

This downloads the Moby seccomp baseline and checks a pinned SHA-256 digest. For an offline install pass the path to the exact baseline JSON as the first argument. A changed upstream file stops installation. The generated profile is checked again by the runner. It permits chroot and limited clone/unshare flags for the browser containers, including independent measurements. It keeps internal Chromium sandboxing, dropped container capabilities, no external network, no new privileges and read-only project mounts. The Developer, Expert and other services keep their existing policies. To roll back, stop the idle Desk, restore the previous server source and move its private chromium-seccomp.json out of LCD_HOME. No Docker daemon or host security policy edit is required.

Before sharing a plan or correction and before standard Build approval, the Desk checks model availability, memory admission and an isolated browser launch on a synthetic page. A failed preflight leaves the request unsubmitted. It does not guarantee that the application itself will render. When a job is blocked before development, review the reported stage and resolve it before **Prepare fresh local retry**. A retry requires fresh owner approval. Do not send missing evidence to the Expert.

For a new test, launch the Desk again, choose a fresh snapshot and review the selected project. Leave synthetic trust off for real projects. Leave redesign off if you want to enforce original appearance checks. Do not approve an earlier proposal as well.

## If planning stops

- The Desk translates equivalent press key fields locally. Conflicting values, unrecognized operations and unsupported properties stop before development. A check must use an exact expected string. For example, check computed width against `320px` after pressing ArrowRight. A statement like “the column is wider” is not executable.
- **Import saved decision** reuses an existing response. If the checks cannot be safely normalized, inspect the proposed correction text. **Request one correction** consumes another subscription call only after consent. The Desk checks the returned file scope and requirements against the original. A second invalid response or interrupted correction stops the retry. Start a fresh request if necessary.
- At owner approval inspect edit, create, remove, requirements and assertions. If redesign is enabled, original style preservation checks are relaxed. If this is unintended, start over with redesign off. Never enable the synthetic browser fallback for a real project.
- **Refresh expired proposal for review** checks the source, draft and policy again. It issues a new 15-minute window. You must still approve development. A changed source requires a fresh snapshot.
- Review browser results and screenshots before sending a summary. Test user interactions that were not covered by the automatic assertions, such as a mouse drag when only keyboard resizing was tested. Never treat a successful plan as a completed feature.

## Installation update

Use the same revision on both machines. Back up the server source and private state, verify jobs are idle, deploy the complete apps/server directory including traffic.py and web/traffic.js, then reload only the private Desk service. The browser requires a fresh login after process restart. No change to SMARTINI’s, model endpoints or SSH routing is needed.
