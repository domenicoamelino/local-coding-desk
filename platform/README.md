# Runtime source map

Start at the [repository guide](../README.md). The launchers depend on this directory structure.

- control/ contains the manager, role settings, approval gates, testing, recovery and dashboard. Follow manager.py to conversation.py and team.py. See [the role map](../docs/team.html).
- phase4/task manages repositories and worktrees. phase4/launch starts the isolated editor.
- web3/ contains the OpenCode configuration, internal HTTP bridge and host relay.
- Top-level experiments, historical notes, patch scripts and old unit files are reference material. Use only ../install/setup.py and ../install/units for a dedicated deployment. Never batch-execute the scripts here.

## Historical pilot notes (archived, do not use for setup)

### UM870 local coding pilot

Run as operator in ~/ai-coding/platform. This pilot targets only the disposable invoice worktree. No daemon or remote endpoint is installed.

- ./run "Inspect invoice.py and report edge cases without editing." starts a fresh session. The default prompt requests changes. Use MODEL=qwen3.5:27b-q4_K_M ./run "..." to change models. Avoid switching during other inference jobs.
- prepare.py requests a local 32768-token allocation via the existing 11435 guard if necessary and checks /api/ps. Inspect ollama ps during execution too. A 503 indicates admission refusal. Wait for capacity. Do not disable the guard.
- profile.py generates private OpenCode v2 settings in temporary storage. The standalone runtime only sees the local provider. inner.py and relay.py connect isolated loopback to one host Unix socket for the selected model and chat route. No external network or Docker socket is mounted.
- sandbox runs Bubblewrap with a temporary home and a 20-minute limit. Git metadata is read-only. Only the invoice tree persists edits. Test code is arbitrary code within this boundary. Do not point this prototype at sensitive repos. No per-task CPU or RAM quotas are configured.
- Follow JSON output or use bash status session.FILENAME with the log basename. Ctrl+C interrupts. Session memory is temporary. Inspect the worktree and start a fresh run describing remaining work to recover.
- Inspect git -C ../workspaces/invoice diff and git -C ../workspaces/invoice diff --cached separately. An empty local clone and an orphan worktree avoid creating a commit. The staged files are the original fixture. Review working files before manually staging anything.
- Recheck via ./sandbox python3 -B -m unittest -v and ./sandbox python3 -B -c "$(cat verify.py)". The independent checks expect nonnegative integer cents.
- bench.py MODEL measures three low-temperature lookup calls directly against local Ollama. Only run when idle with sufficient free RAM. Initial raw evidence is under ../benchmarks. Do not commit logs or secrets.
