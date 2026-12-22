import json
import unittest
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from briefing import assist, settings, study
from patchbreak import main
from ranking import enrich, select
from schedule import due

DAY = date(2026, 12, 21)
ROW = {
    "source": "NVD",
    "title": "CVE-2026-12345",
    "summary": "One. Two.",
    "category": "Vulnerabilities",
    "url": "https://example.org/1",
    "date": str(DAY),
    "score": 8,
}


class Release(unittest.TestCase):
    def test_ep(self):
        rows = [ROW.copy()]
        with patch(
            "ranking.fetch",
            return_value=json.dumps(
                {"data": [{"cve": ROW["title"], "epss": "0.42", "date": str(DAY)}]}
            ),
        ):
            enrich(rows, [])
        self.assertIn("42.00%", select(rows, DAY)["Vulnerabilities"][0]["notes"])
        errors = []
        with patch("ranking.fetch", side_effect=TimeoutError):
            enrich(rows, errors)
        self.assertTrue(errors)

    def test_cluster(self):
        other = ROW | {
            "source": "Other",
            "url": "https://example.com",
            "category": "Stories",
        }
        result = select(
            [ROW, other, other | {"source": "Ad", "title": "Sponsored software"}],
            DAY,
            previous=[ROW],
        )
        self.assertFalse(result["Stories"])
        pick = result["Vulnerabilities"][0]
        self.assertEqual(pick["also"], [("Other", "https://example.com")])
        self.assertIn("Previously covered", pick["notes"])

    def test_preferences(self):
        values = settings(Path("preferences.json"))
        self.assertIn(values["theme"], ["mint", "indigo"])
        custom = ROW | {"title": "Linux", "url": "https://example.com", "score": 7}
        self.assertEqual(
            select([ROW, custom], DAY, ["Linux"])["Vulnerabilities"][0]["title"],
            "Linux",
        )

    def test_schedule(self):
        now = datetime(2026, 12, 21, 8)
        self.assertTrue(due(now, "07:00", ""))
        self.assertFalse(due(now, "07:00", str(DAY)))
        self.assertFalse(due(now, "09:00", ""))

    def test_quiz(self):
        prior = ROW | {"category": "Research", "date": "2026-12-20"}
        notes = dict(study([ROW], [prior], DAY, True))
        self.assertIn("2 archived days", notes["Week in review"])
        self.assertIn("Weekend deep dive", notes)
        self.assertIn("Quiz answers", notes)
        self.assertNotIn("Week in review", dict(study([ROW], [], DAY, False)))

    def test_ollama(self):
        s = "A long sentence describing the opening of a report."
        t = "A useful sentence describing the outcome of the incident."
        row = ROW | {"summary": s + " " + t}
        with patch("briefing.build_opener") as client:
            read = client.return_value.open.return_value.__enter__.return_value.read
            read.return_value = json.dumps({"response": '{"index": 74}'})
            assist(row, "test")
            self.assertNotIn("ai", row)
            read.return_value = json.dumps({"response": '{"index": 1}'})
            assist(row, "test")
            self.assertEqual(row["summary"], t)

    def test_failure(self):
        with (
            TemporaryDirectory() as folder,
            patch(
                "sys.argv",
                ["patchbreak", "--date", str(DAY), "--output", folder, "--email"],
            ),
            patch("sources.collect", return_value=([ROW], [])),
            patch("patchbreak.enrich"),
            patch("delivery.deliver", side_effect=[OSError, None]) as mail,
        ):
            with self.assertRaises(OSError):
                main()
            main()
            self.assertIn("unconfirmed", mail.call_args.args[2][0])
            self.assertFalse((Path(folder) / "delivery-pending").exists())
