# Phase 4 | Repository and worktree guide

[OpenCode Web](https://HOST.example.invalid:8444/) opens one assigned task at a time. Use SSH as the trusted operator to select a repository and switch tasks. Never paste credentials into chat. Close old browser tabs before switching and open a fresh tab after switching. The same browser password applies across tasks for this single operator.

## Select or import

From Windows, run ssh operator@192.0.2.1 and then use the following on the UM870.

    cd ~/ai-coding/platform
    phase4/task list

For a new repository, choose ONE of these forms with your own name and source. Replace the examples before running.

    phase4/task clone invoices https://github.com/OWNER/REPOSITORY.git
    phase4/task clone invoices /absolute/path/to/checkout

An existing local checkout is cloned from its committed HEAD. Dirty or untracked files are excluded. Use a pre-authenticated local checkout for private sources. The tool does not ingest HTTPS tokens, SSH keys, helper credentials, submodules or LFS dependencies. Choose only repositories whose tracked content and history may be read by the model. Review configuration, tests and hooks as untrusted code. No automatic upstream refresh occurs. Use a fresh name for a new snapshot.

## Create and activate

    phase4/task new invoices ocr-refactor
    phase4/task verify ocr-refactor
    phase4/task open ocr-refactor

Names use lowercase letters, digits, hyphens and underscores. Each task gets a new agent/NAME branch at the managed primary HEAD and its own session state. The switch refuses an active session and restarts only the isolated OpenCode service. In a new browser tab, choose Add project, /task, Select folder and New session. Confirm the branch is agent/ocr-refactor. The model sees only this checkout and a read-only Git snapshot. It can inspect status and diffs but cannot stage, commit or update the host branch through that snapshot. Its index stays at the original baseline. The front end may cache old history until a reload.

## Review and retain changes

    phase4/task review ocr-refactor
    phase4/task unittest ocr-refactor

Review shows status and tracked diffs. Inspect untracked files separately. The optional unittest command runs Python unittest discovery with /task/src on the import path and read-only project files. Other stacks require their own approved tools. Use the browser stop control to interrupt a task. Select it again using open to resume from saved files and session history.

Before staging or committing, switch away from that task and work in its real host worktree.

    phase4/task open pilot
    cd ~/ai-coding/managed/tasks/ocr-refactor/tree
    git status --short
    git diff --check
    git diff

Only after human review, manually stage named paths with git add -- PATH, inspect git diff --cached, and use git commit interactively if desired. Changes belong to the managed clone. The original source stays separate. The managed origin push URL is disabled. A human can transfer a reviewed commit into the original checkout by fetching the managed branch locally and reviewing it before merging. After a human commit the old task snapshot is stale and open refuses it. Use a new task based on the desired reviewed checkout. No automatic cleanup or discard occurs.

## Validation and boundaries

The active demo uses pypa/sampleproject at 621e4974ca25ce531773def586ba3ed8e736b3fc. The second task isolation-check uses a local clone. Browser submission and follow-up review produced add_two and a test. The operator adjusted whitespace. Both tests passed. A switch during execution was refused, then the second task had an empty history and switching back restored the demo. Direct HTTPS and original Serve ports were retained.

Run bash phase4/audit from ~/ai-coding/platform to repeat the demo-specific checks before altering these fixtures. The probe checks read-only mounts before attempting a commit in a disposable metadata snapshot. Push tests target a nonexistent origin in an isolated network namespace. The primary checkout and other tasks are absent. The source branch, destination refs, worktree heads, diffs and tests are checked separately.

The restriction protects the assigned Git history. An arbitrary process could construct unrelated Git objects in scratch space. Do not treat this pilot as a hostile multi-tenant boundary. Untrusted builds can modify writable task files and task-local session state. No private Git server, writable production checkout or machine reboot was used in validation. No Phase 5 agents were configured.
