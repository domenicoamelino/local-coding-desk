#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
: "${LCD_HOME:?Set an absolute private LCD_HOME}"
umask 077
if ! systemctl --user is-active --quiet lcd-web4.service; then
  if [ -f "$HOME/.config/systemd/user/lcd-web4.service" ]; then
    systemctl --user start lcd-web4.service
  else
    systemd-run --user --collect --unit=lcd-web4 --setenv=LCD_HOME="$LCD_HOME" \
    --property=UMask=0077 --working-directory="$PWD" /usr/bin/python3 -B apps/server/webdesk.py serve >&2
  fi
fi
python3 -B - <<'PY'
import time, http.client
for _ in range(50):
    try:
        conn=http.client.HTTPConnection('127.0.0.1',18746,timeout=2)
        conn.request('GET','/state')
        if conn.getresponse().status==401:break
    except OSError:pass
    finally:conn.close()
    time.sleep(.5)
else:raise SystemExit('Desk unavailable')
PY
