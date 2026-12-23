"""Group coverage and prioritize public advisories without profiling local assets."""

import json
import re
from http.client import HTTPException
from urllib.parse import urlsplit

from editorial import PLATFORM, relevance
from sources import fetch

CVE = re.compile(r"\bCVE-\d{4}-\d+\b", re.IGNORECASE)
PROMO = re.compile(
    r"\b(sponsored|advertorial|paid post|partner content|register for (?:our|this) webinar)\b",
    re.IGNORECASE,
)
LIMITS = {"Vulnerabilities": 3, "Stories": 3, "Research": 2, "Releases": 1, "Video": 1}


def ids(row):
    return set(CVE.findall((row["title"] + " " + row["summary"]).upper()))


def enrich(rows, errors):
    targets = {}
    for r in rows:
        keys = {r["cve"]} if r.get("cve") else ids(r)
        if len(keys) == 1:
            targets.setdefault(next(iter(keys)), []).append(r)
    keys = sorted(targets)
    for i in range(0, len(keys), 60):
        try:
            result = json.loads(
                fetch(
                    "https://api.first.org/data/v1/epss?cve="
                    + ",".join(keys[i : i + 60])
                )
            )
            for item in result["data"]:
                score = float(item["epss"])
                if 0 <= score <= 1:
                    for r in targets.get(item["cve"], []):
                        r.update(epss=score, epss_date=item["date"])
        except (HTTPException, OSError, ValueError, KeyError, TypeError):
            errors.append("FIRST EPSS incomplete")
            break


def words(r):
    return set(re.findall(r"[a-z0-9]{4,}", r["title"].lower())) - {
        "from",
        "with",
        "that",
        "this",
        "after",
        "into",
        "over",
        "more",
        "their",
        "about",
        "security",
        "cyber",
    }


def related(a, b):
    if (
        a["url"].split("?utm_")[0] == b["url"].split("?utm_")[0]
        or a["title"].casefold() == b["title"].casefold()
    ):
        return True
    left, right = ids(a), ids(b)
    if left and right:
        return left == right
    x, y = words(a), words(b)
    return len(x & y) >= 4 and len(x & y) / len(x | y) >= 0.55


def allowed(r):
    try:
        url = urlsplit(r["url"])
        return (
            url.scheme == "https"
            and url.hostname
            and url.username is None
            and not PROMO.search(r["title"] + " " + r["summary"][:100])
        )
    except ValueError:
        return False


def select(rows, day, interests=(), previous=()):
    groups = {key: [] for key in LIMITS}
    past = {key for row in previous for key in ids(row)}
    candidates = []
    for original in rows:
        if (
            original["date"] != str(day)
            or original["category"] not in groups
            or not allowed(original)
        ):
            continue
        r = dict(original, also=[])
        text = (r["title"] + " " + r["summary"]).casefold()
        if r["source"] == "NVD":
            text = (r.get("product") or text).casefold()
        matches = [
            v
            for v in interests
            if v.casefold() not in r["source"].casefold()
            and re.search(r"(?<!\w)" + re.escape(v.casefold()) + r"(?!\w)", text)
        ]
        platform = r["source"] == "NVD" and PLATFORM.search(
            r.get("product") or r["summary"]
        )
        score = (
            relevance(r) + 4 * r.get("epss", 0) + (2 if matches and not platform else 0)
        )
        if r["source"] in ("CERT/CC", "CISA Advisories", "UK NCSC"):
            score += 1
        r["priority"] = score
        labels = ["Interest · " + ", ".join(matches[:2])] if matches else []
        if r["category"] != "Vulnerabilities" and len(ids(r)) == 1:
            labels.append(next(iter(ids(r))))
        if ids(r) & past:
            labels.append("Previously covered CVE")
        if "epss" in r and r["source"] == "NVD":
            labels.append(f"EPSS {r['epss']:.2%} · {r['epss_date']}")
        if labels:
            r["notes"] = " · ".join(labels)
        candidates.append((score, r))
    selected = []
    used = set()
    deferred = []

    def consider(r, first):
        topic = r["category"]
        for other in selected:
            if related(other, r):
                if (
                    r["source"] != other["source"]
                    and len(other["also"]) < 2
                    and r["url"] != other["url"]
                ):
                    pair = (r["source"], r["url"])
                    if pair not in other["also"]:
                        other["also"].append(pair)
                return
        if len(groups[topic]) >= LIMITS[topic]:
            return
        if first and topic != "Vulnerabilities" and r["source"] in used:
            deferred.append(r)
            return
        selected.append(r)
        groups[topic].append(r)
        used.add(r["source"])

    for _, r in sorted(
        candidates,
        key=lambda pair: (
            -pair[0],
            -relevance(pair[1]),
            pair[1]["title"],
            pair[1]["url"],
        ),
    ):
        consider(r, True)
    for r in deferred:
        consider(r, False)
    return groups
