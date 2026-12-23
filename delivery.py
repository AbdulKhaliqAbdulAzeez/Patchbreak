"""Send a multipart briefing using authenticated SMTP over verified TLS."""

import json
import os
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from editorial import excerpt, headline, highlights, overview


def compose(day, groups, errors, page, sender, recipient, notes=()):
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid()
    msg["Subject"] = f"Patchbreak · {day} · {sum(map(len, groups.values()))} picks"
    lines = [f"Patchbreak — {day}", *errors]
    picks = highlights([r for items in groups.values() for r in items])
    if picks:
        lines.append("At a glance")
        lines.extend(
            f"- {headline(r) if r is picks[0] else overview(r)} {r['url']}"
            for r in picks
        )
    for topic, items in groups.items():
        if items:
            lines.extend(["", topic.upper()])
        for item in items:
            lines.extend(
                [
                    overview(item)
                    if item["category"] == "Vulnerabilities"
                    else headline(item),
                    item["source"],
                    item["url"],
                    excerpt(item, item is picks[0]),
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


def deliver(day, groups, errors, page, notes=(), claim=None):
    config = json.loads(
        (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "smtp.json").read_text()
    )
    msg = compose(
        day, groups, errors, page, config["sender"], config["recipient"], notes
    )
    context = ssl.create_default_context()
    host, port = config["host"], int(config["port"])
    for delay in (2, 5, None):
        submitting = False
        client = None
        try:
            if port == 465:
                client = smtplib.SMTP_SSL(host, port, timeout=20, context=context)
            else:
                client = smtplib.SMTP(host, port, timeout=20)
                client.starttls(context=context)
            client.login(config.get("username", config["sender"]), config["password"])
            if claim is not None:
                with claim.open("x") as record:
                    record.write(
                        "submission started; check journal before manual resend"
                    )
            submitting = True
            client.send_message(msg)
            break
        except OSError as exc:
            if isinstance(exc, FileExistsError):
                raise
            if (
                submitting
                and claim is not None
                and isinstance(
                    exc, (smtplib.SMTPResponseException, smtplib.SMTPRecipientsRefused)
                )
            ):
                claim.unlink()
            # A lost final acknowledgement can mean the message was accepted.
            # Retry only before submission or after an explicit temporary rejection.
            if isinstance(exc, smtplib.SMTPResponseException):
                temporary = 400 <= exc.smtp_code < 500
            elif isinstance(exc, smtplib.SMTPRecipientsRefused):
                temporary = bool(exc.recipients) and all(
                    400 <= code < 500 for code, _ in exc.recipients.values()
                )
            else:
                temporary = not submitting and not isinstance(
                    exc, (ssl.SSLError, smtplib.SMTPNotSupportedError)
                )
            if not temporary or delay is None:
                raise
            time.sleep(delay)
        finally:
            if client:
                client.close()
    print(f"SMTP accepted edition {day}")
