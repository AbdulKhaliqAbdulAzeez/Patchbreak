"""Score headlines and infrastructure relevance."""

import re

PLATFORM = re.compile(
    r"\b(windows server|microsoft (?:exchange|sharepoint|entra|365|azure)|active directory|vmware|vcenter|fortinet|fortios|fortigate|cisco|palo alto networks|citrix|ivanti|kubernetes|servicenow|linux kernel|openssh|apache (?:http server|tomcat)|oracle database|sap netweaver)\b",
    re.IGNORECASE,
)


def relevance(row):
    if row["source"] == "CISA KEV":
        return 100
    if row["source"] == "NVD":
        return row["score"] + (
            2 if PLATFORM.search(row.get("product") or row["summary"]) else 0
        )
    if row["category"] == "Video" and "/shorts/" in row["url"]:
        return -1
    title = row["title"].lower()
    if re.search(r"zero[- ]day|exploited in the wild|actively exploited", title):
        return 5
    if re.search(
        r"ransomware|breach|phishing|credential|malware|detection|incident response|data theft",
        title,
    ):
        return 3
    if re.search(r"attack|threat|vulnerabilit|defen[cs]|security|cve-", title):
        return 1
    return 0


def excerpt(row, featured=False):
    text = " ".join(row["summary"].split()).removesuffix(" [...]")
    limit = 310 if featured else 240
    ends = [
        m.end() for m in re.finditer(r'[.!?][”"]?(?=\s|$)', text) if m.end() <= limit
    ]
    if ends:
        return text[: ends[-1]]
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(".,") + "…"


def headline(row):
    return row.get("product") or row["title"]


def highlights(rows):
    def priority(row):
        if row["source"] == "CISA KEV":
            return 100
        base = row.get("priority", relevance(row))
        if row["category"] == "Vulnerabilities":
            return base - 6
        if re.search(
            r"zero[- ]day|actively exploited|exploited in the wild",
            row["title"],
            re.IGNORECASE,
        ):
            return 20
        return base

    ranked = sorted(rows, key=lambda r: (-priority(r), r["title"]))
    result = []
    for row in ranked:
        if not any(x["category"] == row["category"] for x in result):
            result.append(row)
    return (result + [r for r in ranked if r not in result])[:3]


def overview(row):
    if row["category"] == "Vulnerabilities":
        if row["source"] == "CISA KEV":
            return (
                "Known exploited · "
                + headline(row)
                + (" · " + row["cve"] if row.get("product") and row.get("cve") else "")
            )
        return headline(row) + (" · " + row["title"] if row.get("product") else "")
    text = excerpt(row)
    first = re.split(r"(?<=[.!?])\s+", text)[0]
    if (
        35 <= len(first) <= 155
        and first.endswith((".", "?", "!"))
        and not first.startswith(("Learn how", "Read more"))
    ):
        return first
    return row["title"]
