"""Single-worker Docker scheduler. Attempt once per local day after delivery time."""

import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from briefing import settings


def due(now, clock, last):
    return now.strftime("%H:%M") >= clock and str(now.date()) != last


if __name__ == "__main__":
    stamp = Path("/data/last-attempt")
    while True:
        opts = settings(Path("preferences.json"))
        now = datetime.now(ZoneInfo(opts["timezone"]))
        if due(now, opts["time"], stamp.read_text() if stamp.exists() else ""):
            stamp.write_text(str(now.date()))
            result = subprocess.run(
                [
                    sys.executable,
                    "patchbreak.py",
                    "--output",
                    "/data",
                    "--email",
                    "--scheduled",
                ],
                check=False,
            )
            if result.returncode:
                print(
                    "Delivery failed. Check the log before retrying manually.",
                    file=sys.stderr,
                )
        time.sleep(30)
