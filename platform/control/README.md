# Phase 4B • UM870 Project desk
18 December 2026

## Access

[OpenCode Web](https://HOST.example.invalid:8444/) remains the coding interface. The active task is expense-manager. Open /task in a fresh tab. Other browser tabs can retain cached history, so close them before switching. Keep the existing editor password private.

For the validated Windows fallback, run Open-ProjectDesk.ps1 in PowerShell on the laptop with its existing SSH key and Tailscale connection. Keep its window open. The script forwards loopback ports and verifies the desk. Use http://127.0.0.1:14105/ and http://127.0.0.1:14106/ with username operator. Press D or P in the launcher to reveal the corresponding password privately. Q closes the tunnels. The preview has a different password from the desk. Never paste passwords into OpenCode. The launcher uses SSH internally.

## Direct HTTPS verified on 18 December 2026

Open [Project Desk](https://HOST.example.invalid:8445/) or [Application Preview](https://HOST.example.invalid:8446/) from a device signed into the owner Tailscale account. No SSH tunnel or separate desk password is required through Serve. OpenCode on 8444 retains its own password. If the preview has stopped, select expense-manager, start its database and request the preview again.

The Windows Edge tests verified trusted TLS 1.3, a working project diff, two frontend and three backend tests, saving a temporary expense and retrieving it in a fresh browser session, and switching months. The temporary row was removed. Cross-origin submissions and missing form tokens were rejected over direct HTTPS. Missing identity, wrong identity and an unverified forwarding connection were tested with simulated handler inputs. A second real Tailscale account was unavailable.

The manager runs with PrivateTmp enabled. A socket-activated read-only helper (um870-peer.socket) checks the loopback forwarding connection for ports 4105 and 4106 in the host user namespace. The portal separately checks the Tailscale owner login. If the helper is unavailable, direct access is denied. These routes rely on trusted host administration and Tailscale identity headers.

## Everyday workflow

1. Create an empty project using a lowercase name or request a public GitHub clone. For a clone, branch from HEAD into a new task. An empty project begins on an unborn branch with no commit. Use a separate task name for each job.
2. Select the workspace and choose Activate. Wait for the service switch, then open the editor. OpenCode and the desk use different security contexts. The model cannot submit management approvals.
3. Ask the platform planner about your desired stack. It recommends a supported stack through local Gemma. The policy service determines resource and permission requirements. It cannot install arbitrary host packages.
4. Either implement a new application through OpenCode or add the Expense starter on an empty task. The starter deliberately leaves monthly aggregation as an exercise. The live expense-manager task contains the completed solution.
5. On the desk, request packages and read the complete proposal. Optional extras are one exact npm or pip version per line, such as npm lodash@4.17.21 or pip pytest==9.2.0. Check suitability and provenance before approving. The bundle installs both Node and Python libraries. Installation uses the network, skips npm lifecycle scripts and allows Python wheels only. It is not a general shell or a network domain firewall. A rejected or expired proposal requires a new request.
6. Start a database separately if needed. PostgreSQL uses a per-task Unix socket. The example uses PGHOST, PGDATABASE and PGUSER environment variables. Project tests can modify that project's application database. Do not put production data in these environments.
7. Run Typecheck + test or Run pytest. In OpenCode ask the developer to execute /project-test node or /project-test python exactly. The Node recipe expects root-level TypeScript files, TSX, and *.test.ts. The Python recipe runs pytest discovery. Builds see read-only project files and private temporary storage.
8. For the preview recipe provide main.tsx and api.py exposing app. JSON GET and POST under /api/ are supported. Request preview, inspect the proposal and type APPROVE. Rebuild after edits. One preview is active at a time. Stop the previous environment before switching previews. The database and project files persist after shutdown.
9. Review diff lists tracked changes and untracked filenames. For new files, inspect contents in OpenCode or the exact commit proposal. Git actions require a separate request and a typed confirmation for each operation. The task must be inactive before execution. Git commit proposals accept named small text files only. A push targets only the task branch on an existing public GitHub HTTPS origin. Empty projects have no push destination.

## Safety and operations

SMARTINI's live operating decision, maintenance drain, health checks, service checks, CPU load, memory and disk are consulted for new work. The memory floor is at least 12288 MiB plus estimated new demand. Storage warning starts at 75 percent, denial at 85 percent. These checks do not preempt running processes. Worker health and ingestion are monitored, not individual active transcription jobs. Up to two database environments, one preview and one intensive build at a time. Idle shutdown checks every minute after 30 minutes. Browser and agent actions use different entry points.

The manager runs as the existing operator account with Docker privileges. Its approved execution paths are restricted in application code. It is a single-operator pilot and not a hostile multi-tenant boundary. No Docker socket or administrator credential is mounted into project containers. Image digests are recorded in ~/ai-coding/control-state/images. State, secrets, database data and logs are outside Git. Keep backups private.

    cd ~/ai-coding/platform/control
    python3 -IB guard.py
    systemctl --user status um870-manager.socket um870-manager.service
    journalctl --user -u um870-manager.service -n 40
    tail ~/ai-coding/control-state/operations.jsonl

For Git, a trusted operator must first provide their own author name and email on separate lines in ~/ai-coding/control-state/author. For a push, a repository-specific fine-grained GitHub credential must be provisioned outside Git at ~/ai-coding/control-state/git/OWNER/REPOSITORY.token with mode 0600. No credentials were provisioned or exercised. Keep pushes disabled until a separately directed test on a throwaway remote. The browser does not accept or store Git credentials. A manual host checkout remains available for review.

To stop only this component, first stop the project environments in the desk. Then use systemctl --user stop um870-manager.socket um870-manager.service. If the two new Serve routes were enabled, remove only those two with sudo tailscale serve --https=8445 off and sudo tailscale serve --https=8446 off. Never reset Serve globally.

## Validation scope

A browser-created project used a prepared React, TypeScript, FastAPI and PostgreSQL starter. Gemma fixed the intentionally incomplete monthly grouping through OpenCode. This was not an autonomous build from a blank prompt. Edge created a demo expense, reloaded it, filtered another month, and recovered the original record after simulated idle shutdown and a real container restart. The two frontend and three backend tests were also invoked by the local agent. The final independent rerun removed a test-client deprecation warning. The audit verifies the original container IDs, networks, volumes, Tailscale routes, guards and sandbox settings. No actual commit, push or host reboot was performed. Phase 5 has not started.
