"""Deterministic study prompts. Never infer local compromise from a headline."""

import re

PLATFORM = re.compile(
    r"\b(windows server|microsoft (?:exchange|sharepoint|entra|365|azure)|active directory|vmware|vcenter|fortinet|fortios|fortigate|cisco|palo alto networks|citrix|ivanti|kubernetes|servicenow|linux kernel|openssh|apache (?:http server|tomcat)|oracle database|sap netweaver)\b",
    re.IGNORECASE,
)
TOPICS = [
    (
        r"ransomware|extortion",
        "Extortion can involve stolen data even when files remain accessible.",
        "Separate evidence of outbound transfers from evidence of file encryption.",
    ),
    (
        r"phishing|spoofing|business email compromise",
        "An email can lead to account access without a malware alert.",
        "Trace delivery, link clicks and subsequent sign-ins on one timeline.",
    ),
    (
        r"credential|password|token theft|infostealer|identity|oauth",
        "A stolen session can leave a different trail from a password login.",
        "Compare sign-in events, token use and new application permissions.",
    ),
    (
        r"zero[- ]day|exploited in the wild|active exploitation",
        "Exposure before a patch can leave a gap in the investigation timeline.",
        "Find the earliest reported activity and compare it with patch dates and log retention.",
    ),
    (
        r"breach|data theft|expos|data leak",
        "Access to a system and confirmed data theft are different findings.",
        "Identify what the organization confirmed and which records could establish the scope.",
    ),
    (
        r"malware|backdoor|trojan|loader|botnet",
        "A file appearing on a device does not establish execution.",
        "Look for a parent process, child processes and related network connections.",
    ),
    (
        r"cloud|\baws\b|azure|iam\b",
        "Cloud changes can happen entirely through management APIs.",
        "Identify the principal, API action and resource in an audit event.",
    ),
    (
        r"\bai\b|agentic|llm|artex",
        "An automated agent can act through permissions granted to a user or service.",
        "Map a reported action to its identity, tool permissions and audit trail.",
    ),
]
DEFAULTS = {
    "Stories": (
        "Early incident reports can mix allegations and confirmed findings.",
        "Separate the source’s evidence from claims that still need confirmation.",
    ),
    "Research": (
        "Research is most useful when the behavior can be observed locally.",
        "Choose one behavior and name the log field that would reveal it.",
    ),
    "Releases": (
        "Tool updates can change alert behavior or available telemetry.",
        "Check the release notes for compatibility changes and choose a regression test.",
    ),
    "Video": (
        "A demonstration can connect a technique to observable evidence.",
        "Pause at one action and predict which log entry it would create.",
    ),
}


def guidance(row):
    title = row["title"]
    if row["source"] == "CISA KEV":
        return (
            "CISA has documented exploitation. The catalog date is not the first attack date.",
            "Match the affected versions to inventory and check the vendor’s remediation guidance.",
        )
    if row["category"] == "Vulnerabilities":
        product = PLATFORM.search(row["summary"])
        why = (
            f"The description mentions {product[0]}. Shared infrastructure can affect multiple teams."
            if product
            else "The severity score describes potential impact, not evidence of exploitation."
        )
        return (
            why,
            "Check affected versions, reachability and authentication requirements before prioritizing.",
        )
    if row["category"] in ("Research", "Stories"):
        for pattern, why, lesson in TOPICS:
            if re.search(pattern, title, re.IGNORECASE):
                return why, lesson
    return DEFAULTS[row["category"]]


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
