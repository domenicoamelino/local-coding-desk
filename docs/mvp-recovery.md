---
layout: default
title: MVP.1 backup and recovery
---

# Check and recover the migration snapshots

[Foundation](mvp-foundation.md) · [Reference installation](mvp-audit.md)

Keep the migration archives outside Git. They may contain raw source, local runtime configuration, conversation history and credentials. Access restrictions do not encrypt an archive. Before relying on the snapshots for disaster recovery, store an encrypted copy on a separate trusted device. No archive is uploaded by the foundation.

## What was captured

The Windows archive includes the local repository and its Git metadata, earlier Windows development experiments, the installed OpenCode CLI, user configuration, OpenCode state, browser registry, local evidence and the startup shortcut. The temporary Codex experiment plugin cache is excluded. The Linux archive covers the coding tree and managed workspaces, pilot, model definitions, user OpenCode binary and state, user service definitions and the SMARTINI’s operating policy. Runtime sockets are excluded. Inspect each private snapshot.json for exact roots, exclusions and counts.

These are file-level live backups. Each OpenCode SQLite database was copied via its online backup API and checked independently. The whole host was not frozen at one instant. No claim is made about consistency across concurrent file writers. The snapshots are not disk images. External laptop projects, separately managed database volumes, the full SMARTINI’s installation and content, model weights, system packages, SSH keys and Tailscale identity are outside this backup scope. Record those in a separate migration plan before retiring a host.

## Verify without extracting

Run from the repository root, using an absolute snapshot directory and Python 3.12 or newer. Use python3 on Linux.

```sh
python -B scripts/verify_backup.py "/private/path/to/snapshot"
```

The verifier streams installation.tar.gz and checks its SHA-256, ordered member checksums and regular-file count against SHA256SUMS, members.sha256 and snapshot.json. It writes no files. The manifest detects corruption. Keep a trusted copy of the archive digest separately for authenticity checks.

## Rehearse a restore safely

1. Confirm the snapshot came from the expected owner and host. Verify its digest before opening it. Stop if checks fail.
2. Use a private, empty staging directory outside all checkouts. Inspect the member list for paths, links and sensitive content. Never unpack into a live home directory. Restore only selected regular files first.
3. Compare each restored file with its entry in members.sha256. On the staged database run SQLite `PRAGMA integrity_check` and expect `ok`. Do not copy stale WAL or SHM files alongside the restored database.
4. Compare source revision, grants, tool paths, directory mappings, owner identity and installed versions. Treat old absolute paths and old approvals as environment-specific. Reauthorize a changed host. Never reissue pending commands automatically.
5. For actual recovery, obtain owner approval, drain the affected workload, preserve newer work in another snapshot, and stop only the affected idle service. Restore selected verified components under their intended service user. Check permissions, runtime dependencies and authentication before activation. Runtime sockets are recreated by their services.
6. Verify service health, project differences, read-only operation and rejection of unauthorized requests before resuming writes. If validation fails, restore the pre-recovery copy. No recovery action should silently change SMARTINI’s or an unrelated project.

MVP.1 rehearses selected file recovery. Full server rebuild, client re-pairing and automated backup rotation belong to the packaging milestone.
