---
layout: default
title: MVP.3 OpenAI Expert
---

# Plan and review with an owner-operated OpenAI Expert

[Documentation home](index.md) Â· [Install the Linux engine](mvp-engine.md) Â· [Profiles](mvp-foundation.md)

For the browser workflow use the [MVP.4 WebUI guide](mvp-web.md). The following steps describe the optional PC-side CLI workflow.

The controller on Linux prepares small JSON files. An owner runs Codex CLI on a separate signed-in PC to propose the work and later judge the test summary. The server runs one local OpenCode Build agent. No server login to OpenAI is needed. You can disconnect during Build. The next cloud decision waits for you.

## Before you start

1. Use matching copies of this repository on the server and PC. Install the [isolated engine](mvp-engine.md) and prepare the committed synthetic fixture described there. Use Python 3.12 and SSH with a verified host key on the PC.
2. Install [Codex CLI](https://developers.openai.com/codex/cli/) on the PC and run `codex login` with ChatGPT. Check `codex login status`. This adapter requires the ChatGPT sign-in message and the CLI flags tested with 0.180.0-alpha.5.1. It refuses API-key sign-in and has no API fallback. See [authentication](https://developers.openai.com/codex/auth/) and [subscription usage](https://developers.openai.com/codex/pricing/). Check your account limits and any purchased credits before sending.
3. In the chosen server profile use expert provider codex_interactive, model account-default or a supported Codex model ID, reasoning low, medium or high and max_reviews 1 or 2. This last value limits correction cycles. The developer profile stays local. Review agents/expert/AGENTS.md on both machines. Changing the role during a flow requires starting over.
4. Start from examples/engine/plan.json. Enter one functional goal, name the existing files, restrict edits, define visible requirements and give independent Playwright checks. A bare natural-language prompt alone is insufficient in this milestone. The owner defines the test contract before planning.

## 1. Prepare a request on Linux

Run from the repository root over SSH. Replace the sample paths. For the staged UM870 use ~/lcd-mvp2-7ff9b47/src and LCD_HOME="$HOME/lcd-mvp2-7ff9b47/jobs".

```sh
umask 077
export LCD_HOME="$HOME/.local/share/lcd-engine"
expert() { python3 -B apps/server/controller.py "$@"; }
desk() { python3 -B apps/server/engine.py "$@"; }
expert start "$HOME/desk-sample" examples/engine/plan.json config/um870.json
```

Record the flow ID and printed path to request-0.json. The file stays local until you transfer it. Filenames, CSS selectors, the goal, expected values and requirements may themselves be sensitive. Review them. Basic credential checks cannot guarantee redaction.

## 2. Preview and authorize a single decision on Windows

Run PowerShell from the PC repository root. Set the server SSH alias and the full remote directory printed above. Keep the local directory outside Git.

```powershell
$server = "my-server"
$remote = "/home/USER/.local/share/lcd-engine/expert/FLOW"
$local = Join-Path $HOME "desk-review-FLOW"
New-Item -ItemType Directory -Force $local | Out-Null
$n = 0
$file = "request-$n"
scp "${server}:$remote/$file.json" "$local/"
python -B apps/server/expert.py "$local/$file.json"
```

Inspect the entire preview and settings. Only if you consent to this specific transfer, paste the displayed digest. Inspect the returned decision before copying it back.

```powershell
python -B apps/server/expert.py "$local/$file.json" --share-with-openai DIGEST
scp "$local/$file.reply.json" "${server}:$remote/"
```

The client uses [ephemeral structured execution](https://developers.openai.com/codex/noninteractive/) in a temporary directory, read-only sandbox, with user configuration ignored, subagents and web search disabled. Use a dedicated trusted account. This is not a network isolation boundary. The CLI adds its own context. A .sent marker prevents accidental resubmission from that path even after a timeout. Do not retry blindly. Check usage and start a fresh reviewed flow if necessary. Keep replies private. Digests bind the handoff to a request but are not digital signatures. Use only your own trusted SSH connection and accounts.

## 3. Review the proposed work on Linux

```sh
flow=FLOW
expert apply "$flow" "$LCD_HOME/expert/$flow/request-0.reply.json"
expert status "$flow"
```

A question or blocked decision ends this attempt. Clarify the brief and start again. A plan creates a fresh engine proposal. Inspect the exact prompt, edit list, model, image and assertions. Only an owner may start it. Use the job ID and new engine digest, never the cloud digest.

```sh
desk approve JOB ENGINE_DIGEST --allow-local-images
desk status JOB
```

On hosts requiring alternate Chromium containment see the [explicit synthetic-only approval](mvp-engine.md). The image flag is local only. Wait for report.json. For expired proposals start a fresh flow. Use engine stop or recover as described in the engine guide. Preserve the original evidence.

## 4. Review the completed job

```sh
expert collect "$flow" --geometry
```

Use --geometry for the sample and similar single-click tests with a final text assertion that must preserve layout and colors. This launches a separate read-only offline browser on the same approved synthetic copy. It compares visible elements before and after the click, counts text changes and vetoes acceptance if preservation fails. It uses a fixed viewport height of 800 pixels and a short settling delay. Omit the flag for other contracts. Check dynamic or responsive behavior separately.

Repeat step 2 using $n = 1 for request-1.json. The review includes the original contract, current instruction, changed filenames, check outcomes, initial pixel and style differences and the local screenshot receipt status. Source files, diffs, full logs, images and the OpenCode database stay on the server. An Expert acceptance reflects this evidence only. Inspect the actual code and review.html locally before using any output.

```sh
expert apply "$flow" "$LCD_HOME/expert/$flow/request-1.reply.json"
expert status "$flow"
```

When the reply only wants more evidence, **before importing it** append --evidence-only geometry or --evidence-only pixels to the apply command instead of requesting another Build. The first is for single-click preservation when measurements are missing. The second reports added and removed line counts and the changed-pixel bounds between the first and last assertion screenshots. Neither sends raw content. Review the new numbered packet and repeat step 2 only with consent. Each supplementary review consumes a decision slot.

An accept requires the local gates to pass again on import. The result is owner_review. Nothing merges, pushes or syncs. A revise response creates a new proposal from the original committed revision with the revised instruction. Previous edits and reports are preserved separately. Repeat the owner gate and collect steps with the new job ID and next request number. Repeated failed evidence, repeated advice or exhausted corrections stop the flow. A changed HEAD, changed role or altered output requires investigation.

## Usage controls

- One planning request and normally one review per completed Build. At most four decisions with two corrections. Progress checks, timers and browser retries are local.
- The standalone CLI handoff retains a 4,800-byte ceiling. The WebUI uses a [configurable estimated input budget](mvp-briefs.md). The client asks for under 110 words and rejects messages over 1,050 characters. These limits do not cap provider-side tokens or subscription usage.
- The status command totals CLI-reported token fields. Cached inputs are included in total inputs. Missing usage is unknown. A failed transfer can consume usage even without a reply. This integration provides no monetary ceiling or background billing.
- The server stores private state under LCD_HOME/expert/FLOW and runtime evidence under LCD_HOME/runs/JOB. Keep both out of source control. No listener or scheduled cloud service is installed.

## Synthetic rehearsal

The PC used ChatGPT sign-in. One remote Qwen Build took 160.42 seconds with ten local inference calls. The first review asked for evidence and a second identified missing post-click style checks. A third accepted after the offline browser measured four visible elements, zero layout or color changes and one text change. No second Build ran. The four Codex calls including planning reported 40,690 input and 430 output tokens with no cached input. The first-review geometry option was then verified in an offline replay. It aims to reduce cloud turns. A two-call live result has not been measured.

## Regression checks

Run `python -B -m unittest discover -s tests` from the repository root. The tests use temporary directories and mock the Expert. No cloud requests are required.
