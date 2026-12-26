# Expert checkpoints and token usage

Open a change in Agent Traffic. The Developer clock starts after setup. At 90 minutes Desk records a checkpoint on the server even with the page closed. The Developer keeps working up to 120 minutes, subject to the 150-minute overall job limit. Time spent waiting for you or the Expert counts against the remaining time. You can also ask for help earlier if checks repeat.

## During development

1. Preview the Expert request. Check the goal, permitted and changed filenames, tool counts, failures and measured widths. These observations summarize up to the most recent 8 MB of Developer output. Repetition is a warning, not proof of failure.
2. Optionally add up to 500 characters of relevant context. Exclude secrets. The Desk does not automatically send source, screenshots or raw logs. Review the exact text before consenting to a subscription request.
3. Review the advice. Confirm forwarding separately. The gateway adds it once to the next admitted local model request if the same Build, files and approval are still valid. Check the delivery status. An already running generation cannot receive it.
4. Previews expire after ten minutes. Refresh a stale preview before sending. If files change after sending, the advice may become stale and cannot be forwarded. No permissions or deadlines are extended.

## After a Developer timeout

Choose **Preview final Expert review** on the timed-out attempt. The Expert is asked to identify uncertainty and suggest a short restart brief with a measurable test. A filename change does not establish what code was implemented. A passing browser call may check only the initial state.

For example, verify that dragging increases the actual width and usable label space, then restores the original width on reverse drag. Checking the original width repeatedly cannot prove this.

Use the reviewed guidance in a new change only after confirming the starting folder contains the desired edits. The assessment never approves, delivers, restarts or marks a Build verified. A previously accepted unverified run retains its status. One live submission and one final submission are available per attempt. A failed submission is not silently retried.

## Accounting and checks

Expert time includes reported calls for the selected request across attempts. Token totals use the reported total or input plus output. Reasoning tokens are already part of output. Missing usage makes the count partial. Local inference is separate. This is not a subscription balance or cost estimate.

Run `python -B -m unittest discover -s tests` and, on Windows with the browser kit and Edge installed, `node tests/advice.cjs`. These checks use simulated replies and do not spend subscription usage. Deploy the server and web assets together while idle. Existing jobs cannot acquire the new gateway mid-generation.
