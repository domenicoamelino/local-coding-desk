---
layout: default
title: Windows companion and execution monitoring
---

# Connect a Windows laptop

[MVP.6H - Expert budgets, editing and phone access](mvp-briefs.md)

[MVP.6D · New change and Continue / Fix](mvp-projects.md) · Reuse a project without choosing its folder again.

The web application runs on the server. The optional companion handles the native Windows folder picker and approved file transfers. Server projects can run without the companion. Choose **Workspace** to skip setup.

## First connection

1. Join the private tailnet as the Desk owner and open the server's HTTPS bookmark. Click **Open with Tailscale**. On a new laptop the Desk opens **Settings → Devices & sync**.
2. Select **Download Windows installer**. Use only a trusted Desk. The x64 build is unsigned. Ask the operator for the SHA-256 digest and compare it with `Get-FileHash .\DeskSetup.exe` before running. Follow your Windows software policy.
3. On the same laptop select **Generate pairing code** and copy the whole line, including the server address. The code works once for five minutes. A new code replaces the old one. Keep the tab open and do not share the code.
4. Run DeskSetup.exe, paste the line and confirm the server name and automatic startup. No Python installation or administrative installation is needed on this laptop.
5. Check **Devices & sync** for Connected, device name, version and last check-in. Return to Workspace, choose **New project**, then authorize a dedicated folder in the native window. Check the file count before approving upload. Folder selection never approves a Build.
6. Start with a disposable project. Check the [delivery and conflict rules](mvp-sync.md) before approving sync. An offline PC can reconnect later. It cannot deliver while asleep.

An offline paired device is different from an unpaired device. The Desk sees server registration and recent check-ins. It cannot inspect installed Windows programs. A client on the same address cannot silently replace an existing binding. Browser sessions expire after eight hours. Locking Desk invalidates any unused code from that session.

## Existing laptops and updates

**Script companion** means the older Python helper is registered. Leave it installed. The standalone installer uses a separate profile and cannot import those mappings automatically. Avoid running two workers. Retain the old device file and backups. For the original installation use [script companion instructions](mvp-https.md).

For a standalone installation, quit from the tray before running a newer trusted installer. The same profile reuses its pairing. Select **Reconnect** to skip the wait between attempts. **Quit** exits until the next sign-in. **Disable startup and quit** removes this application's matching user Run entry. To uninstall, then remove DeskCompanion.exe from `%LOCALAPPDATA%\LocalCodingDesk\Companion`. Preserve the other files for recovery. They include a private device secret, folder bindings and backups. Do not copy them to another PC or Git.

Polls normally occur every three seconds, with a ten-second retry after connection failure. In companion 6G.1 and later a separate connection reports a pending Windows decision every four seconds during folder selection, replacement and snapshot confirmation. It sends only the pending operation type with the device credential. It cannot grant permissions, consume jobs or deliver files. After 20 seconds without contact the Desk reports the laptop offline.

When **Waiting for laptop approval** appears, use Alt+Tab on the paired Windows PC. Review the folder and changed files in **Refresh project snapshot** or finish the folder picker. Confirm or cancel locally. Duplicate folder actions are blocked while waiting. Your prompt stays in the current tab. After a successful refresh, select **Preview request**. The Windows decision never grants Expert, Build or delivery consent.

For upgrades, finish open prompts and transfers first. Restart a script companion from its existing shortcut after updating the repository. For packaged installs, quit the tray worker and use the updated trusted installer. Do not start a second worker while a decision is open. Reopen Devices & sync to refresh the folder list. If the Tailscale address changes, review the server binding before pairing again. New pairings use the requesting address. Do not rotate or delete bindings during delivery.

## Operator installation

Prepare the [private web service](mvp-web.md) and follow [HTTPS setup](mvp-https.md). For a clean server without a script pairing, omit the public device argument and run the following command under the existing private Desk account with LCD_HOME set. This still verifies the PC and server share a Tailscale owner.

```sh
python3 -B scripts/enable-desk-https.py --pc YOUR_PC_TAILSCALE_IP
```

Use the generated unit and private route. Do not overwrite an existing HTTPS configuration. The user-owned web directory must be mode 700. Build from the repository root on Windows x64 with Python 3.12 and Tcl/Tk, using a private build directory outside the checkout.

```powershell
.\scripts\build-companion.ps1 -BuildDirectory "$HOME\desk-build"
& "$HOME\desk-build\Scripts\python.exe" -B tests/installer_windows.py
$check = Start-Process "$HOME\desk-build\dist\DeskSetup.exe" -ArgumentList '--self-test' -Wait -PassThru -WindowStyle Hidden
$check.ExitCode
Get-FileHash "$HOME\desk-build\dist\DeskSetup.exe"
```

Expect exit code zero. Transfer only dist/DeskSetup.exe to a private staging directory on the server. Compare the digest on both machines and install as the service user. The build directory and executable do not belong in Git.

```sh
sha256sum DeskSetup.exe
install -m 600 DeskSetup.exe "$LCD_HOME/web/DeskSetup.exe.next"
mv "$LCD_HOME/web/DeskSetup.exe.next" "$LCD_HOME/web/DeskSetup.exe"
```

Use an authenticated HTTPS browser session to check the download. No public asset route is required. New bindings reside in web/bindings with hashed device registrations in web/devices. Back these up privately. Do not share the server account across unrelated users.

## Agent Traffic

Each attempt counts local inference requests. The Developer has 120 minutes within a 150-minute job ceiling. Admission, setup, verification and cleanup share the remaining time. Both countdowns use server timestamps and are estimates. Model admission checks, individual operation deadlines, approval expiry and correction limits still apply. New runs have no fixed request cap. Historical stops remain unchanged.

Five identical consecutive completed or failed tool calls trigger an advisory. A different tool or input resets the streak, as does a successful edit, write or patch. The detector samples the most recent 1.5 MB of developer output. It does not interpret semantic similarity or detect all cycles. No warning grants permissions, retries a Build or terminates a run.
