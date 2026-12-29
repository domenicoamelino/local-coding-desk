# MVP.6K · Cost & Savings

Open any change in Agent Traffic and expand **Cost & Savings**. Select **This change**, **Today**, **This month** or **All history**. The wider periods cover all retained Desk projects, grouped by change creation date in the browser's local time. Each change includes its retries. Export JSON or TXT for the selected change with the current cache assumption.

## Reading the numbers

Expert usage comes from the Desk ledger, including planning, corrections and checkpoint reviews. Reasoning is included in output. Local Developer counts sum prompt and completion tokens reported by the inference gateway for each reply. Repeated context is counted on each request. In-flight requests appear after a reply. Missing usage is marked partial. Unreported requests, deleted history and activity outside the Desk cannot be priced.

The reference is [GPT-6.3 Astra standard short-context pricing](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and the [Codex credit rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business). The same reference applies to all Developer models for comparison. These static rates can change.

| Per million tokens | USD | Credits |
| --- | ---: | ---: |
| Input | 8 | 200 |
| Cached input | 0.40 | 10 |
| Output | 40 | 1,000 |

Expert input is assumed uncached. Adjust the assumed cached share of Developer input from 0% to 95%, default 90%. The all-OpenAI estimate adds the Expert equivalent to the price of replaying the local token volume. Estimated savings equal the local portion. The percentage divides that portion by the combined equivalent. Actual subscription usage, cash savings, hardware costs, electricity and how many calls a different model would make cannot be inferred. No billing requests are sent.

For the resizing example with 2,406 Expert input and 295 output, plus 1,465,425 Developer input and 8,130 output, the 90% scenario gives $0.031 Expert, $2.025 local equivalent, $2.056 combined and 98.5% estimated reduction.

Model rows include changes with at least one finished job. Minutes sum finished job durations, including failed attempts. Verified changes and confirmed final syncs are counted separately. The delivery percentage uses changes with finished jobs as its denominator and can include accepted unverified copies. Manual merges do not establish an exact final sync.

## Maintenance

Update apps/server/traffic.py, apps/server/webdesk.py, apps/server/web/traffic.js and apps/server/web/app.css together. Run python -B -m unittest discover -s tests, node tests/traffic-ui.cjs and node tests/advice.cjs. No change to device setup, project state, approvals or the Expert budget is required.
