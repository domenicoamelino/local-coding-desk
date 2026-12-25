---
layout: default
title: Browser testing in OpenCode
---

# Use one Build agent with a real browser

OpenCode runs on your workstation. Choose a tool-capable model in `/models`. The model can be remote. The browser and original evidence stay on the workstation. Authorized vision sessions send selected images to the configured endpoint. OpenCode sends tool results, including observed text, errors and local paths, to your selected provider. Use synthetic data.

## One-time installation

1. Install Git, Node.js 24 LTS (including npm), Microsoft Edge and OpenCode CLI. This kit was tested on Windows with OpenCode 2.6.6. Check `node -v`, `npm.cmd -v` and `opencode --version` in a new terminal. If you already have this repository, start in its root and skip cloning.
2. Run the following in Command Prompt.

```bat
git clone https://github.com/domenicoamelino/local-coding-desk.git
cd local-coding-desk
browser-kit\install.cmd
opencode mcp list
```

3. Look for **desk_playwright connected**. If the service was running before installation, wait for any active tasks to finish, then use `opencode service restart` in a fresh terminal. Check again after startup. If Edge is absent, run `npx playwright install chromium` inside browser-kit. Linux and macOS can use `npm ci --ignore-scripts`, `npx playwright install chromium`, `node setup.mjs install` in browser-kit. Those platforms have not been tested here.
4. Run `npm.cmd test` in browser-kit. The suite uses temporary data, checks a correct interaction and a deliberately broken CSS override, and exercises the review form.
5. The installer uses a strict JSON OpenCode configuration, normally `~/.config/opencode/opencode.json`. It saves a timestamped backup before merging the MCP server and the absolute path to browser-kit/AGENTS.md. Existing providers, approval settings and model defaults remain in place. Keep the checkout in a trusted, stable location. Remove the integration before moving the folder. Never install from an unreviewed branch.

## Choose a model

An existing connected provider needs no change. In OpenCode use `/models`, choose a model with tool calling, then select **Build**. The browser server is common to all providers. A model may skip the tool or supply incorrect assertions. Verify the evidence.

For a new local provider, start an OpenAI-compatible inference endpoint with a tool-capable model. If the server is remote, forward its approved gateway over SSH. For example, with a remote gateway on 11435, keep this separate terminal open.

```bat
ssh -N -L 127.0.0.1:11435:127.0.0.1:11435 USER@HOST
```

Check `curl.exe http://127.0.0.1:11435/v1/models`. Copy the **localdesk entry** from [provider.example.json](https://github.com/domenicoamelino/local-coding-desk/blob/main/browser-kit/provider.example.json) into the existing providers object. Replace the model ID, endpoint and limits with the actual served values. For local Ollama the default endpoint is normally http://127.0.0.1:11434/v1. Verify with `opencode models`. The example does not provision a model, change server limits or require SMARTINI’s. Use an existing tunnel when available.

## Select a trusted project

On Windows double-click **OpenCode Browser.cmd** at the repository root. Paste or drag in the project folder. Press Enter for a static site, or enter the exact development origin such as `http://127.0.0.1:3000`. Confirm with YES to persist this grant and open OpenCode in that folder. This is a browser grant only. Standard Build edits the selected checkout directly. Use a disposable copy for experiments.

Alternatively, from the Local Coding Desk root, register a static repository once.

```bat
browser-kit\desk-browser.cmd allow "C:\Projects\Example"
opencode "C:\Projects\Example"
```

Thereafter use ordinary `opencode` inside the project or `opencode "C:\Projects\Example"`. A parent directory grant does not cover a different project root. For a development server, start it yourself with synthetic data, then register the folder and exact HTTP origin.

```bat
browser-kit\desk-browser.cmd allow "C:\Projects\Website" http://127.0.0.1:3000
browser-kit\desk-browser.cmd list
browser-kit\desk-browser.cmd forget "C:\Projects\Website"
```

Re-register to switch modes. Use `node /path/to/browser-kit/setup.mjs` instead of the CMD wrapper on other systems. Grants persist across sessions. Forget unused origins before a port is reused. Any session of this local MCP server can specify any authorized folder. The registry is a workflow guard for trusted projects, not OS isolation from an agent with shell access. Never let the model authorize itself.

## Ask for a change and review it

Example prompt:

> Add a button that changes the status from Idle to Ready. Remember the selection on reload. Before editing, list the visible acceptance criteria. Use desk_playwright_validate to test the real page before and after the change, verify the expected text and appearance, and give me the review.html link. Report missing checks. Do not commit or push.

1. For final visual review, follow the [baseline and receipt workflow](visual-validation.md) before starting development. A standard call is exploratory.
2. Open review.html and inspect the starting page, each observation and the final screenshots.
3. Accept only a reviewed final result. The downloaded owner note is local feedback and never grants another permission.
4. Browser failures, blocked requests and assertion mismatches fail the run. Inspection alone stays unverified. The three-repair limit is an instruction to the model. There is no background supervisor enforcing retries. Stop if the model loops or cannot produce evidence.
5. Find local screenshots, result.json and the review form under `~/.local-coding-desk/browser/runs/`. They may contain sensitive application data. They stay until you remove them.

## Repeat a check without inference

Create a JSON file such as the example below, substitute the authorized absolute folder and actual selectors, then run `browser-kit\desk-browser.cmd check "C:\Tests\signal.json"`. Exit code zero requires at least one passing assertion with no failures. Specify an optional width from 320 to 1600 pixels.

```json
{
  "project": "C:/Projects/Example",
  "page": "/",
  "goal": "Status survives a reload",
  "steps": [
    {"action":"check","selector":"#result","property":"text","expected":"Idle"},
    {"action":"click","selector":"#go"},
    {"action":"check","selector":"#result","property":"background-color","expected":"rgb(0, 119, 85)"},
    {"action":"reload"},
    {"action":"check","selector":"#result","property":"text","expected":"Ready"}
  ]
}
```

## Boundaries and maintenance

Static pages are served by intercepting browser requests at a virtual origin. No static server port opens. The file filter permits common HTML, CSS, JS, image and font assets up to 12 MiB each inside the authorized directory. Hidden paths, traversal and links outside it are refused. For bundled apps use an isolated development server. Loopback mode permits same-origin GET requests only. Redirects, writes, WebSockets, service workers, popups and third-party resources are restricted. Hot reload, external fonts and backend writes may therefore fail. Prefer a local production-style build with test data. This is browser-level filtering, not a network firewall. Use only trusted apps and never point a test at a production service or a sensitive local admin port.

The MCP server exposes structured operations, with no arbitrary JavaScript tool. It starts a sandboxed Edge or Chromium browser by default. Explicit start, continue and finish calls can share a page for five minutes between calls. Browser startup failures, missing authorization or invalid tool arguments can stop a call before evidence is produced. Check `opencode mcp list`, Node availability and the selected project first. On Windows PowerShell use separate commands instead of chaining with &&.

To uninstall, run `node browser-kit/setup.mjs remove` from the repository root and restart idle OpenCode. Local evidence and the project registry are retained. The installer and remover do not edit project files or model credentials.
