#!/bin/sh
set -eu
cd "$(dirname "$0")"
install -d -m 0700 /etc/patchbreak
install -Dm644 patchbreak.py editorial.py delivery.py sources.py -t /opt/patchbreak
install -Dm644 patchbreak.timer patchbreak.service -t /etc/systemd/system
systemctl daemon-reload
systemctl enable --now patchbreak.timer
systemctl restart patchbreak.timer
systemctl list-timers patchbreak.timer
