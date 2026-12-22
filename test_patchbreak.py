import unittest
from typing import ClassVar

from patchbreak import ZONE, datetime, render, select


class Briefing(unittest.TestCase):
    now = datetime(2026, 3, 8, 7, tzinfo=ZONE)
    day = now.date()
    row: ClassVar[dict] = {
        "title": "CVE-2026-1234 <script>",
        "url": "https://example.org/",
        "category": "Stories",
        "date": str(day),
        "summary": "<img>",
        "source": "A&B",
    }

    def test_escape(self):
        result = render(select([self.row], self.day), ["<script>"], self.day, self.now)
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;img&gt;", result)

    def test_filter(self):
        for override in [
            {"url": "javascript:void(0)"},
            {"date": "2026-03-07"},
            {"url": "https://[bad"},
        ]:
            self.assertFalse(select([self.row | override], self.day)["Stories"])

    def test_duplicate(self):
        rows = [
            self.row,
            self.row | {"title": "New CVE-2026-1234", "url": "https://example.org/2"},
        ]
        self.assertEqual(len(select(rows, self.day)["Stories"]), 1)

    def test_cap(self):
        rows = [
            self.row | {"title": str(i), "url": f"https://example.org/{i}"}
            for i in range(9)
        ]
        self.assertEqual(len(select(rows, self.day)["Stories"]), 3)

    def test_priority(self):
        rows = [
            self.row
            | {
                "title": str(i),
                "url": f"https://example.org/{i}",
                "category": "Vulnerabilities",
                "source": "NVD",
                "score": i,
            }
            for i in range(7, 11)
        ]
        rows.append(self.row | {"source": "CISA KEV", "category": "Vulnerabilities"})
        picks = select(rows, self.day)["Vulnerabilities"]
        self.assertEqual([r["title"] for r in picks], [self.row["title"], "10", "9"])

    def test_dst(self):
        from sources import local_day

        self.assertEqual(str(local_day("2026-03-08T04:59:59Z")), "2026-03-07")
        self.assertEqual(str(local_day("2026-03-09T03:59:59Z")), "2026-03-08")
        self.assertEqual(str(local_day("2026-11-02T04:59:59Z")), "2026-11-01")

    def test_email(self):
        from delivery import compose

        groups = select([self.row], self.day)
        page = render(groups, [], self.day, self.now)
        msg = compose(
            self.day, groups, [], page, "sender@example.org", "reader@example.org"
        )
        self.assertIn(self.row["url"], msg.get_body(("plain",)).get_content())
        self.assertIn("&lt;script&gt;", msg.get_body(("html",)).get_content())
        self.assertEqual(msg["To"], "reader@example.org")

    def test_smtp(self):
        import json
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from delivery import deliver

        groups = select([self.row], self.day)
        page = render(groups, [], self.day, self.now)
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, {"CREDENTIALS_DIRECTORY": folder}),
            patch("delivery.smtplib.SMTP_SSL") as smtp,
        ):
            config = {
                "host": "smtp.example.org",
                "port": 465,
                "sender": "a@example.org",
                "recipient": "b@example.org",
                "password": "dummy",
            }
            (Path(folder) / "smtp.json").write_text(json.dumps(config))
            deliver(self.day, groups, [], page)
            client = smtp.return_value
            client.login.assert_called_once_with(config["sender"], config["password"])
            client.send_message.assert_called_once()
            self.assertEqual(
                client.send_message.call_args.args[0]["To"], config["recipient"]
            )
