import argparse
import json
import math
import os
import tempfile
from datetime import date, datetime, timedelta
from html import escape as e
from pathlib import Path
from zoneinfo import ZoneInfo

import sources
from briefing import assist, history, settings, study
from editorial import guidance
from ranking import enrich, select

ZONE = ZoneInfo("America/New_York")
SECTIONS = {
    "Vulnerabilities": ("Patch watch", "#b23b30"),
    "Stories": ("Security news", "#00695f"),
    "Research": ("Inside the research", "#5846a4"),
    "Releases": ("Tool updates", "#145b9b"),
    "Video": ("Watch & learn", "#975013"),
}
TABLE = 'role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"'
FONT = "font-family:Arial,Helvetica,sans-serif;overflow-wrap:anywhere;word-break:break-word;"
LABEL = (
    "font:bold 12px/18px Arial,sans-serif;letter-spacing:1px;text-transform:uppercase;"
)


def story(row, featured=False):
    why, lesson = guidance(row)
    color = SECTIONS[row["category"]][1]
    url = e(row["url"])
    summary = " ".join(row["summary"].split()).removesuffix(" [...]")
    limit = 275 if featured else 175
    if len(summary) > limit:
        summary = summary[:limit].rsplit(" ", 1)[0].rstrip(".,") + "…"
    size = "30px/35px" if featured else "21px/26px"
    source = e(row["source"])
    if featured:
        source = "Lead story &nbsp; / &nbsp; " + source
    extra = ""
    if row.get("notes"):
        extra += f'<p style="font:bold 13px Arial;color:#5846a4">{e(row["notes"])}</p>'
    if row.get("ai"):
        source += " · Local AI selection"
    for name, link in row.get("also", []):
        extra += f'<a style="font:14px Arial;color:#00695f" href="{e(link)}">Also in {e(name)} ↗</a> &nbsp; '
    action = (
        f'<p style="margin:20px 0 6px"><a href="{url}" style="display:inline-block;padding:12px 18px;background:#103c39;color:#ffffff;font:bold 15px Arial,sans-serif;border-radius:6px;text-decoration:none">Read the story &nbsp; ↗</a></p>'
        if featured
        else ""
    )
    return f"""<tr><td bgcolor="#ffffff" style="{FONT}padding:21px 6%;border-bottom:1px solid #dce3e7">
<div style="{LABEL}color:{color}">{source}</div>
<h3 style="margin:6px 0 9px;font:bold {size} Georgia,serif"><a style="color:#12283b;text-decoration:none" href="{url}">{e(row["title"])} <span style="color:{color};font:16px Arial">↗</span></a></h3>
<p style="margin:0 0 12px;font:16px/24px Arial,sans-serif;color:#384d5a">{e(summary)}</p>{extra}
<p style="margin:0 0 12px;font:15px/22px Arial,sans-serif;color:#384d5a"><strong style="color:#12283b">Why this matters</strong> &nbsp;{e(why)}</p>
<table {TABLE}><tr><td bgcolor="#ebf7f3" style="{FONT}border-left:3px solid #13927d;padding:11px 14px;color:#20493f;font-size:15px;line-height:22px"><strong style="color:#00695f">SOC takeaway</strong> &nbsp;{e(lesson)}</td></tr></table>{action}
</td></tr>"""


