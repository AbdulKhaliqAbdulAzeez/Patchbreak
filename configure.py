"""Interactive setup for systemd. Run with sudo from a trusted checkout."""

import getpass
import json
import os
import subprocess
from pathlib import Path

from briefing import settings


def ask(label, default):
    return input(f"{label} [{default}]: ").strip() or default


def configure():
    if os.geteuid():
        raise SystemExit("Use sudo python3 configure.py")
    os.chdir(Path(__file__).resolve().parent)
    root = Path("/etc/patchbreak")
    root.mkdir(mode=0o700, exist_ok=True)
    target = root / "preferences.json"
    opts = settings(target if target.exists() else Path("preferences.json"))
    for key in ("time", "timezone", "theme"):
        opts[key] = ask(key, opts[key])
    for key in ("interests", "disabled"):
        text = ask(key + " (comma separated, - clears)", ", ".join(opts[key]))
        opts[key] = (
            [] if text == "-" else [s.strip() for s in text.split(",") if s.strip()]
        )
    temp = root / "preferences.new"
    temp.write_text(json.dumps(opts, indent=2))
    settings(temp)
    smtp = root / "smtp.json"
    if not smtp.exists() or ask("Replace existing SMTP account? y/n", "n") == "y":
        sender = input("Sender address: ").strip()
        cfg = {
            "host": ask("SMTP host", "smtp.gmail.com"),
            "port": int(ask("Port", "465")),
            "sender": sender,
            "recipient": ask("Recipient", sender),
            "username": ask("Username", sender),
            "password": getpass.getpass("SMTP app password: "),
        }
        if not all(cfg.values()):
            raise SystemExit("Missing SMTP setting")
        staged = root / "smtp.new"
        staged.write_text(json.dumps(cfg))
        staged.chmod(0o600)
        staged.replace(smtp)
    temp.replace(target)
    subprocess.run(["sh", "install.sh"], check=True)


if __name__ == "__main__":
    configure()
