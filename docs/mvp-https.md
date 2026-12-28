---
layout: default
title: Private HTTPS and laptop sync
---

# Open Local Coding Desk over Tailscale

[MVP.6H - Expert budgets, editing and phone access](mvp-briefs.md)

[Windows setup, pairing and execution monitoring](mvp-companion.md) · MVP.6C

Connect Tailscale and visit the HTTPS address printed during setup. Choose **Open with Tailscale**. Use **Lock desk** when finished. The tab holds an eight-hour session scoped to its tailnet address. Refreshing keeps the session. A Desk restart requires signing in again. ChatGPT account linking is separate.

The server can keep working when the laptop sleeps. Folder selection and delivery need the paired Windows user signed in, Tailscale online and the companion running. The companion polls every three seconds and retries connection failures after ten seconds. Browser login alone cannot grant access to another laptop’s files. See [folder permissions](mvp-folders.md) and [approval and delivery](mvp-sync.md).

## One-time setup

1. Complete [private WebUI setup](mvp-web.md) through the SSH launcher. Use the same repository version on the server and PC. Keep the existing config/desk.local.json profile and device registration. Both machines need Tailscale under the same owner, an untagged laptop, tailnet DNS and HTTPS enabled. Restrict access to the owner in your tailnet policy. Reserve an unused HTTPS port. Never enable Funnel.
2. On Windows run these commands from the repository. Record the PC IPv4 address and public pairing identifier. Never copy the device secret.

```powershell
tailscale ip -4
python -B scripts/desk-companion.py --id
```

3. Back up the server source, private job data and existing service configuration. Wait for transfers and Desk actions to finish. Close the SSH launcher. In the server repository as the existing Linux Desk user, substitute your actual values.

```sh
export LCD_HOME="$HOME/desk/jobs"
python3 -B scripts/enable-desk-https.py --pc YOUR_PC_TAILSCALE_IP --device YOUR_PUBLIC_IDENTIFIER --port 8447
```

4. Review the printed address and execute the printed Tailscale Serve command as administrator on the server. It routes only this port to the private Unix socket. A 502 is possible until the service starts. For a first migration from the transient launcher, check that no custom unit will be overwritten, then run these commands as the Desk user.

```sh
mkdir -p ~/.config/systemd/user
systemctl --user stop lcd-web4.service
install -m 600 "$LCD_HOME/web/lcd-web4.service" ~/.config/systemd/user/lcd-web4.service
systemctl --user daemon-reload
systemctl --user enable --now lcd-web4.service
loginctl show-user "$USER" -p Linger
tailscale serve status
```

If no transient unit exists, skip the stop command. For unattended startup the user manager needs lingering enabled by the administrator. Check for **tailnet only** and a socket with mode 600. Keep the web directory private (700). The TCP listener stays on loopback for SSH fallback. The HTTPS handler accepts identity headers only from the Unix socket. Folder polling also checks the registered laptop address and secret.

5. With Python and pythonw available, run once from Windows PowerShell, replacing the sample origin with the printed origin without a trailing slash.

```powershell
.\scripts\install-companion.ps1 -Origin 'https://your-server.your-tailnet.ts.net:8447'
```

The installer prints the status path. Check for **connected** and a timestamp advancing about every 30 seconds. Bookmark the address. Open the desk, select New project and approve the folder from the laptop. Verify a disposable project before using real files. Relocating the repository requires recreating the shortcut.

## Recovery and removal

A 403 suggests an owner, device, origin or address mismatch. For 502 check the service and socket. For a stale heartbeat check the laptop’s Tailscale connection and rerun the installer. A profile lock prevents duplicate workers. Check the latest job event for a blocked run. Older jobs stopped at 60 requests remain in history. New jobs use time limits. Reconnecting does not retry or accept a blocked job.

To return to SSH, wait for transfers to finish. Remove only Local Coding Desk Companion.lnk from shell:startup and move the profile’s https.json outside the profile. Wait for the worker to exit before launching scripts/Open Desk.cmd. Keep the device file and folder registrations. On the server remove only this route with `sudo tailscale serve --https=8447 off` using your chosen port. Move web/https.json to private backup and restart only the idle Desk user service. Do not reset unrelated Serve routes.
