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
        return row["score"] + (2 if PLATFORM.search(row["summary"]) else 0)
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
