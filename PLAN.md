# Patchbreak
A personal five-minute security briefing. At 07:00 America/New_York a systemd timer on the Raspberry Pi runs a Python worker, emails HTML and plain text, and retains dated archives. Today mode is manual and partial. Gmail SMTP credentials stay on the Pi.
1. Fetch trusted HTTPS RSS/Atom news, vendor research, security releases, video and CISA KEV in parallel. Use publication time within the previous local calendar day. Label KEV additions separately from new disclosures.
2. Deduplicate URLs and titles, favor exploitation evidence and critical advisories, then reserve space across topics. Each card links to publisher with date, short excerpt and a learning question. Show feed failures and empty days.
3. Render responsive static HTML, no remote scripts. Test date boundaries, ranking, unsafe content and downtime offline, then smoke test live collection and email delivery.

## Decisions after Opus and Helium review
Keep yesterday exact across DST. Use persistent timer and separate backfill for missed dates, leaving late-arrival tracking for a later version. Add NVD high/critical disclosures alongside KEV. Prefer vendor references, deduplicate CVE identifiers, show score where supplied. Cap at 3 vulnerabilities, 3 stories, 2 research, 1 release and 1 video. Feed URLs live in sources.py with timeouts. Escape text, HTTPS only, restrictive CSP. Atomic dated files and latest.html. Report partial failures, exit nonzero and preserve previous edition on total outage. Separate collection in sources.py from selection, rendering and delivery in patchbreak.py.
