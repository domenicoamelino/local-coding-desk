# Choosing a deployment

| Boundary | Dedicated Linux | UM870 Slim shared host |
|---|---|---|
| Admission | install/standalone.py copied into the runtime | platform/control/guard.py and external SMARTINI’s policy |
| Host inference | local Ollama 11434 | managed gateway 11435 |
| Editor | private loopback 11435 inside bubblewrap | same |
| Intake | OpenCode workspace tools | OpenCode plus signed Open WebUI bridge |
| Installation | [new host](dedicated-linux/) | [case study only](um870/) |

## Porting checklist

1. Preserve the role routing, approval records and worktree isolation. Inventory which service names, executable paths, Linux sockets and private routes exist on your machine.
2. Adapt the dedicated guard in a fork. Implement snapshot(), reasons(snapshot, ram, disk) and admit(ram, disk) with the same fields and MiB units. Retain the helper imports used by runtime.py. Fail closed if capacity, identity or dependencies cannot be checked.
3. Review install/units, platform/phase4/launch, platform/web3/relay.py, control/peer.py under platform and the installer's endpoint replacements together. A port change crosses several boundaries. Keep the editor relay private.
4. Test with disposable data. Verify denied identity, stale approvals, blocked primary checkout edits, missing dependencies and unsupported models before allowing a real task. Exercise a paused task, a deliberate wrong signature and a clean run. Record which checks actually ran.
5. Keep snapshots, credentials and approval state out of the fork. Provision a fresh host separately and retain the old deployment for rollback. There is no in-place migration command.

The coupled Linux runtime stays in place to preserve its relative imports and launch paths. The reusable routing module and examples have no dependency on the meeting stack.
