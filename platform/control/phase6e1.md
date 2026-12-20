# Phase 6E.1 operator guide

## Run a team task

1. Open SMARTINI’s Coding or the OpenCode project conversation. Select the intended isolated project and review its memory.
2. Ask for a team run. For example, in a disposable project use `team mixed unittest: Create only /task/twice.py and /task/test_twice.py. Implement twice(n) returning n times 2. Include unittest tests for zero and negative integers.`
3. For complex requests, specify exact method and route, parameter names, behavior and negative cases. If needed, put each of these on a separate line with comma-separated values after the label, for example `Plan files: api.py, ui.tsx`, `Plan fields: occurrences` and `Plan terms: rollback, leap year`.
4. Read the owner page. Check project, file scope, memory, test suite, Architect and validator before confirming once. No model can confirm for you.
5. Follow Monitor workflow and expand Architect. Inspect the proposed steps, checks, reasons, timing and any second attempt. A second rejection stops development. Clarify the request and submit for fresh approval. The adaptive profile may use another Architect for a retry.
6. Review actual changes and test evidence. The plan gate checks a proposal. It cannot guarantee implementation correctness or confine edits by itself. Existing workspace isolation, approval, test and review controls remain necessary.

## Reproduce in a matching staging checkout

1. Back up the existing control directory and state. Use the pre-6E.1 platform with the existing local model gateway and resource guard. This incremental bundle needs that installation.
2. From platform/control inspect platform.patch, run `git apply --check platform.patch` and then apply it in staging. Copy the supplied new Python files into that directory. Keep state and credentials private.
3. Run each test_*.py with python3 -B. For model trials use a fresh staging state directory. Existing benchmark records are reused. Run bench_arch.py with model tags as arguments, then bench_plan_gate.py with the same tags. Prefix a tag with + for thinking mode or review: for the adversarial audit in bench_plan_gate.py. Run audit_shipping.py and report_arch.py. Schedule serially with an idle editor.
4. Only activate when there are no running or paused jobs. Restart only the user coding manager, run smoke.py and check authentication, manager health and model routing. Use an owner-approved disposable task before wider use. To revert while idle restore the backed-up control code and restart the manager. Do not replay old approvals.

## Evidence

Three synthetic tasks per mode cover recurring dates, ledger validation and concurrent enqueueing. Scores use text matches for requirements (30), architecture (20), literal API entries (20), repository use (10), scope and safety (10), tests (5) and elapsed time (5). Structured runs supply expected files and API entries. Their pass count reflects first-attempt deterministic checks at benchmark time, before independent review. Samples mix cold and warm starts. The HTTP probe checks only the web root during baseline trials. The initial review experiment and revised audit use different prompts. The shipping audit uses a separate scenario. A small sample cannot establish a general reliability rate.

## Selection and limits

The recommended mixed and adaptive Architect uses Qwen3.5 35B in standard mode with independent Gemma 4 26B review. The adaptive replan can use Qwen3-Coder 30B. Selecting gemma retains the Gemma Architect with a separate Qwen3-Coder review. That validator rejected both valid renewal controls, so expect more false alarms. Model files must already exist. Resource guard refusal stops work.

In the table, contract indicates a structured trial, trailing 0 denotes standard mode and 1 denotes extended reasoning. A score measures coverage and speed. It is not a success rate. The 35B renewal plan used an annotated field instead of a standalone identifier. Gemma accepted the ledger and questioned the enqueue migration. This left one of three standard 35B plans accepted on the first attempt through both checks. The validator can be overly conservative. Only the standalone tests have labeled outcomes. No model is trusted to grant operational permissions.

## Preflight

The initial synthetic preflight failed file scope twice. The final generator instructs the model to emit relative paths and strips one literal /task/ prefix before validation. It still rejects traversal and unrelated paths. The original benchmarks predate that prompt adjustment. The repeated isolated preflight passed after one replan. No project edits were made by the preflight. Use preflight_arch.py on an idle staging host with the two models installed.
