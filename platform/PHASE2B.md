# UM870 Phase 2B | Six local coding models

**Recommendation.** Pilot gemma4:26b for supervised development with a short limit on repeated rejected commands. Keep Qwen3.5 9B Q8 as the lightweight fallback and try Qwen3.5 27B as a read-only reviewer. No unattended default is established. The first-pass leader failed both supplementary repeats. No existing model or default profile was replaced.

| Ollama tag | First load s | First prompt tok/s | Median output tok/s | Approx GiB | Invoice s | CSV s | Score /100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| gemma4:26b | 10.6 | 126 | 36.07 | ~20.8 | 101 pass | 96 pass | 92.8 |
| qwen3.5:27b-q4_K_M | 70.5 | 84 | 4.77 | 17.46 | 401 fail | 389 pass | 68.1 |
| devstral-small-2:24b | 9.8 | 119 | 6.13 | 18.58 | 480 timeout | 440 pass | 67.5 |
| qwen3.5:9b-q8_0 | 36.7 | 267 | 9.12 | 9.41 | 117 fail | 347 pass | 65.9 |
| qwen3:14b | 30.0 | 143 | 9.25 | 13.57 | 119 fail | 129 fail | 34.6 |
| qwen3-coder:30b | 10.9 | 332 | 34.44 | 20.34 | 9 fail | 88 fail | 19.3 |

All 18 direct lookup probes passed. First prompt speed avoids warm-cache inflation. The agent sessions used the model after those probes. Gemma reported only 1.21 GiB in Ollama despite an 18 GB download and about 20.8 GiB combined AMD graphics memory in use. The proxy includes other graphics allocations and is not a per-process measurement.

## Findings

- Gemma passed 609 independent invoice checks and 11 CSV checks on its first attempts. In the repeats it repeatedly requested unapproved command variants on invoices and left a missing import on CSV. Both timed out. The original gemma4:26b-a4b-it-qat is a separate model and was preserved.
- Qwen3.5 27B passed CSV but lost invoice precision above the exact integer range of a double. The 9B variant passed CSV but rounded ordinary amounts incorrectly. The 14B model removed a rounding test and left a broken parser behind a separate totals implementation.
- Qwen3-Coder emitted a tool invocation as plain text and stopped. A separate 101-second invoice retry reached large-integer checks but failed them. The initial CSV implementation failed to trim keys.
- Devstral timed out on invoice after writing a test that rounded 7.5 down to 7. The final implementation still lost precision on large values. Devstral recovered from two failing CSV test runs and passed all independent CSV checks.

## Before unattended work

Use independent acceptance tests in a protected location, compare original tests before and after edits, stop after repeated identical denials and send exact failures to a fresh session. Run roles sequentially. A proposed split is Qwen3.5 27B for planning, Gemma for edits and a different model for test generation with deterministic checks deciding acceptance. Model-specific role performance and the repair loop have not been tested. OpenCode supports [agent model preferences](https://opencode.ai/docs/agents/). The pilot relay currently admits one selected model per launch, so switching roles across models still needs configuration and validation. No Phase 3 routes were added.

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
