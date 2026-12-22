"""Send a multipart briefing using authenticated SMTP over verified TLS."""

import json
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from editorial import guidance


def compose(day, groups, errors, page, sender, recipient, notes=()):
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid()
    msg["Subject"] = f"Patchbreak · {day} · {sum(map(len, groups.values()))} picks"
    lines = [f"Patchbreak — {day}", *errors]
    for topic, items in groups.items():
        if items:
            lines.extend(["", topic.upper()])
        for item in items:
            why, lesson = guidance(item)
            lines.extend(
                [
                    item["title"],
                    item["source"],
                    item["url"],
                    item["summary"][:190],
                    f"Why this matters · {why}",
                    f"SOC takeaway · {lesson}",
                    "",
                ]
            )
            if item.get("notes"):
                lines.append(item["notes"])
            lines.extend(
                f"Also in {name} · {link}" for name, link in item.get("also", [])
            )
    lines.extend(f"{heading} — {text}" for heading, text in notes)
    if not any(groups.values()):
        lines.append("No matching publications in the available feeds.")
    msg.set_content("\n".join(lines))
    msg.add_alternative(page, subtype="html")
    return msg


def deliver(day, groups, errors, page, notes=()):
    config = json.loads(
        (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "smtp.json").read_text()
    )
    msg = compose(
        day, groups, errors, page, config["sender"], config["recipient"], notes
    )
    context = ssl.create_default_context()
    host, port = config["host"], int(config["port"])
    if port == 465:
        client = smtplib.SMTP_SSL(host, port, timeout=30, context=context)
    else:
        client = smtplib.SMTP(host, port, timeout=30)
    with client:
        if port != 465:
            client.starttls(context=context)
        client.login(config.get("username", config["sender"]), config["password"])
        client.send_message(msg)
    print(f"SMTP accepted edition {day}")
