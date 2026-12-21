# Local Coding Desk

[Deployment and terminal chat](docs/deploy.html) · [Published handbook](https://domenicoamelino.github.io/local-coding-desk/docs/index.html) · [Agent architecture](docs/team.html)

Build a self-hosted coding team around OpenCode and local Ollama models. An owner approves a scoped request, five roles work on an isolated Git worktree, and a dashboard records the handoffs, questions and evidence. Committing and pushing are separate owner decisions.

Before installing services, run `python3 -B tools/launch.py rehearse` on the dedicated Linux target with Git, Bubblewrap and standalone OpenCode V2 installed. See the [deployment guide](docs/deploy.html) for the sandbox checks and troubleshooting.

**Start here** · [Run the offline example](#try-the-handoffs) · [Install on a dedicated Linux host](deployments/dedicated-linux/) · [UM870 case study](deployments/um870/)

## Try the handoffs

Use Python 3.11+ and Git. No models, service account or server required for this exercise.

```sh
git clone https://github.com/domenicoamelino/local-coding-desk.git
cd local-coding-desk
python3 -B tools/check_team.py
python3 -B tools/test_team.py
python3 -B examples/orchestration/walkthrough.py
python3 -B examples/orchestration/walkthrough.py --answer 'double(n)' --wrong-api
python3 -B examples/orchestration/walkthrough.py --answer 'double(n)'
```

On Windows use `py -3` in place of `python3`. The checker reads the real routing and discovers the workspace tools. The simulated exercise pauses for a signature, blocks an incorrect API, then passes. It never invokes a model or writes a project.

## Choose a path

Open [docs/index.html](docs/index.html) locally in a browser after cloning. The static site needs no build. On GitHub, use the [rendered guide](https://domenicoamelino.github.io/local-coding-desk/) when Pages serves the main branch root. If using main /docs, use the site root directly.

| Goal | Start here |
|---|---|
| Understand the roles and change a model | [Team tutorial](docs/team.html) · [settings](platform/control/roles.json) · [routing](platform/control/routing.py) |
| Attach models and run OpenCode | [Installation tutorial](docs/start.html) · [installer](install/) · [preflight](tools/check_team.py) |
| Adapt to another host | [Deployment choices](deployments/) · [dedicated policy](install/standalone.py) · [shared host example](docs/um870.html) |
| Trace an approved request | [MCP tools](platform/control/platform_mcp.py) → [proposal](platform/control/conversation.py) → [team runner](platform/control/team.py) → [dashboard](platform/control/traffic.py) |
| Change execution or testing | [Worktrees](platform/phase4/) · [editor](platform/web3/) · [test runtime](platform/control/runtime.py) · [acceptance](platform/control/acceptance.py) |
| Try a real stack | [Next.js and MDX](examples/next-profile-trial/) · [expense sample](examples/expense-validation/) · [recorded results](validation/) |

## Optional SMARTINI integration

The [SMARTINI repository](https://github.com/domenicoamelino/smaartini-s) hosts the Open WebUI client. Compare openwebui_coding_pipe.py there with [the client template](platform/control/smart_pipe.py) here. Use one private copy. The [signed receiver](platform/control/smart_bridge.py) stays in Local Coding Desk. See [the shared deployment](docs/um870.html).

## Forking the project

Keep the source checkout separate from the generated runtime. Start with a fresh Linux VM, review [the deployment boundary](deployments/README.md), edit the trusted profile and rerun the checker. The current implementation assumes systemd, bubblewrap, Docker, Tailscale and local Ollama. SMARTINI’s is optional on dedicated Linux. A different host policy or model provider requires adapter work. The original shared installation was exercised on the UM870. Dedicated staging has been tested, a second complete deployment remains unverified.

Use the root installer only. Historical benchmark, migration and patch scripts under platform/ are retained for provenance and can change a running host. Never run the whole directory. Keep credentials, model weights, owner state and project data outside Git. Review third-party terms and obtain appropriate permission before distributing a fork. SHA256SUMS covers the distributed files except itself.

## Preview the documentation

Run `python3 tools/check_pages.py` from the repository root. Serve the handbook locally with `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`. Use the deployment guide for local and remote terminal setup. For GitHub Pages select the branch root to include the landing page or /docs to publish only the handbook.
