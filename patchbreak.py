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
from editorial import excerpt, headline, highlights, overview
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
    category = row["category"]
    color = SECTIONS[category][1]
    url = e(row["url"])
    summary = excerpt(row, featured)
    size = "30px/35px" if featured else "21px/26px"
    source = e(row["source"])
    if featured:
        source = "Lead story &nbsp; / &nbsp; " + source
    badge = ""
    if row.get("product"):
        label = (
            row["title"]
            if row["source"] != "CISA KEV"
            else f"Known exploited · {row['cve']}"
        )
        badge = f'<div class="{category}" style="margin:6px 0 10px;font:bold 14px/21px Arial,sans-serif;color:{color}">{e(label)}</div>'
    extra = ""
    if row.get("notes"):
        extra += f'<p style="font:bold 13px/19px Arial,sans-serif;color:#485e70;margin:0 0 6px">{e(row["notes"])}</p>'
    if row.get("ai"):
        source += " · Local AI selection"
    for name, link in row.get("also", []):
        extra += f'<a style="font:14px Arial;color:#00695f" href="{e(link)}">Also in {e(name)}&nbsp;↗</a> &nbsp; '
    action = (
        f'<table role="presentation" cellpadding="0" cellspacing="0"><tr><td bgcolor="#103c39" style="padding:12px 18px;border-radius:6px"><a href="{url}" style="color:#ffffff;font:bold 15px/20px Arial,sans-serif;text-decoration:none">Read the story&nbsp;↗</a></td></tr></table>'
        if featured
        else ""
    )
    return f"""<tr><td bgcolor="#ffffff" style="{FONT}padding:21px 6%;border-bottom:1px solid #dce3e7">
<div class="{category}" style="{LABEL}color:{color}">{source}</div>
<h3 style="margin:6px 0 9px;font:bold {size} Georgia,serif"><a style="color:#12283b;text-decoration:none" href="{url}">{e(headline(row))}&nbsp;<span class="{category}" style="color:{color};font:16px Arial,sans-serif">↗</span></a></h3>{badge}
<p style="margin:0 0 12px;font:16px/24px Arial,sans-serif;color:#384d5a">{e(summary)}</p>{extra}
{action}
</td></tr>"""


