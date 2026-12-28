---
layout: default
title: Expert budgets, draft editing and view mode
---

# Expert budgets, draft editing and view mode

## Recover an unsent request

Open the request in its project on Windows. At Plan, choose **Edit brief**. Paste the complete goal and choose **Update preview**. A legacy draft at exactly 1,600 characters may already be missing its ending. The Desk cannot recover text the browser never submitted.

The same request ID, folder, permissions and linked history are retained. The previous preview is invalidated. Review the updated text and estimated cost, then explicitly confirm before sending. Updating a preview starts neither a model nor a Build. Editing is unavailable after sending, during a Build and on frozen, answered or completed requests.

## Manage usage

The new-project and project prompts accept 1 to 10,000 Unicode characters. Oversize drafts stay in the editor. The live counter estimates prompt tokens. The final preview also includes the role, file list, context and instructions.

**Settings → Models & providers → Expert input token budget per request** sets a 1,024 to 32,768 estimated token limit, initially 8,192. Existing settings adopt that default without changing permissions. Over-budget text can be viewed locally. Edit the unsent goal or adjust the limit before sharing. Budget changes also affect corrections, reviews and diagnostic requests. Other fields such as short answers retain their own limits.

The Desk estimates input as UTF-8 bytes divided by three, rounded up. This local heuristic varies by language and content. It is not a tokenizer or a billing cap. The API-equivalent USD estimate adds an assumed 1,100 input tokens of client overhead and 300 output tokens. It ignores caching, extra tools and pricing tiers. No cloud call is made for estimates. ChatGPT subscription usage is separate.

Standard USD per million input/output tokens used for the estimates are [$8/$40 for Astra 6.3](https://developers.openai.com/api/docs/models/gpt-6.3-astra), [$8/$40 for Astra 6.2](https://developers.openai.com/api/docs/models/gpt-6.2-astra), [$2/$10 for Sol 6.2](https://developers.openai.com/api/docs/models/gpt-6.2-sol) and [$1/$5 for Terra 6.1](https://developers.openai.com/api/docs/models/gpt-6.1-terra). Update brief_budget.py when prices change.

## Monitor from an iPhone

Connect using your authorized Tailscale identity, open the same private HTTPS link and sign in. The Desk automatically selects **View only** for non-Windows browsers. No pairing or companion installation is needed. Use the menu to browse projects and runs, monitor live text, timing and token counts, then lock the Desk.

The viewer receives dashboard data and activity text. It cannot approve changes, trigger model calls, change settings, download the installer, fetch screenshots, export reports or transfer project files. Use the paired Windows PC for those actions. The server enforces the view session independently of hidden buttons. Browser identification is a convenience policy, not hardware attestation. Keep Tailscale identity and access restrictions in place.

## Validation

Run `python -B -m unittest discover -s tests` on Linux for the private socket checks, and `node tests/projects.cjs` on Windows with the browser kit. Deploy the Python modules and web assets together while idle. No companion update is required.
