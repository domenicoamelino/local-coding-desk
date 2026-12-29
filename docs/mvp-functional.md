# MVP.6L | Functional acceptance and private attention alerts

## Using the Desk

Start **New change** on a paired folder. Previous proposals and runs retain their contracts. This release targets standalone, offline index.html applications. Registered legacy Git fixtures use their existing checks.

1. Describe observable outcomes, limits and anything that must stay unchanged. Allow Node, Docker and Playwright for isolated discovery. The Expert preview can contain visible control labels, element IDs, storage key names and a short layout summary. Inspect it before sharing. Names can be sensitive. No browser storage values or screenshots are needed for planning.
2. Check the numbered requirements and ordered tests under Functional verification and the Build proposal. A valid plan has a numbered assertion per requirement. Reject an inadequate plan. A numbered check alone cannot prove semantic coverage.
3. Leave Automatic verification unchecked for exact-text reviews and individual Build approvals. Alternatively select it on a fresh proposal with no deletion, custom Expert instructions, early sync, final auto-sync or browser fallback. This grants same-scope corrections and sharing the approved goal, checks and structured evidence only for this change. Local model and image permissions are unchanged. The owner still approves the initial Build and delivery. A 30-minute intervention remains a separate exact-text decision.
4. Expand each requirement for attempt counts, first failing iteration and safe numerical differences. Inspect screenshots under Attempts. Pause automatic corrections to take over after the current action. Stop terminates the worker through the existing controls. The text-only model always needs owner screenshot review. Even a successful local browser run cannot issue a vision receipt for that model. An owner override remains explicitly unverified.
5. The private Telegram notification contains a generic reason and the Desk link. Return to the authenticated Desk to make a decision. A phone stays view-only.

## Execution

The browser reads a disposable copy using the existing sandbox, without external web requests. The pre-plan scan is best effort. Baseline capture before editing is authoritative. The approved contract is available to OpenCode via a fresh validate call with a single contract action. A separate browser replays the contract against the actual resulting page after syntax checks. The Developer cannot modify those assertions. The independent replay uses the original baseline. The Expert receives compact results, never a raw developer transcript through this path.

Requirements are one-based, up to 15. Use click, double, wait for visible, press, fill, select, drag, reload, check, captureState and compareState. Repeat groups run 1–50 times without nesting, with at least one assertion each. Maximum 80 outer entries and 320 expanded operations. Values, expected strings and selectors support {{i}}. A named capture stack permits checking every reversal, with same, changed, increased or decreased comparisons. Storage means an exact localStorage key on synthetic browser data. Console, runtime, blocked requests and resource errors fail the run. There is no arbitrary script operation.

Example fragment for an incrementing counter with a reversible change:

```json
[
  {"action":"repeat","count":20,"steps":[
    {"action":"captureState","selector":"output","property":"text","name":"before"},
    {"action":"click","selector":"#increase"},
    {"action":"check","selector":"output","property":"text","expected":"{{i}}","requirement":1}
  ]},
  {"action":"repeat","count":20,"steps":[
    {"action":"click","selector":"#back"},
    {"action":"compareState","selector":"output","property":"text","name":"before","relation":"same","requirement":2}
  ]}
]
```

Visual policy compares the initial viewport, using original and current rectangles. Expected regions permit changes, dynamic regions allow 12 levels per channel, and protected regions restore strict comparison including original computed styles. Broad masking above 35% fails. Other pixels remain strict. Redesign remains an explicit existing override. Test subsequent interaction states with explicit geometry and CSS assertions. Post-interaction screenshot review remains important.

The Expert may accept, request a focused revision, ask the owner, block, request a retest or propose selector-only corrections. Check-only proposals require review and skip Developer execution. They cannot change expected values. Two check proposals maximum, subject to the existing shared review cap. Corrections restore a verified parent snapshot and re-run the contract. Repeated failure evidence or repeated guidance stops the cycle. No automatic widening, deletion, Git writes or delivery. New Builds respect Settings → Maximum correction cycles (1–3). Existing settings are preserved. The 120-minute Developer allocation and 30-minute setup/verification allowance are carried forward on Expert corrections. There is a per-browser replay timeout. The 15,000-token ledger reserves estimated usage, including CLI overhead. Checkpoints leave 2,600 for final review. Actual provider usage can exceed estimates. The panel shows reference prices, not invoices.

## Operator notes

Deploy the Python server files, web assets, runtime scripts and browser-kit modules together. Use the existing pinned image and Chromium profile. The server mounts the browser modules read-only. Back up the current code, check worker and approval state and reload only an idle Desk. For rollback restore the prior code and remove the new alert configuration after stopping the Desk. Do not downgrade while a functional workflow is active.

Telegram is optional. Outside the checkout, create LCD_HOME/web/telegram.json with mode 0600 containing enabled (boolean), monitor (absolute private SMARTINI monitor directory), and link (private HTTPS Desk URL). This reads the existing telegram-token.txt and monitor.json telegram_chat_id for a positive private chat ID. No token belongs in the WebUI or source control. The worker sends one-way messages only. The first scan seeds existing states silently. Later transitions, including questions, checkpoints, failed runs, reviews and approval needs, are deduplicated in attention.json. Set enabled false to stop delivery. Missing Telegram connectivity never authorizes or resumes a job. Do not expose this service publicly.

Run python -B -m unittest discover -s tests, node tests/functional.mjs, node tests/traffic-ui.cjs and node tests/advice.cjs from the repository root with the browser-kit dependencies installed. The eight isolated browser cases use synthetic data. The automated correction integration test uses mock model replies. The owner runs MVP.6L.11 separately on a fresh, authorized folder change.

