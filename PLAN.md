# Patchbreak 1.0

- 0.2 — Cluster related headlines, filter common sponsored labels and rank vulnerabilities using CISA KEV, CVSS, technology matches and FIRST EPSS.
- 0.3 — Add topic preferences, follow-up labels, an overview, reading time and daily practice.
- 0.4 — Support guided systemd installation, optional Docker Compose scheduling, source warnings and delivery checks.
- 0.5 — Offer a local Ollama sentence selector with a deterministic fallback. The model cannot write facts into the email.
- 1.0 — Add a Sunday archive recap, quiz and research exercise, offline CI and sample layouts.

See [setup](docs/install.md) and [source selection](SOURCES.md) for operational details and limits.

## Patchbreak 1.1

- Prioritize by relevance across categories and cap overlapping interest bonuses.
- Use complete sentences when possible and extract release notes from lists.
- Show product names above CVE identifiers and scores where the source permits.
- Pair one lead-related question with its answer and keep weekly review separate.
- Support dark-mode clients and add a fixed Outlook wrapper. Retry temporary failures and guard scheduled submissions.
- Check both Pi and Docker previews, rerun offline tests and review mobile and desktop layouts.
