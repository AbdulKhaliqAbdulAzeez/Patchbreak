# Patchbreak

A morning security briefing for Linux desktops. Read up to ten linked picks from yesterday, with a question for each section. No account, API key or model required.

## Try it

Use Python 3.11+ with system time zones. Run from the checkout.

    python3 patchbreak.py --today
    xdg-open ~/.local/share/patchbreak/latest.html

Omit --today for yesterday. Use --date YYYY-MM-DD to rebuild an archive without updating latest.html. Feeds have finite histories, so older editions may be incomplete. Add --notify for a desktop notification. The Read briefing action requires a notification daemon with action support and waits until clicked or dismissed.

## Morning delivery

On a systemd desktop with notify-send and xdg-open, run `sh install.sh` as your normal user. This copies the Python files into ~/.local/lib/patchbreak and enables the user timer at 07:00 America/New_York. Rerun after updates. A missed timer fires once when the user manager resumes. It uses yesterday relative to run time. Delivery requires a running desktop session. To stop scheduling, use `systemctl --user disable --now patchbreak.timer`. Diagnose failures with `journalctl --user -u patchbreak.service`.

## Selection and limits

See sources.py for the ten URLs. CISA catalog additions rank first, then new NVD disclosures by highest available CVSS v3/v4 base score of at least 7. Scores can change and do not establish exploitation. This product uses data from the NVD API but is not endorsed or certified by the NVD. Articles link to the reporting publisher. NVD entries prefer tagged vendor advisories. Remaining feeds rotate by publisher in feed order. Dates reflect publication or catalog addition, sometimes later than the incident. Empty sections disappear. Excerpts come from feeds and may be truncated.

Partial failures appear in the edition. When errors leave no picks the command fails and keeps prior files. Check the date before relying on latest.html. There is no email delivery, automatic multi-day backfill or late-story tracking.

Run offline tests with `python3 -m unittest`.
