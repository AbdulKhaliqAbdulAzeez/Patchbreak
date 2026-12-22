"""Collect publisher metadata for one New York calendar day."""

import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
FEEDS = {
    "BleepingComputer": ("Stories", "https://www.bleepingcomputer.com/feed/"),
    "The Hacker News": ("Stories", "https://feeds.feedburner.com/TheHackersNews"),
    "Cisco Talos": ("Research", "https://blog.talosintelligence.com/rss/"),
    "Microsoft Security": (
        "Research",
        "https://www.microsoft.com/en-us/security/blog/feed/",
    ),
    "Zeek": ("Releases", "https://github.com/zeek/zeek/releases.atom"),
    "osquery": ("Releases", "https://github.com/osquery/osquery/releases.atom"),
    "John Hammond": (
        "Video",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UCVeW9qkBjo3zosnqUbG7CFw",
    ),
    "LiveOverflow": (
        "Video",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UClcE-kVhqyiHCcjYwcpfj9w",
    ),
    "Google Threat Intelligence": (
        "Research",
        "https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/",
    ),
    "CrowdStrike": ("Research", "https://www.crowdstrike.com/en-us/blog/feed/"),
    "Unit 42": ("Research", "https://unit42.paloaltonetworks.com/feed/"),
    "SentinelLabs": ("Research", "https://www.sentinelone.com/labs/feed/"),
    "Recorded Future": ("Research", "https://www.recordedfuture.com/feed"),
    "Elastic": ("Research", "https://www.elastic.co/security-labs/rss/feed.xml"),
    "Rapid7": ("Research", "https://www.rapid7.com/blog/rss/"),
    "KrebsOnSecurity": ("Stories", "https://krebsonsecurity.com/feed/"),
    "Dark Reading": ("Stories", "https://www.darkreading.com/rss.xml"),
    "SecurityWeek": ("Stories", "https://www.securityweek.com/feed/"),
    "The Record": ("Stories", "https://therecord.media/feed"),
    "CyberScoop": ("Stories", "https://cyberscoop.com/feed/"),
    "UK NCSC": (
        "Stories",
        "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml",
    ),
    "CERT/CC": ("Stories", "https://www.kb.cert.org/vuls/atomfeed/"),
    "CISA Advisories": (
        "Stories",
        "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    ),
    "SANS ISC": ("Research", "https://isc.sans.edu/rssfeed.xml"),
    "AWS Security": ("Research", "https://aws.amazon.com/blogs/security/feed/"),
    "Google Cloud Security": (
        "Research",
        "https://cloudblog.withgoogle.com/products/identity-security/rss/",
    ),
    "Wiz": ("Research", "https://www.wiz.io/blog/rss.xml"),
    "Black Hills Information Security": (
        "Research",
        "https://www.blackhillsinfosec.com/feed/",
    ),
    "The Cyber Mentor": (
        "Video",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UC0ArlFuFYMpEewyRBzdLHiw",
    ),
    "Simply Cyber": (
        "Video",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UCG-48Ki-b6W_siaUkukJOSw",
    ),
    "Sigma": ("Releases", "https://github.com/SigmaHQ/sigma/releases.atom"),
    "Suricata": ("Releases", "https://github.com/OISF/suricata/releases.atom"),
    "Wazuh": ("Releases", "https://github.com/wazuh/wazuh/releases.atom"),
    "YARA": ("Releases", "https://github.com/VirusTotal/yara/releases.atom"),
    "Velociraptor": (
        "Releases",
        "https://github.com/Velocidex/velociraptor/releases.atom",
    ),
    "Security Onion": (
        "Releases",
        "https://github.com/Security-Onion-Solutions/securityonion/releases.atom",
    ),
    "Wireshark": ("Releases", "https://github.com/wireshark/wireshark/releases.atom"),
    "Black Hills Videos": (
        "Video",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ2U9Dq9NckqHMbcUupgF0A",
    ),
}
SOURCES = (*FEEDS, "CISA KEV", "NVD")
KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
NVD = "https://services.nvd.nist.gov/rest/json/cves/2.0?"


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise ValueError("insecure redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    request = Request(url, headers={"User-Agent": "Patchbreak/1.0"})
    with build_opener(SecureRedirect).open(request, timeout=15) as response:
        data = response.read(16_000_001)
    if len(data) > 16_000_000:
        raise ValueError("feed too large")
    return data


def clean(value):
    return " ".join(unescape(re.sub("<[^>]*>", " ", value)).split())


def item(day, source, title, url, summary, category="Vulnerabilities", **extra):
    return dict(
        date=day.isoformat(),
        source=source,
        title=clean(title),
        url=url,
        summary=clean(summary)[:600],
        category=category,
        **extra,
    )


def local_day(raw):
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        dt = parsedate_to_datetime(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(NY).date()


def future_episode(day, title):
    # Some channels publish livestream placeholders days in advance.
    match = re.search(
        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? +([0-9]{1,2})\b",
        title,
        re.IGNORECASE,
    )
    if not match:
        return False
    month = [
        "jan",
        "feb",
        "mar",
        "apr",
        "may",
        "jun",
        "jul",
        "aug",
        "sep",
        "oct",
        "nov",
        "dec",
    ].index(match[1].lower()) + 1
    try:
        episode = day.replace(month=month, day=int(match[2]))
    except ValueError:
        return False
    distance = (episode - day).days
    return 0 < distance <= 60 or distance < -305


def feed(day, source):
    category, url = FEEDS[source]
    root = ET.fromstring(fetch(url))
    if root.tag.split("}")[-1] not in ("rss", "feed", "RDF"):
        raise ValueError("unexpected feed format")
    for node in root.findall(".//{*}item") + root.findall("{*}entry"):
        raw = (
            node.findtext("{*}published")
            or node.findtext("{*}pubDate")
            or node.findtext("{*}date")
        )
        updated = not raw and category == "Releases"
        if updated:
            raw = node.findtext("{*}updated")
        if not raw or local_day(raw.strip()) != day:
            continue
        link = next(
            (
                e.get("href") or e.text
                for e in node.findall("{*}link")
                if e.get("rel", "alternate") == "alternate"
            ),
            None,
        )
        title = node.findtext("{*}title")
        if title and link and link.strip().startswith("https://"):
            summary = (
                node.findtext("{*}description")
                or node.findtext("{*}summary")
                or node.findtext("{*}content")
                or node.findtext(".//{*}description")
                or ""
            )
            if category == "Video" and future_episode(day, title):
                continue
            if updated:
                title = f"{source} · Release updated · {title}"
            yield item(day, source, title, link.strip(), summary, category)


def kev(day):
    for v in json.loads(fetch(KEV))["vulnerabilities"]:
        if v["dateAdded"] == day.isoformat():
            cid = v["cveID"]
            yield item(
                day,
                "CISA KEV",
                f"Added to KEV · {cid} {v['vulnerabilityName']}",
                "https://www.cisa.gov/known-exploited-vulnerabilities-catalog?search="
                + cid,
                v["shortDescription"] + " " + v["requiredAction"],
            )


def nvd(day):
    start = datetime.combine(day, datetime.min.time(), NY)
    end = start + timedelta(days=1) - timedelta(milliseconds=1)
    params = {
        "pubStartDate": start.isoformat(timespec="milliseconds"),
        "pubEndDate": end.isoformat(timespec="milliseconds"),
        "startIndex": 0,
    }
    while True:
        page = json.loads(fetch(NVD + urlencode(params)))
        for record in page["vulnerabilities"]:
            v = record["cve"]
            scores = [
                m["cvssData"]["baseScore"]
                for k, values in v["metrics"].items()
                if k.startswith(("cvssMetricV3", "cvssMetricV4"))
                for m in values
            ]
            score = max(scores, default=0)
            if score < 7 or local_day(v["published"]) != day:
                continue
            cid = v["id"]
            link = next(
                (
                    r["url"]
                    for r in v["references"]
                    if "Vendor Advisory" in r.get("tags", [])
                    and r["url"].startswith("https://")
                ),
                "https://nvd.nist.gov/vuln/detail/" + cid,
            )
            desc = next(
                (d["value"] for d in v["descriptions"] if d["lang"] == "en"), ""
            )
            level = "Critical" if score >= 9 else "High"
            yield item(
                day, "NVD", f"{cid} · {level} CVSS {score}", link, desc, score=score
            )
        params["startIndex"] += len(page["vulnerabilities"])
        if params["startIndex"] >= page["totalResults"]:
            return
        if not page["vulnerabilities"]:
            raise ValueError("incomplete NVD response")


def collect(day, disabled=()):
    rows, errors = [], []
    with ThreadPoolExecutor(max_workers=10) as pool:
        jobs = {}
        for name in SOURCES:
            if name in disabled:
                continue
            records = (
                kev(day)
                if name == "CISA KEV"
                else nvd(day)
                if name == "NVD"
                else feed(day, name)
            )
            jobs[name] = pool.submit(list, records)
        for name, job in jobs.items():
            try:
                rows.extend(job.result())
            except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as exc:
                errors.append(f"{name}: {exc}")
    return rows, errors
