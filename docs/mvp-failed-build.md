---
layout: default
title: Review a failed Build
---

# Review a failed Build

[Agent Traffic](mvp-traffic.md) · [Settings](mvp-settings.md)

If verification stops, keep the current request open. **Retry from original source** deliberately excludes partial edits. For an implementation worth keeping, use the following path.

1. Open **Application preview** and inspect the captured frames. The frame selector opens saved screenshots, including failed attempts where a capture exists. Click the image to enlarge it. No project code runs in the Desk page.
2. Select **Prepare failure review**. The Desk checks the approved proposal, scope and output inventory. An eligible resize attempt can run an additional isolated browser replay on the server. No cloud request is sent by this button.
3. Inspect the diagnosis and the exact text. Infrastructure, interrupted development, application failures and suspected test mismatches need different responses. A selector timeout alone does not establish a test defect.
4. Only if the summary is appropriate, authorize **Send to Expert**. Failed checks cannot be accepted by the controller. An Expert revision can produce a new proposal in the same workflow. Permission to share text does not authorize edits.
5. Check the prior attempt ID, approved files, original requirements and every proposed assertion. A corrected test requires your approval of the new Build. Review local image permission and any return to the laptop separately.
6. On the new attempt the runner captures the original baseline before restoring eligible edits into the new sandbox. It verifies source and parent hashes, the parent approval and the actual file set again. The old implementation and reports stay in their original run folder. A changed parent stops restoration.
7. Review the new independent tests before authorizing a final Expert decision. Expert acceptance still requires passing evidence. The owner can separately acknowledge unverified work. [Optional development sync](mvp-sync.md) can return unverified files separately to the paired laptop.

## Scope of recovery

- Planning for laptop folders can include a short list of relevant DOM or CSS names and possible widths derived from source. Inspect these hints in the text preview. They are candidates, not proof of rendered geometry.
- Automatic correction currently targets two opposing horizontal drags with numbered width checks. The proposal keeps the distances, requirement numbers and required width difference. It requires a missing original handle and a successful developer replay with simple selectors. The independent measurement checks the candidate handle near its right edge. Results require owner review.
- The Gantt measurement uses the rendered row boundary and a temporary long label in the existing flex layout. The temporary probe is removed before screenshots. It checks expansion, restoration and alignment. It cannot certify every timeline operation. Other applications can require different geometry checks.
- Continuation supports in-scope edits with an unchanged file set. Creation and deletion plans do not automatically inherit earlier outputs. Existing decision and retry limits still apply. Incomplete evidence, changed files, repeated failures or an exhausted decision budget can stop recovery.
- Preview frames stay on the private server. Do not share reports containing private project details.

## Operator verification

Deploy the matching server directory, including recovery.py and resize.cjs, browser-kit/run.mjs and WebUI files together. Keep the existing Chromium profile. Back up the service code and private state before reloading the idle Desk. For disposable local verification run the following from the repository root with the browser kit and Edge installed.

```sh
python -B -m unittest discover -s tests
node tests/drag.mjs
node tests/resize-probe.cjs
node tests/traffic-ui.cjs
node tests/project-choice.cjs
```

A successful web health check does not guarantee local inference is available. If model loading is stuck, preserve the current job and investigate the model gateway and host before retrying.

A label can grow less than the column. The recovery preview flags partial gains so the reviewer can check for a text width cap even when the basic expansion check succeeds.
