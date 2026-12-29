# Local Coding Desk

[MVP.6K · Cost & Savings](docs/mvp-costs.md)

[MVP.6J · Diagnose and resolve a laptop sync](docs/mvp-sync-recovery.md)

[MVP.6I — Select a Developer, approve scheduled reviews and track 15,000 tokens](docs/mvp-expert-intervention.md)

[MVP.6H - Expert budgets, editing and phone access](docs/mvp-briefs.md)

[MVP.6F - New changes, stopping and restarting](docs/mvp-lifecycle.md)

[MVP.6E - Expert checkpoints and token usage](docs/mvp-expert-intervention.md)

[MVP.6D · New change and Continue / Fix](docs/mvp-projects.md) · Reuse a project without choosing its folder again.

[Windows setup, pairing and execution monitoring](docs/mvp-companion.md) · MVP.6C

[Private HTTPS and Windows companion](docs/mvp-https.md) · Open Desk without a daily SSH tunnel.

[MVP.6 workspace guide](docs/mvp-workspace.md) · choose a project, follow a run and accept a completed version.


## MVP.5D · Failed Build recovery

[Diagnose failed checks and preserve partial edits](docs/mvp-failed-build.md).

## MVP.5C · Answer and resume

[Answer the Expert, follow live stages and verify drag interactions](docs/mvp-traffic.md#mvp5c-answer-and-resume).

## MVP.5B · Live Developer

[Follow ChatGPT, OpenCode, local resource use and sandboxed browser setup](docs/mvp-traffic.md#mvp5b-live-monitoring).

## MVP.5 · Agent Traffic

[Track jobs, recover plans, preview screenshots and export reports](docs/mvp-traffic.md).

## MVP.4B and MVP.4C · Laptop projects and Settings

[Choose an empty or existing laptop folder](docs/mvp-folders.md) and [configure models, permissions and storage](docs/mvp-settings.md). Launch **scripts/Open Desk.cmd** after setup.

## MVP.4 · Browser workspace

[Open the desk and connect ChatGPT](docs/mvp-web.md). Select a registered project and Expert model, approve a local Build and review the browser results. On a configured Windows PC run **scripts/Open Desk.cmd**.

## MVP.3 · OpenAI Expert

[Plan and review with ChatGPT](docs/mvp-expert.md) using an owner-operated PC and the [isolated MVP.2 server engine](docs/mvp-engine.md). Qwen handles development and browser checks. Each cloud handoff and Build requires owner action.

## MVP.1 Â· Server foundation

Start with the [preflight guide](docs/mvp-foundation.md), [migration inventory](docs/mvp-audit.md) and [backup verification](docs/mvp-recovery.md). This milestone validates portable profiles offline. This offline preflight does not start the WebUI or transfer any data.

[Component map](architecture/components.json) Â· [Standalone profile](config/standalone.json) Â· [Shared host profile](config/um870.json)

## Existing Windows tools

### Single-agent OpenCode Build

For the browser workflow start with [installation](docs/browser-testing.md) and [Smart Vision and acceptance checks](docs/visual-validation.md). Launch OpenCode Browser.cmd before making edits. The older Peers workflow below is optional.

### Peers workflow

A Windows workstation runs OpenCode, two coding roles, a Supervisor and Agent Traffic. A separate machine runs Gemma through Ollama. A fresh clone creates a new local installation. You can move a project separately and continue from its files.

**Experimental.** The Settings trial ended with invalid JavaScript and a misleading review state. Review the diff and independently verify behavior before transferring changes. [Resume the engineering work](HANDOFF.md) Ã‚Â· [Install on a second PC](docs/setup.md) Ã‚Â· [How the agents interact](docs/architecture.md) Ã‚Â· [Controls and usage](Peers.md)

## First launch

1. On Windows x64 install Git, Python 3.12 with Tk, Node.js 24 and Windows OpenSSH Client. Check the [server and SSH setup](docs/setup.md) first.
2. Open Command Prompt in a short, writable folder outside your projects.

```bat
git clone https://github.com/domenicoamelino/local-coding-desk.git
cd local-coding-desk
Setup.cmd
notepad backend.local.json
```

3. Set the SSH destination and server profile using the guide. Never put a password or key in the file. The installer verifies and installs OpenCode 2.6.6 in this checkout. No global OpenCode or PowerShell setup is required.
4. Double-click **Check connection.cmd**, then **OpenCode Peers.cmd**. Select a separate trusted project folder, choose the permission mode and review any command grants. Leave the console open.
5. Give **tech-lead** one functional request. Follow the private Agent Traffic page that opens automatically. Review the final file differences and test the behavior. Exit OpenCode and enter **REVIEW**, then **APPLY** only for individual files you want to transfer.

```mermaid
flowchart LR
  Owner --> Lead[OpenCode Tech Lead]
  Lead -->|one assignment| Dev[Developer]
  Dev -->|result and checks| Lead
  Lead & Dev --> Copy[Disposable project]
  Lead & Dev --> Relay[Local relay]
  Relay -->|SSH| Host[Gemma on remote Ollama]
  Watch[Supervisor] -->|bounded recovery| Lead
  Watch --> UI[Agent Traffic]
  Owner -->|guidance| UI
  UI --> Watch
```

## Portable scope

The supported client is Windows x64. Use the existing protected SMARTINIÃ¢â‚¬â„¢s server or a **separate dedicated Ollama host**. Both use the same Gemma model and context. This repo has no Open WebUI plugin or SMARTINIÃ¢â‚¬â„¢s server deployment dependency in dedicated mode. It includes the protected client adapter for an existing SMARTINIÃ¢â‚¬â„¢s deployment.

Keep local settings, project copies, logs and SSH material private. They are excluded from Git. See [migration and verification](docs/setup.md#move-to-another-pc). The static [documentation site](docs/index.md) is separate from the live control page.

[Sync development changes to your laptop](docs/mvp-sync.md) · early copies, conflict recovery and per-attempt backups.

### MVP.6L

[Functional verification, optional automatic corrections, approval boundaries, Telegram and test guide](docs/mvp-functional.md)
