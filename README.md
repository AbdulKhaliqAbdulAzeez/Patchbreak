# Patchbreak

A morning security briefing for Linux and Raspberry Pi OS. Read up to ten linked picks from yesterday, with a short explanation and a SOC exercise for each item. Local previews require no account. Email delivery uses authenticated SMTP.

## Try it

Use Python 3.11+ with system time zones. Run from the checkout.

    python3 patchbreak.py --today
    xdg-open ~/.local/share/patchbreak/latest.html

Omit --today for yesterday. Use --date YYYY-MM-DD to rebuild an archive without updating latest.html. Feeds have finite histories, so older editions may be incomplete.

## Morning email on a Raspberry Pi

Run `sudo sh install.sh` from the checkout. The system timer runs at 07:00 America/New_York, including after logout. It catches up once after downtime using the previous calendar day. Reinstall after code changes. No web server or desktop session is required.

The service skips delivery until /etc/patchbreak/smtp.json exists. Keep this file owned by root with mode 0600, outside the repository. Set JSON fields host, port, sender, recipient, password and optionally username. For Gmail use smtp.gmail.com, port 465 and an app password. The service loads the file through systemd credentials. Port 465 uses implicit TLS. Other ports require STARTTLS.

Run `sudo systemctl start patchbreak.service` to send yesterday's edition immediately. Each invocation sends another email. Check `systemctl list-timers patchbreak.timer` and `sudo journalctl -u patchbreak.service`. The service keeps its HTML archive in /var/lib/patchbreak. To stop scheduling run `sudo systemctl disable --now patchbreak.timer`. If migrating from the desktop edition, disable the old user timer with `systemctl --user disable --now patchbreak.timer` on that desktop.

## Selection and limits

See [the source list](SOURCES.md) for the 40 endpoints. CISA catalog additions rank first, then new NVD disclosures by highest available CVSS v3/v4 base score of at least 7. Scores can change and do not establish exploitation. This product uses data from the NVD API but is not endorsed or certified by the NVD. Articles link to the reporting publisher. NVD entries prefer tagged vendor advisories. A match for a selected infrastructure platform in the description adds two ranking points without changing the displayed CVSS score. The keyword list in editorial.py is a relevance heuristic. It cannot tell which assets you own. Headlines mentioning zero-days, incidents and detection get priority, with a first pass across publishers before repeats. Shorts rank below longer videos. Duplicate checks use titles, links and CVE identifiers in titles and summaries. Different headlines can still cover the same incident.

Each item includes rule-based study notes matched to the topic. These are general learning prompts, separate from the publisher excerpt. No AI service receives the articles. GitHub release entries without publication timestamps use their update dates and carry an explicit label. Video publication dates can precede scheduled broadcasts. Dates reflect publication or catalog addition, sometimes later than the incident. Empty sections disappear. Excerpts come from feeds and may be truncated.

Partial failures appear in the edition. When errors leave no picks the command fails and keeps prior files. Check the date before relying on latest.html. There is no automatic multi-day backfill or late-story tracking.

Run offline tests with `python3 -m unittest`.
