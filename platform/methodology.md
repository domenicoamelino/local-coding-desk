## What ran

On 17 December 2026 the UM870 used Ollama 0.40.6, OpenCode 2.4.5, the existing loopback admission gateway and a temporary Bubblewrap home per task. The two fixtures were a Python invoice calculation and a CSV order import pipeline. Each started with failing tests in its own orphan worktree. Staged originals served as the baseline. No hosted inference was used by the benchmark agents.

Each candidate received three local lookup calls with IDs 71–73, temperature zero, then two standalone OpenCode sessions. The sessions used the same prompts, command restrictions, 32,768-token allocation and eight-minute limit. These were small fixtures. Context allocation was checked through Ollama, without filling all 32K tokens. The coding sessions used model defaults for sampling. Transfers overlapped some sessions. Load times include filesystem caching. Prompt rates use the first call and output rates use the median of three calls. Different tokenizers, cache reuse and very short responses make these rough indicators.

## Score out of 100

The weights were proposed before execution. The detailed rubric was set during analysis. Treat the scores as a comparison of these runs, with no statistical confidence implied.

- Correctness earns 3 points per group. Invoice groups cover the base API, percentage endpoints, ordinary rounding, very large integers and invalid ranges. CSV groups cover duplicate totals, parsing with whitespace and quoting, aggregate output, bad quantities or empty keys and malformed column counts.
- Completion earns 12.5 per task with the full external and local checks green, original test methods preserved by syntax tree, added tests, clean exit and a successful agent test run.
- Tool reliability earns 5 for three correct lookup calls, proportionally, and 5 per task times the fraction of tool events completed. Provider retries count as unsuccessful events. A shell invocation can complete with a failing test. No calls earn zero for that task.
- Repair earns 5 per task with observed failing and passing test output and passing independent verification.
- Time earns 5 per completed task multiplied by the fraction of its 480 seconds left.
- Memory earns 5 times 9.41 GiB divided by the estimated footprint, capped at 5. Ollama size was used except for Gemma, where the system-wide graphics reading is a conservative proxy. This component is approximate.
- Code hygiene earns 1 per task for original tests retained and extended, 1 for parseable source with changes, and 0.5 for a clean nonempty git diff --check.

Only first attempts count. Supplemental repeats used identical prompts and fresh worktrees. Agent-edited unit suites cannot establish correctness alone. Test expectations also need review. The independent scripts ran inside the sandbox and are inaccessible to the agent during coding. This pilot does not establish safety for hostile repositories.

## Inspect on the UM870

From ~/ai-coding/platform run python3 measure.py and python3 scoring.py. See ../benchmarks/b for the numeric logs and worktrees. The model order is 0 Qwen3 14B, 1 Qwen3.5 9B, 2 Qwen3.5 27B, 3 Qwen3-Coder, 4 Gemma and 5 Devstral. The last digit is 0 for invoice or 1 for CSV. For example, git -C ../benchmarks/b/4-0/tree diff displays the first Gemma invoice patch. Each run directory includes prompt, events, err, result and check files. The benchmark launcher is separate from the Phase 2 default launcher.
