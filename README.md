# Local Coding Desk · OpenCode Peers

## Single-agent OpenCode Build

For the browser workflow start with [installation](docs/browser-testing.md) and [Smart Vision and acceptance checks](docs/visual-validation.md). Launch OpenCode Browser.cmd before making edits. The older Peers workflow below is optional.

## Peers workflow

A Windows workstation runs OpenCode, two coding roles, a Supervisor and Agent Traffic. A separate machine runs Gemma through Ollama. A fresh clone creates a new local installation. You can move a project separately and continue from its files.

**Experimental.** The Settings trial ended with invalid JavaScript and a misleading review state. Review the diff and independently verify behavior before transferring changes. [Resume the engineering work](HANDOFF.md) · [Install on a second PC](docs/setup.md) · [How the agents interact](docs/architecture.md) · [Controls and usage](Peers.md)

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

The supported client is Windows x64. Use the existing protected SMARTINI’s server or a **separate dedicated Ollama host**. Both use the same Gemma model and context. This repo has no Open WebUI plugin or SMARTINI’s server deployment dependency in dedicated mode. It includes the protected client adapter for an existing SMARTINI’s deployment.

Keep local settings, project copies, logs and SSH material private. They are excluded from Git. See [migration and verification](docs/setup.md#move-to-another-pc). The static [documentation site](docs/index.md) is separate from the live control page.
