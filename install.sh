#!/bin/sh
set -eu
cd "$(dirname "$0")"
install -d -m 0700 /etc/patchbreak
config=/etc/patchbreak/preferences.json
if [ ! -f "$config" ]; then install -m 600 preferences.json "$config"; fi
python3 - "$config" <<'PY'
import sys
from pathlib import Path
from briefing import settings
config=settings(Path(sys.argv[1]))
timer=Path('patchbreak.timer').read_text().replace('07:00:00 America/New_York',config['time']+':00 '+config['timezone'])
Path('/etc/systemd/system/patchbreak.timer').write_text(timer)
PY
install -Dm644 patchbreak.py briefing.py ranking.py editorial.py delivery.py sources.py -t /opt/patchbreak
install -Dm644 patchbreak.service -t /etc/systemd/system
systemctl daemon-reload
systemctl enable --now patchbreak.timer
systemctl restart patchbreak.timer
systemctl list-timers patchbreak.timer
