# MVP.6J · Laptop sync recovery

Open the affected change on the paired Windows PC. Click the sync alert or expand **Laptop sync** and choose **Sync details and recovery**. Settings → Storage also lists unresolved transfers. The dialog identifies the computer, project, checkpoint or final delivery, first reported error and all files in the transfer. The list includes files without conflicts. The alert clears on the next successful refresh after resolution.

## Choose a recovery action

- **Laptop offline** — Restore Tailscale, check the Windows companion and close any outstanding folder prompt. Pending work resumes on reconnect. An already claimed delivery waits for the companion to finish or replay its acknowledgement. This prevents a second writer.
- **File unavailable** — Close file locks, check disk space and access, then choose **Restart sync**. This reuses the approved output without another AI request.
- **Conflict in a file** — The laptop differs from the original upload and the incoming version. Back up your work first. With companion 6J.1, **Resolve conflict · merge** requests a three-way merge on the laptop. Confirm only if you want to apply all clean changes in this transfer. The owner decision and Build permissions are unchanged.
- **Overlapping edits** — No conflict markers are inserted. Compare the indicated original lines with your changes. To keep the laptop version, terminate and start a fresh request from the laptop. To use the server version, save a separate backup and restore the affected file to its exact uploaded contents before restarting sync. Never reset a whole repository to clear a conflict.
- **Terminate sync** — Cancels a queued or conflicted transfer, retaining the Build, approvals, files already written and history. Restart from the same dialog or choose **Start a new change** on the active project and refresh the laptop snapshot. Starting a new change requires the normal approvals.

## Safety and limits

Three-way merging uses separate line ranges in UTF-8 source files up to 512 KiB and 5,000 newlines. Overlap, incompatible create/delete operations, unsupported formats and missing originals stop automatic merging. Text merging cannot prove application correctness. Test the merged application before committing. A merged result different from the Build is labelled locally merged and cannot stand in for the verified server snapshot. Refresh from the laptop before further development. No Git operations are performed.

Originals and replay records remain in the companion profile under backups/<snapshot>/<job or accepted>/. Each replacement is atomic per file. A disk interruption can leave a partially written set. Retry checks hashes before writing again.

Deploy workspace.py, owner.py, web/app.js and web/preferences.js together. Update scripts/companion.py and desk-companion.py for script installations. Rebuild the unsigned installer from scripts/desk_setup.py with scripts/build-companion.ps1 for packaged clients. Run python -B -m unittest discover -s tests and node tests/advice.cjs before deployment.
