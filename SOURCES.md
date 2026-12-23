# Patchbreak feeds

## Vulnerabilities

- [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json)
- [NVD](https://services.nvd.nist.gov/rest/json/cves/2.0?)

## Stories

- [BleepingComputer](https://www.bleepingcomputer.com/feed/)
- [CERT/CC](https://www.kb.cert.org/vuls/atomfeed/)
- [CISA Advisories](https://www.cisa.gov/cybersecurity-advisories/all.xml)
- [CyberScoop](https://cyberscoop.com/feed/)
- [Dark Reading](https://www.darkreading.com/rss.xml)
- [KrebsOnSecurity](https://krebsonsecurity.com/feed/)
- [SecurityWeek](https://www.securityweek.com/feed/)
- [The Hacker News](https://feeds.feedburner.com/TheHackersNews)
- [The Record](https://therecord.media/feed)
- [UK NCSC](https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml)

## Research

- [AWS Security](https://aws.amazon.com/blogs/security/feed/)
- [Black Hills Information Security](https://www.blackhillsinfosec.com/feed/)
- [Cisco Talos](https://blog.talosintelligence.com/rss/)
- [CrowdStrike](https://www.crowdstrike.com/en-us/blog/feed/)
- [Elastic](https://www.elastic.co/security-labs/rss/feed.xml)
- [Google Cloud Security](https://cloudblog.withgoogle.com/products/identity-security/rss/)
- [Google Threat Intelligence](https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/)
- [Microsoft Security](https://www.microsoft.com/en-us/security/blog/feed/)
- [Rapid7](https://www.rapid7.com/blog/rss/)
- [Recorded Future](https://www.recordedfuture.com/feed)
- [SANS ISC](https://isc.sans.edu/rssfeed.xml)
- [SentinelLabs](https://www.sentinelone.com/labs/feed/)
- [Unit 42](https://unit42.paloaltonetworks.com/feed/)
- [Wiz](https://www.wiz.io/blog/rss.xml)

## Releases

- [Security Onion](https://github.com/Security-Onion-Solutions/securityonion/releases.atom)
- [Sigma](https://github.com/SigmaHQ/sigma/releases.atom)
- [Suricata](https://github.com/OISF/suricata/releases.atom)
- [Velociraptor](https://github.com/Velocidex/velociraptor/releases.atom)
- [Wazuh](https://github.com/wazuh/wazuh/releases.atom)
- [Wireshark](https://github.com/wireshark/wireshark/releases.atom)
- [YARA](https://github.com/VirusTotal/yara/releases.atom)
- [Zeek](https://github.com/zeek/zeek/releases.atom)
- [osquery](https://github.com/osquery/osquery/releases.atom)

## Video

- [Black Hills Videos](https://www.youtube.com/feeds/videos.xml?channel_id=UCJ2U9Dq9NckqHMbcUupgF0A)
- [John Hammond](https://www.youtube.com/feeds/videos.xml?channel_id=UCVeW9qkBjo3zosnqUbG7CFw)
- [LiveOverflow](https://www.youtube.com/feeds/videos.xml?channel_id=UClcE-kVhqyiHCcjYwcpfj9w)
- [Simply Cyber](https://www.youtube.com/feeds/videos.xml?channel_id=UCG-48Ki-b6W_siaUkukJOSw)
- [The Cyber Mentor](https://www.youtube.com/feeds/videos.xml?channel_id=UC0ArlFuFYMpEewyRBzdLHiw)

## Selection and limits

CISA catalog additions rank first, then new NVD disclosures by highest available CVSS v3/v4 base score of at least 7. Scores can change and do not establish exploitation. This product uses data from the NVD API but is not endorsed or certified by the NVD. Articles link to the reporting publisher. NVD entries prefer tagged vendor advisories. Product labels use a single affected CPE product when available, then recognizable phrases in the description. If neither works, the card keeps the CVE title and ranking uses the description. The keyword list in editorial.py is a relevance heuristic. It cannot tell which assets you own. Headlines mentioning zero-days, incidents and detection get priority, with a first pass across publishers before repeats. Shorts rank below longer videos. Duplicate checks use titles, links and CVE identifiers in titles and summaries. Different headlines can still cover the same incident.

Local model assistance is optional and disabled by default. GitHub release entries without publication timestamps use their update dates and carry an explicit label. Video publication dates can precede scheduled broadcasts. Dates reflect publication or catalog addition, sometimes later than the incident. Empty sections disappear. Excerpts come from feeds and may be truncated.

Partial failures appear in the edition. When errors leave no picks the command fails and keeps prior files. Check the date before relying on latest.html. There is no automatic multi-day backfill or late-story tracking.

## Personalization and study notes

Patchbreak looks up public CVE IDs through [FIRST EPSS](https://www.first.org/epss/). The displayed probability estimates exploitation in the wild within 30 days. The date is the score date, which may differ from the edition date. Missing scores are omitted. EPSS contributes up to four ranking points. An infrastructure platform or personal interest match adds at most two points total. Interest names found in the publisher name are skipped. EPSS percentages are displayed on scored NVD picks, with known exploitation labeled separately. CISA KEV stays first. These weights are editorial choices, not changes to CVSS.

The selector excludes common sponsorship labels, boosts government advisories and clusters matching CVE sets or closely overlapping headlines. A pick can link to two additional publishers. Follow-up labels mean that a CVE appeared in the preceding six archived editions. They do not establish a new attack. The opening overview prioritizes KEV additions and zero-day reporting, then favors different categories. The daily question and answer address the lead item together. Sunday quizzes use the available archive.