def render(groups, errors, day, now, study_notes=(), theme="mint"):
    count = sum(map(len, groups.values()))
    label = "Today so far" if day == now.date() else "Daily briefing"
    lead = next(iter(groups.get("Stories", [])), None)
    preview = e(lead["title"]) if lead else f"{count} security picks"
    parts = [
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Patchbreak · {day}</title></head><body style="margin:0;padding:0;background:#eef2f4">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{preview}</div>
<table {TABLE} bgcolor="#eef2f4"><tr><td align="center" style="padding:16px 0">
<table {TABLE} align="center" bgcolor="#ffffff" style="max-width:660px;table-layout:fixed;text-align:left">
<tr><td bgcolor="#10283a" style="{FONT}padding:25px 6%;border-top:6px solid #4ed9b6">
<div style="{LABEL}color:#83ebd0">{label} &nbsp; / &nbsp; {count} pick{'s' if count != 1 else ''}</div>
<h1 style="color:#ffffff;font:bold 40px/48px Arial,sans-serif;letter-spacing:-2px;margin:6px 0">Patch<span style="color:#65e3c4">break</span></h1>
<div style="color:#d4e3ec;font:16px/23px Arial,sans-serif">{day:%A, %B %d, %Y}</div></td></tr>"""
    ]
    rows = [r for items in groups.values() for r in items]
    if rows:
        minutes = max(
            1,
            math.ceil(
                sum(
                    len(
                        (
                            " ".join([r["title"], r["summary"][:175], *guidance(r)])
                        ).split()
                    )
                    for r in rows
                )
                / 200
            ),
        )
        highlights = [items[0] for items in groups.values() if items][:3]
        overview = "".join(
            f'<li style="margin:6px 0"><a style="color:#173f56;text-decoration:none" href="{e(r["url"])}">{e(r["title"])}</a></li>'
            for r in highlights
        )
        parts.append(
            f'<tr><td bgcolor="#eef6fa" style="{FONT}padding:16px 6%;color:#173f56"><strong>At a glance · {minutes} min read</strong><ul style="padding-left:19px;line-height:22px;margin:8px 0">{overview}</ul></td></tr>'
        )
    if errors:
        parts.append(
            f'<tr><td bgcolor="#fff3dc" style="{FONT}padding:14px 6%;color:#754918">Partial coverage · {e(" · ".join(errors))}</td></tr>'
        )
    if not count:
        parts.append(
            '<tr><td style="padding:24px">No matching publications in the available feeds.</td></tr>'
        )
    if lead:
        parts.append(story(lead, True))
    for key, items in groups.items():
        remaining = [item for item in items if item is not lead]
        if not remaining:
            continue
        title, color = SECTIONS[key]
        parts.append(f"""<tr><td bgcolor="#f5f7fa" style="border-left:5px solid {color};padding:14px 5%">
<h2 style="margin:0;font:bold 19px/26px Arial,sans-serif;color:{color}">{e(title)} &nbsp; <span style="font:14px Arial,sans-serif">/ {len(remaining):02}</span></h2></td></tr>""")
        parts.extend(story(item) for item in remaining)
    for heading, text in study_notes:
        content = e(text)
        if heading == "Weekend deep dive" and " https://" in text:
            body, link = text.rsplit(" ", 1)
            content = f'{e(body)} <a href="{e(link)}">Read the research ↗</a>'
        parts.append(
            f'<tr><td style="{FONT}padding:14px 6%;line-height:23px;background:#f2f6fb;color:#173f56"><strong>{e(heading)}</strong><br>{content}</td></tr>'
        )
    parts.append(f"""<tr><td bgcolor="#10283a" style="{FONT}padding:22px 6%;font-size:13px;line-height:20px;color:#d4e3ec">
<strong style="color:#83ebd0">Patchbreak</strong> &nbsp; / &nbsp; Collected {now:%b %d, %Y at %H:%M %Z}<br>
Dates reflect publication, catalog addition or release update. Study notes use topic rules.</td></tr>
</table></td></tr></table></body></html>""")
    page = "".join(parts)
    if theme == "indigo":
        page = (
            page.replace("#10283a", "#251f50")
            .replace("#65e3c4", "#d5baff")
            .replace("#4ed9b6", "#b8a0ff")
            .replace("#ebf7f3", "#f3efff")
        )
    return page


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
    parser.add_argument("--email", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--config", type=Path, default=Path(__file__).with_name("preferences.json")
    )
    parser.add_argument("--weekly", action="store_true")
    args = parser.parse_args()
    config = settings(args.config)
    sources.NY = ZoneInfo(config["timezone"])
    now = datetime.now(sources.NY)
    day = args.date or now.date() - timedelta(days=0 if args.today else 1)
    out = (args.output or Path.home() / ".local/share/patchbreak").resolve()
    out.mkdir(exist_ok=True, parents=True)
    failure = out / "delivery-pending"
    prior = failure.read_text()[:10] if args.email and failure.exists() else None
    if args.email:
        write(failure, str(day))
    rows, errors = collect(day, config["disabled"])
    enrich(rows, errors)
    previous = history(out, day)
    if prior:
        errors.append("Previous delivery unconfirmed · " + prior)
    for error in errors:
        print(error)
    groups = select(rows, day, config["interests"], previous)
    if errors and not any(groups.values()):
        raise SystemExit(
            "Incomplete coverage with no matches. Previous edition preserved."
        )
    selected = [r for items in groups.values() for r in items]
    if config["ollama_model"] and groups["Stories"]:
        assist(groups["Stories"][0], config["ollama_model"])
    notes = study(selected, previous, day, args.weekly or now.weekday() == 6)
    page = render(groups, errors, day, now, notes, config["theme"])
    write(out / f"{day}.json", json.dumps(selected))
    write(
        out / "health.json",
        json.dumps(
            {"collected": now.isoformat(), "warnings": errors, "picks": len(selected)}
        ),
    )
    path = out / f"{day}.html"
    write(path, page)
    if not args.date:
        write(out / "latest.html", page)
    print(path)
    if args.email:
        from delivery import deliver

        deliver(day, groups, errors, page, notes)
        failure.unlink()


if __name__ == "__main__":
    main()
