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
