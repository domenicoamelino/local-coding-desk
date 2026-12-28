# MVP.6I · Developer profiles and Expert reviews

Select the project, choose **New change** and use the Developer selector beside the project name before previewing. The header shows the selected historical run. The composer chooses the next Developer. Creating the request remembers that selection. Corrections to the same Build retain its model. Previously registered profiles remain available.

| Ollama tag | Local validation |
| --- | --- |
| qwen36-opencode:128k | Playwright and Smart Vision |
| gemma4-opencode:128k | Playwright and Smart Vision |
| qwen3coder-opencode:128k | Text measurements and manual visual review |

For Coder, open **Attempts, timing and browser previews** and inspect screenshots before accepting. A passing independent check leaves visual review pending. Confirm your inspection and acknowledge the missing model receipt. Acceptance stays marked unverified. Automatic final delivery is unavailable. Separate authorized step copies remain possible.

## Server setup

Use the existing Desk installation and its resource gateway. Prepare Ollama aliases from installed qwen3.6:35b, qwen3-coder:30b and gemma4:26b using one Modelfile per alias. For example, from a private temporary directory on the Linux server:

```sh
printf 'FROM gemma4:26b\nPARAMETER num_ctx 131072\nPARAMETER num_predict 8192\n' > Modelfile
ollama create gemma4-opencode:128k -f Modelfile
```

With LCD_HOME set to the Desk jobs directory, back up web/models.json. From the repository run `python3 scripts/desk-profiles.py` to validate all three aliases against local Ollama. Add `--register` to merge them into the owner model list. This does not change the default, load weights or alter SMARTINI’s. Restore the backup to reverse registration.

## Review schedule

Open a change in Agent Traffic. The Developer clock starts after setup. At 30, 60 and 90 minutes Desk records a checkpoint on the server even with the page closed. The Developer keeps working up to 120 minutes, subject to the 150-minute overall job limit. Time spent waiting for you or the Expert counts against the remaining time. You can also ask for help earlier if checks repeat.

## During development

1. Preview the Expert request. Check the goal, permitted and changed filenames, tool counts, failures and measured widths. These observations summarize up to the most recent 8 MB of Developer output. Repetition is a warning, not proof of failure.
2. Optionally add up to 500 characters of relevant context. Exclude secrets. The Desk does not automatically send source, screenshots or raw logs. Review the exact text before consenting to a subscription request.
3. Review the advice. Confirm forwarding separately. The gateway adds it once to the next admitted local model request if the same Build, files and approval are still valid. Check the delivery status. An already running generation cannot receive it.
4. Previews expire after ten minutes. Refresh a stale preview before sending. If files change after sending, the advice may become stale and cannot be forwarded. No permissions or deadlines are extended.

## After a timeout or incomplete verification

Choose **Preview final Expert review** on the current unfinished change after the worker stops. The Expert is asked to identify uncertainty and suggest a short restart brief with a measurable test. A filename change does not establish what code was implemented. A passing browser call may check only the initial state.

For example, verify that dragging increases the actual width and usable label space, then restores the original width on reverse drag. Checking the original width repeatedly cannot prove this.

Use the reviewed guidance in a new change only after confirming the starting folder contains the desired edits. The assessment never approves, delivers, restarts or marks a Build verified. A previously accepted unverified run retains its status. One early submission and one submission per 30-minute window are available. When a new window opens, refresh any unsent preview. Missed reviews do not accumulate. A separate final assessment is available for blocked or incomplete attempts. A failed submission is not silently retried.

## Accounting and checks

The WebUI applies a 15,000-token allowance per change across planning, repairs, interventions and final reviews. Each send reserves the UTF-8 estimate plus 1,100 for CLI overhead and 700 for planning or 350 for reviews. A request that will not fit is refused before transmission. Reported usage replaces the reservation. Missing responses retain their estimate. An already running subscription response can exceed its estimate, so this is an admission budget rather than a provider billing cap. The separate per-prompt input setting still applies. No API billing fallback.

Healthy progress may produce CONTINUE without a handoff. For failed verification inspect the local preview for the failing stage and missing selector. A diagnostic does not launch a correction. For normal completed verification use the existing reviewed evidence submission. Each cloud message requires approval of its exact text. No review runs silently.

Expert time includes reported calls for the selected request across attempts. Token totals use the reported total or input plus output. Reasoning tokens are already part of output. Missing usage makes the count partial. Local inference is separate. This is not a subscription balance or cost estimate.

Run `python -B -m unittest discover -s tests` and, on Windows with the browser kit and Edge installed, `node tests/advice.cjs`. These checks use simulated replies and do not spend subscription usage. Deploy the server and web assets together while idle. Existing jobs cannot acquire the new gateway mid-generation.
