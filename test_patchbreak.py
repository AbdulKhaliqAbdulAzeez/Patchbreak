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

    def test_enterprise_priority(self):
        from editorial import relevance

        base = self.row | {"source": "NVD", "category": "Vulnerabilities", "score": 10}
        server = base | {"summary": "Microsoft Exchange server", "score": 9}
        self.assertGreater(relevance(server), relevance(base))
        self.assertEqual(server["score"], 9)

    def test_summary_duplicate(self):
        second = self.row | {
            "title": "Another report",
            "summary": "CVE-2026-1234",
            "url": "https://other.example.org/",
        }
        self.assertEqual(len(select([self.row, second], self.day)["Stories"]), 1)

    def test_release_update(self):
        from unittest.mock import patch

        from sources import feed

        xml = b'<feed><entry><updated>2026-03-08T13:00:00Z</updated><title>v1</title><link href="https://example.org/v1"/></entry></feed>'
        with patch("sources.fetch", return_value=xml):
            self.assertIn("Release updated", next(feed(self.day, "Zeek"))["title"])
            self.assertEqual(list(feed(self.day, "John Hammond")), [])

    def test_compact_email(self):
        from delivery import compose

        groups = select([self.row], self.day)
        page = render(groups, [], self.day, self.now)
        msg = compose(self.day, groups, [], page, "a@example.org", "b@example.org")
        for part in msg.iter_parts():
            body = part.get_content()
            self.assertNotIn("Why this matters", body)
            self.assertNotIn("SOC takeaway", body)
            self.assertIn(self.row["url"], body)

    def test_stream_placeholders(self):
        from sources import future_episode

        self.assertTrue(future_episode(self.day, "Mar 12's news"))
        self.assertFalse(future_episode(self.day, "Mar 8's news"))
        self.assertTrue(
            future_episode(self.day.replace(month=12, day=30), "Jan 2 news")
        )

    def test_inbox_layout(self):
        groups = select([self.row], self.day)
        page = render(groups, [], self.day, self.now)
        self.assertIn('role="presentation"', page)
        self.assertIn("max-width:660px", page)
        self.assertIn("prefers-color-scheme: dark", page)
        self.assertIn("Read the story", page)
        self.assertEqual(len(groups["Stories"]), 1)
        self.assertNotIn(
            "Read the story", render(select([], self.day), [], self.day, self.now)
        )
