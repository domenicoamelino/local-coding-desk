# UM870 OpenCode Web pilot

The isolated service opens /task, a disposable Git repository backed by ~/ai-coding/web/invoice. The original invoice files are staged for comparison. No personal repository is mounted. Runtime state lives in ~/ai-coding/web/data. The web service has its own persistent password outside Git.

## Direct access verified on 17 December 2026

Connect to Tailscale and open [OpenCode Web](https://HOST.example.invalid:8444/). Choose Use password and keep the current server address. Retrieve the password privately in Windows PowerShell.

    ssh operator@192.0.2.1 'cat ~/ai-coding/web/password'

Select the task project on the pilot branch and start a new session. The Windows Edge check used TLS 1.3 without forwarding. The API returned 401 without credentials and with an incorrect password, then 200 with valid credentials. Gemma read /task/invoice.py and the answer persisted across a browser reload. The service restart was tested separately. A full host reboot and tailnet grants review remain unverified.

## Optional SSH fallback from Windows

Connect Tailscale. For immediate private access run the following in PowerShell and keep that terminal open.

    ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:14196:127.0.0.1:4096 operator@192.0.2.1

Open http://127.0.0.1:14196 in the browser. The browser connects to the laptop's loopback port and the remote leg is protected by SSH over Tailscale. Stop the tunnel with Ctrl+C.

Retrieve the generated password in a second private terminal. Do not send it to chat or save it in the repository.

    ssh operator@192.0.2.1 'cat ~/ai-coding/web/password'

Choose Use password, keep the current server address, and connect. Select Add project, /task, Select folder and New session. Use the task project on the pilot branch. The historical repo session was a connectivity test only. Use the model selector to switch from gemma4:26b to qwen3.5:9b-q8_0 manually. Model loading is on demand. Check ollama ps during generation for 32768 context. The first request may take longer. If a model stalls, interrupt it and select the fallback in a fresh session. Do not share browser profiles or credentials.

## Direct private HTTPS

The route is active. Only if it goes missing, an administrator can restore it on the UM870.

    sudo tailscale serve --bg --https=8444 http://127.0.0.1:4096

Inspect tailscale serve status. Preserve ports 443 and 8443. The expected address after activation is https://HOST.example.invalid:8444/. Check tailnet grants for device access. Do not enable Funnel. Remove only the new port if needed.

    sudo tailscale serve --https=8444 off

## Operations on the UM870

    systemctl --user status um870-code.service um870-front.socket
    systemctl --user restart um870-code.service
    systemctl --user stop um870-front.socket um870-front.service um870-code.service
    systemctl --user start um870-code.service um870-front.socket
    git -C ~/ai-coding/web/invoice diff

The user manager has lingering enabled. Restart interrupts active tasks. Unit sources are in ~/ai-coding/platform/web3 and installed in ~/.config/systemd/user. For password rotation, stop the units, replace ~/ai-coding/web/password with one random 48-character line under mode 0600 and restart. Keep the web data directory private. The service is a supervised pilot. Session state is writable and the sandbox shares an OS user with the host outside its namespace. Do not add sensitive projects yet.
