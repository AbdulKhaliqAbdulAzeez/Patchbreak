import json
import os
import smtplib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from briefing import challenge
from delivery import deliver
from editorial import excerpt, highlights
from patchbreak import main
from ranking import select
from sources import clean, fetch, product_name
from test_release import DAY, ROW


class EditorialTests(unittest.TestCase):
    def test_one_boost(self):
        row = ROW | {
            "product": "Active Directory Integration WordPress plugin",
            "score": 7.5,
        }
        pick = select([row], DAY, ["Active Directory"])["Vulnerabilities"][0]
        self.assertEqual(pick["priority"], 9.5)

    def test_publisher_and_tie(self):
        a = ROW | {
            "category": "Research",
            "source": "Microsoft Security",
            "title": "Microsoft attack analysis",
        }
        b = a | {
            "source": "Lab",
            "title": "Another attack",
            "url": "https://example.com/b",
        }
        for rows in ([a, b], [b, a]):
            picks = select(rows, DAY, ["Microsoft"])["Research"]
            self.assertEqual(picks[0]["source"], "Lab")
            self.assertNotIn("notes", picks[1])

    def test_lead(self):
        news = ROW | {
            "source": "News",
            "category": "Stories",
            "title": "Phone zero-day",
        }
        self.assertIs(highlights([ROW, news])[0], news)
        self.assertIn("Phone zero-day", challenge(news)[0][1])
        kev = ROW | {"source": "CISA KEV"}
        self.assertIs(highlights([news, kev])[0], kev)

    def test_excerpts(self):
        self.assertEqual(
            clean("Fixed <code>log</code> . The post Title appeared first on Blog."),
            "Fixed log.",
        )
        self.assertEqual(
            excerpt({"summary": "One sentence. " + "more " * 60}), "One sentence."
        )
        self.assertEqual(
            product_name(
                {}, "A vulnerability was detected in Linksys Velop LN1100 1.0.9."
            ),
            "Linksys Velop LN1100",
        )
        self.assertEqual(product_name({}, "No product given."), "")

    @patch("sources.time.sleep")
    @patch("sources.fetch_once", side_effect=[TimeoutError(), b"ok"])
    def test_feed_retry(self, request, sleep):
        self.assertEqual(fetch("https://example.org"), b"ok")
        self.assertEqual(request.call_count, 2)


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        cfg = {
            "sender": "me@example.org",
            "recipient": "me@example.org",
            "host": "example.org",
            "port": 465,
            "password": "dummy",
        }
        (Path(self.folder) / "smtp.json").write_text(json.dumps(cfg))
        self.enterContext(
            patch.dict(os.environ, {"CREDENTIALS_DIRECTORY": self.folder})
        )
        self.enterContext(patch("delivery.time.sleep"))
        self.smtp = self.enterContext(patch("delivery.smtplib.SMTP_SSL"))

    def test_retry_rejection(self):
        submit = self.smtp.return_value.send_message
        submit.side_effect = [smtplib.SMTPDataError(451, b"later"), None]
        deliver(DAY, {}, [], "test")
        self.assertEqual(submit.call_count, 2)

    def test_lost_ack(self):
        submit = self.smtp.return_value.send_message
        submit.side_effect = smtplib.SMTPServerDisconnected()
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            deliver(DAY, {}, [], "test")
        self.assertEqual(submit.call_count, 1)

    def test_permanent(self):
        self.smtp.return_value.login.side_effect = smtplib.SMTPAuthenticationError(
            535, b"denied"
        )
        with self.assertRaises(smtplib.SMTPAuthenticationError):
            deliver(DAY, {}, [], "test")
        self.assertEqual(self.smtp.call_count, 1)

    def test_duplicate_schedule(self):
        with (
            patch(
                "sys.argv",
                [
                    "patchbreak",
                    "--scheduled",
                    "--email",
                    "--date",
                    str(DAY),
                    "--output",
                    self.folder,
                ],
            ),
            patch("sources.collect", return_value=([ROW], [])),
            patch("patchbreak.enrich"),
        ):
            main()
            main()
            self.smtp.return_value.send_message.assert_called_once()

    def test_claim_lifecycle(self):
        claim = Path(self.folder) / "edition.delivery"
        client = self.smtp.return_value
        client.login.side_effect = smtplib.SMTPAuthenticationError(535, b"denied")
        with self.assertRaises(smtplib.SMTPAuthenticationError):
            deliver(DAY, {}, [], "test", claim=claim)
        self.assertFalse(claim.exists())
        client.login.side_effect = None
        client.send_message.side_effect = smtplib.SMTPDataError(550, b"rejected")
        with self.assertRaises(smtplib.SMTPDataError):
            deliver(DAY, {}, [], "test", claim=claim)
        self.assertFalse(claim.exists())
        client.send_message.side_effect = smtplib.SMTPServerDisconnected()
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            deliver(DAY, {}, [], "test", claim=claim)
        self.assertTrue(claim.exists())

    def test_missing_product(self):
        row = ROW | {"product": "", "summary": "Cisco Secure Firewall"}
        pick = select([row], DAY, ["Cisco"])["Vulnerabilities"][0]
        self.assertEqual(pick["priority"], row["score"] + 2)
        self.assertIn("Cisco", pick["notes"])
        self.assertFalse(product_name({}, "This vulnerability allows access."))
        self.assertEqual(
            product_name({}, "An issue in Foo CMS v1.2 allows access."), "Foo CMS"
        )
        self.assertEqual(
            product_name({}, "Use after free in Windows Server allows access."),
            "Windows Server",
        )

    def test_kev_headline(self):
        from editorial import overview

        row = ROW | {
            "source": "CISA KEV",
            "cve": "CVE-2026-12345",
            "title": "Added to KEV · CVE-2026-12345 Example flaw",
            "product": "Example flaw",
        }
        self.assertEqual(overview(row).count("Example flaw"), 1)
        self.assertIn("CVE-2026-12345", overview(row))
