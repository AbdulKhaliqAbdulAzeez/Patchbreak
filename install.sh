#!/bin/sh
set -eu
cd "$(dirname "$0")"
install -Dm644 patchbreak.py sources.py -t "$HOME/.local/lib/patchbreak"
install -Dm644 patchbreak.timer patchbreak.service -t "$HOME/.config/systemd/user"
systemctl --user daemon-reload
systemctl --user enable --now patchbreak.timer
systemctl --user restart patchbreak.timer
systemctl --user list-timers patchbreak.timer
