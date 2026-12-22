import argparse
import os
import re
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/New_York")
LIMITS = {"Vulnerabilities": 3, "Stories": 3, "Research": 2, "Releases": 1, "Video": 1}
QUESTIONS = [
    "Which assets are affected, and what fix does the vendor recommend?",
    "Which details has the affected organization confirmed?",
    "What evidence supports the researchers’ conclusion?",
    "What changed for defenders in this release?",
    "Which technique could you explain after watching?",
]
CSS = """
*{box-sizing:border-box}body{margin:auto;max-width:840px;padding:24px;background:#f7f6f0;color:#192e29;font:16px/1.5 system-ui}
header,footer{border-block:1px solid #abbcb3;padding:14px 0}header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between}
b{font-size:24px;letter-spacing:-1px}b:before{content:'◩ ';color:#dd542b}
small,h2,summary{font: bold 12px/1.6 monospace;letter-spacing:1px;text-transform:uppercase;color:#286455}
h1{font: bold clamp(32px,6vw,52px)/1.05 Georgia;margin:26px 0 10px;letter-spacing:-1.5px}
h2{background:#153f36;color:white;padding:7px 12px;margin:26px 0 0}
article{padding:16px 0;border-bottom:1px solid #c4ccc4;overflow-wrap:anywhere}
a{color:inherit;text-decoration:none;font:bold 22px/1.18 Georgia}a:hover{text-decoration:underline}
a:after{content:' ↗';color:#c24c23;font:18px system-ui}p{margin:6px 0}aside{padding:12px;background:#e3ece4;font-size:14px}
summary{cursor:pointer}footer{margin-top:26px;font-size:14px}details{overflow-wrap:anywhere}
"""


def select(rows, day):
    seen = set()
    groups = {k: [] for k in LIMITS}
    # Prioritize KEV and severity. Interleave publishers within other topics.
    counts = {}

    def priority(row):
        name = row["source"]
        counts[name] = counts.get(name, 0) + 1
        if name == "CISA KEV":
            return -100
        return -row.get("score", 0) if name == "NVD" else counts[name]

    for r in sorted(rows, key=priority):
        k = r["category"]
        if r["date"] != str(day) or k not in groups or len(groups[k]) >= LIMITS[k]:
            continue
        try:
            url = urlsplit(r["url"])
            if url.scheme != "https" or not url.hostname or url.username is not None:
                continue
        except ValueError:
            continue
        keys = {r["url"].split("?utm_")[0], r["title"].casefold()}
        keys.update(re.findall(r"CVE-\d{4}-\d+", r["title"].upper()))
        if seen & keys:
            continue
        seen.update(keys)
        groups[k].append(r)
    return groups


def render(groups, errors, day, now):
    count = sum(map(len, groups.values()))
    label = "Today so far" if day == now.date() else "Daily briefing"
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Patchbreak · {day}</title><style>{CSS}</style><body>
<header><b>Patchbreak</b><small>{label} / {now:%H:%M %Z}</small></header>
<h1>{day:%A, %B %d}</h1><small>{day.year} &nbsp; / &nbsp; {count} picks &nbsp; / &nbsp; {sum(bool(v) for v in groups.values())} topics</small>"""
    if errors:
        page += (
            f"<details><summary>Partial coverage · {len(errors)} source warnings</summary>"
            + "".join(f"<p>{e(x)}</p>" for x in errors)
            + "</details>"
        )
    if not count:
        page += "<p>No matching publications in the available feeds.</p>"
    for (k, items), q in zip(groups.items(), QUESTIONS):
        if not items:
            continue
        page += f"<h2>{k} / {len(items):02}</h2>"
        for r in items:
            s = " ".join(r["summary"].split())
            if len(s) > 190:
                s = s[:190].rsplit(" ", 1)[0] + "…"
            page += f"""<article><small>{e(r["source"])}</small><div><a href="{e(r["url"])}" rel="noreferrer">{e(r["title"])}</a></div><p>{e(s)}</p></article>"""
        page += f"<aside><strong>While reading</strong> · {q}</aside>"
    return (
        page
        + f"<footer>Collected {now:%b %d, %Y at %H:%M %Z} · Dates reflect publication or catalog addition. Coverage depends on available feeds.</footer></body></html>"
    )


def write(path, text):
    with tempfile.NamedTemporaryFile(
        dir=path.parent, mode="w", delete=False, encoding="utf8"
    ) as f:
        f.write(text)
    os.replace(f.name, path)


def main():
    from sources import collect

    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--today", action="store_true")
    mode.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--notify", action="store_true")
    parser.add_argument(
        "--output", type=Path, default=Path.home() / ".local/share/patchbreak"
    )
    args = parser.parse_args()
    now = datetime.now(ZONE)
    day = args.date or now.date() - timedelta(days=0 if args.today else 1)
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    rows, errors = collect(day)
    for error in errors:
        print(error)
    groups = select(rows, day)
    if errors and not any(groups.values()):
        raise SystemExit(
            "Incomplete coverage with no matches. Previous edition preserved."
        )
    page = render(groups, errors, day, now)
    path = out / f"{day}.html"
    write(path, page)
    if not args.date:
        write(out / "latest.html", page)
    print(path)
    if args.notify:
        first = next(
            (v[0]["title"] for v in groups.values() if v), "No matching stories"
        )
        result = subprocess.run(
            [
                "notify-send",
                "-A",
                "read=Read briefing",
                "--",
                f"Patchbreak · {day}",
                e(first),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if result.stdout.strip() == "read":
            subprocess.run(["xdg-open", str(path)], check=True)


if __name__ == "__main__":
    main()