def render(groups, errors, day, now, study_notes=(), theme="mint"):
    count = sum(map(len, groups.values()))
    label = "Today so far" if day == now.date() else "Daily briefing"
    rows = [r for items in groups.values() for r in items]
    picks = highlights(rows)
    lead = picks[0] if picks else None
    preview = e(headline(lead)) if lead else f"{count} security picks"
    parts = [
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<style>@media (prefers-color-scheme: dark){{
body,table[bgcolor="#eef2f4"]{{background:#0b1823!important}}
td[bgcolor="#ffffff"]{{background:#182836!important;border-color:#354959!important}}
td[bgcolor="#f5f7fa"],td[bgcolor="#eef6fa"],td.study{{background:#23394c!important;border-top-color:#405366!important}}
td[bgcolor="#fff3dc"]{{background:#513820!important;color:#ffe6af!important}}
td[bgcolor="#ffffff"] p,td[bgcolor="#ffffff"] a,td[bgcolor="#eef6fa"],td[bgcolor="#eef6fa"] a,td.study,td.study a{{color:#eff6ff!important}}
.Vulnerabilities{{color:#ffab9f!important}}.Stories{{color:#83ebd0!important}}.Research{{color:#cbbeff!important}}.Releases{{color:#96d4ff!important}}.Video{{color:#ffcf8c!important}}
}}</style>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Patchbreak · {day}</title></head><body style="margin:0;padding:0;background:#eef2f4">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{preview}</div>
<table {TABLE} bgcolor="#eef2f4"><tr><td align="center" style="padding:16px 0">
<!--[if mso]><table role="presentation" width="660" align="center"><tr><td><![endif]-->
<table {TABLE} align="center" bgcolor="#ffffff" style="max-width:660px;table-layout:fixed;text-align:left">
<tr><td bgcolor="#10283a" style="{FONT}padding:25px 6%;border-top:6px solid #4ed9b6">
<div style="{LABEL}color:#83ebd0">{label} &nbsp; / &nbsp; {count} pick{"s" if count != 1 else ""}</div>
<h1 style="color:#ffffff;font:bold 40px/48px Arial,sans-serif;letter-spacing:-2px;margin:6px 0">Patch<span style="color:#65e3c4">break</span></h1>
<div style="color:#d4e3ec;font:16px/23px Arial,sans-serif">{day:%A, %B %d, %Y}</div></td></tr>"""
    ]
    if rows:
        minutes = max(
            1,
            math.ceil(
                sum(
                    len((" ".join([r["title"], excerpt(r, r is lead)])).split())
                    for r in rows
                )
                / 200
            ),
        )
        bullets = "".join(
            f'<li style="margin:6px 0"><a style="color:#173f56;text-decoration:none" href="{e(r["url"])}">{e(headline(r) if r is lead else overview(r))}</a></li>'
            for r in picks
        )
        parts.append(
            f'<tr><td bgcolor="#eef6fa" style="{FONT}padding:16px 6%;color:#173f56"><strong>At a glance · {minutes} min read</strong><ul style="padding-left:19px;line-height:22px;margin:8px 0">{bullets}</ul></td></tr>'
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
<h2 class="{key}" style="margin:0;font:bold 19px/26px Arial,sans-serif;color:{color}">{e(title)} &nbsp; <span style="font:14px Arial,sans-serif">/ {len(remaining):02}</span></h2></td></tr>""")
        parts.extend(story(item) for item in remaining)
    for heading, text in study_notes:
        content = e(text)
        if heading == "Weekend deep dive" and " https://" in text:
            body, link = text.rsplit(" ", 1)
            content = f'{e(body)} <a href="{e(link)}">Read the research ↗</a>'
        parts.append(
            f'<tr><td class="study" style="{FONT}border-top:1px solid #dce3e7;padding:14px 6%;line-height:23px;background:#f2f6fb;color:#173f56"><strong>{e(heading)}</strong><br>{content}</td></tr>'
        )
    parts.append(f"""<tr><td bgcolor="#10283a" style="{FONT}padding:22px 6%;font-size:13px;line-height:20px;color:#d4e3ec">
<strong style="color:#83ebd0">Patchbreak</strong> &nbsp; / &nbsp; Collected {now:%b %d, %Y at %H:%M %Z}<br>
Dates reflect publication, catalog addition or release update.</td></tr>
</table><!--[if mso]></td></tr></table><![endif]--></td></tr></table></body></html>""")
    page = "".join(parts)
    if theme == "indigo":
        page = (
            page.replace("#10283a", "#251f50")
            .replace("#65e3c4", "#d5baff")
            .replace("#4ed9b6", "#b8a0ff")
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
    parser.add_argument(
        "--scheduled",
        action="store_true",
        help="Reserve one automatic delivery per edition",
    )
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
    claim = out / f"{day}.delivery"
    if args.scheduled and args.email and claim.exists():
        print(f"Scheduled submission already recorded for {day}: {claim.read_text()}")
        if claim.read_text() != "accepted":
            raise SystemExit(
                "Prior SMTP outcome uncertain. Check the journal before resending."
            )
        return
    failure = out / "delivery-pending"
    prior = failure.read_text()[:10] if args.email and failure.exists() else None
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
    if config["ollama_model"] and selected:
        assist(highlights(selected)[0], config["ollama_model"])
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

        write(failure, str(day))

        deliver(
            day, groups, errors, page, notes, claim=claim if args.scheduled else None
        )
        if args.scheduled:
            write(claim, "accepted")
        failure.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
