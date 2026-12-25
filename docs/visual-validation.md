---
layout: default
title: Smart Vision and completion checks
---

# Review a visual feature in OpenCode

The browser tool checks what the page actually renders. A completed tool call alone cannot unlock the visual acceptance option. The owner makes the final decision.

## Start before making edits

1. [Install the kit](browser-testing.md). After an upgrade restart only an idle OpenCode service. Run `opencode mcp list` in the project folder. Look for desk_playwright connected.
2. Use a clean, trusted test copy with synthetic data. Check `git status --short` and the selected commit. A baseline captures the page as it exists on disk or at the approved loopback URL. A dirty page can already contain the defect. Never reset a working project to create a reference.
3. Open **OpenCode Browser.cmd**. Enter the absolute project folder. Leave the URL empty for a static site. Review the project before typing YES.
4. For local vision use `minisforum/qwen36-opencode:128k`, select smart and confirm IMAGES. Only authorize a trusted local endpoint. The grant persists. For exploratory checks without screenshots leave the model blank.
5. Enter observable requirements separated by a vertical bar, for example `Preview changes | Save survives reload | Cancel preserves saved choice | Reset restores original | Existing task editor opens`. Choose a stable main surface selector such as `.app`, then the page path (normally /). Body styles are always captured. Set the allowed initial pixel difference to zero for exact comparison. If a button intentionally changes the initial view, choose a small owner-reviewed allowance. Computed styles must still match. Review the diff, even within budget.
6. The launcher records screenshots, styles, Git revision and dirty status before starting OpenCode. In a fresh Build session select the same model with /models. Ask for the change and a final evidence report. Leave requirements empty only for exploration. Previously stored grants and baselines may still exist. Review them with `node browser-kit/setup.mjs list`.

## Using the normal opencode command

With an existing authorized project and model, save this example as a JSON file outside the project. Adapt selectors and requirements to the actual page. Run the command from Local Coding Desk before launching OpenCode in the chosen folder.

```json
{"page":"/","width":1280,"selectors":[".app"],"maxChangedPercent":0,
 "requirements":["Preview changes","Save survives reload","Reset restores defaults"]}
```

```bat
node browser-kit/setup.mjs baseline "C:\Projects\Example" "C:\Tests\checks.json"
```

This replaces the active reference for that grant. Earlier reports remain local. The owner controls the baseline. Do not have a model replace it to clear a failure.

## Test behavior and review the result

Use one fresh call for final checks. For exploration use session start, continue and finish to keep the same page, including unsaved controls. A successful page stays available for five minutes between calls. Use the same OpenCode session, folder, model, viewport and path. A failure, restart or expired session may require starting over. Use reload to check persistence beyond closing a dialog. Reload alone does not prove a full browser restart.

A native confirmation must be declared on its triggering action. An undeclared prompt is dismissed and the run fails. For an HTML overlay use backdrop with its selector. Test both outcomes of a confirmation when relevant. Never remove a dialog to make a test pass.

```json
{"action":"click","selector":"#reset","dialog":{"type":"confirm","answer":"accept","message":"Restore?"}}
```

For final:true use a fresh page with the original path and width. Put the matching 1-based requirement number on each check, compare or restore assertion. Multiple assertions can cover one requirement. Restore compares the current page with the original after closing overlays. Layout, focus, dates and animations may also cause differences. Check the report for the cause. The tool checks coverage by number. The owner must check whether the assertion actually proves the requirement.

Only a passing, covered final run with an authorized image can issue a receipt ticket. The model calls desk_playwright_observe with the first image's five footer digits, the ticket and a concrete visual observation. A valid response establishes access to image pixels. It cannot prove the interpretation is correct. Tickets expire after ten minutes and are single-use. The report must say **ready for owner review** before accepting. A failed or missing receipt leaves the report incomplete. Open the reported review.html, examine original and current views, changed pixels, console issues and each assertion. Download a note for the owner. No note edits files, commits, pushes or deploys.

This gate controls the browser report. OpenCode can still end a conversation or overstate success in prose. Treat the report as authoritative for the tested snapshot. Repeat after further edits.

## Privacy and troubleshooting

Use only synthetic data. The local browser stores evidence under `~/.local-coding-desk/browser/runs`. OpenCode history can retain images and paths. Do not resume image-bearing sessions with another provider. Never share credentials or real data. A loopback URL alone cannot guarantee where a proxy forwards content. The server verifies the active model, session, project and endpoint. Smart sends up to two PNGs, full up to four, with a combined 2,500,000-byte limit. Final validation may resend a previously seen image for the receipt. Standard mode sends no images. Revoke with `node browser-kit/setup.mjs vision "C:\Projects\Example" off`.

To test in an isolated folder, from browser-kit run `npm.cmd test`, then `node verify-transport.mjs --mismatch` for the denial case. With an idle authorized local provider, run `node verify-transport.mjs --live minisforum/qwen36-opencode:128k --receipt` for a disposable visual challenge. A missing run.mjs or server.mjs means the checkout is incomplete. Restore the complete kit and its locked dependencies. Reconnect only when OpenCode is idle.


## Evidence and limits

On Windows the kit looks for Git on PATH, then checks GitHub Desktop's installed versions for its bundled Git. An unavailable revision is reported. The tool records the working page and Git metadata, without switching branches or rendering an older commit. Avoid starting from an already modified page when testing preservation. Capture a clean reference first and reuse it during repairs. New launcher requirements replace the active reference.

The final call allows up to 30 steps. Split larger changes into smaller, independently testable outcomes. A changing clock or dynamic content can make exact comparisons fail. Review intentional changes yourself. Do not have the model loosen the threshold. Only use the single-session review page for the snapshot it describes. Changing files after validation requires a new run.

The visual code is an observation check, not a security credential. It does not certify the accuracy of the accompanying prose or prove an adversarial client trustworthy. A screenshot receipt can never replace an owner decision.
