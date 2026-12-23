# Install Patchbreak

[Back to Patchbreak](../README.md) · [Sources and selection](../SOURCES.md)

Use a Raspberry Pi or Linux machine with Git, Python 3.11 or newer, and time zone data. Scheduled email also requires systemd with credential support, sudo access and an SMTP account. You can preview a briefing without an email account.

## 1. Download and preview

Run these commands on the machine that will collect the news.

```sh
git clone https://github.com/AbdulKhaliqAbdulAzeez/Patchbreak.git
cd Patchbreak
python3 patchbreak.py --today
```

Open the HTML file printed by the command. On a Linux desktop, run `xdg-open ~/.local/share/patchbreak/latest.html`. Omit `--today` for yesterday’s edition. Use `--date YYYY-MM-DD` to rebuild a past edition without replacing `latest.html`. Older feeds may be incomplete.

## 2. Choose one scheduler

For guided setup on a Pi, run `sudo python3 configure.py` from the checkout. It asks for time, timezone, theme, interests, disabled sources and SMTP details. Press Enter to keep a default. For Gmail, use a [Google app password](https://myaccount.google.com/apppasswords). The wizard installs and enables the timer. Continue at step 4.

For Docker, follow [the Compose instructions](#docker-compose) instead. For manual systemd setup, continue below.

### Manual systemd installation

From the project directory, run

```sh
sudo sh install.sh
```

The installer copies the worker to `/opt/patchbreak` and enables a system timer for **7 a.m. Eastern**. It runs after logout and catches up once after downtime using the previous calendar day. Delivery is skipped until the credentials file exists.

## 3. Configure email

For Gmail, create a [Google app password](https://myaccount.google.com/apppasswords). Use that password in the example below. Keep credentials outside the repository.

On a fresh installation, create a private file and open it for editing.

```sh
sudo touch /etc/patchbreak/smtp.json
sudo chown root:root /etc/patchbreak/smtp.json
sudo chmod 600 /etc/patchbreak/smtp.json
sudoedit /etc/patchbreak/smtp.json
```

Replace the sample addresses and password. You can send the briefing to yourself.

```json
{
  "host": "smtp.gmail.com",
  "port": 465,
  "sender": "sender@example.com",
  "recipient": "reader@example.com",
  "password": "your-app-password"
}
```

For another provider, use its SMTP host and port. Add a `username` field if the login differs from the sender address. Port 465 uses implicit TLS. Other ports require STARTTLS.

## 4. Send a test and verify the schedule

The first start attempts real delivery of yesterday’s briefing. Later starts skip the edition if SMTP already accepted it. If the server disconnected during submission, check the inbox and journal before trying again.

```sh
sudo systemctl start patchbreak.service
sudo journalctl -u patchbreak.service -n 20 --no-pager
systemctl list-timers patchbreak.timer
```

Look for `SMTP accepted edition` in the log and check your inbox. The timer listing shows the next run in the machine’s local time. The service stores HTML copies in `/var/lib/patchbreak`.

## Maintenance

- Update from the project directory with `git pull --ff-only` followed by `sudo sh install.sh`. This preserves the SMTP settings.
- Run offline tests with `python3 -m unittest`.
- Stop scheduled email with `sudo systemctl disable --now patchbreak.timer`.
- If you previously used the desktop edition, run `systemctl --user disable --now patchbreak.timer` on that desktop to stop notifications.

## Personalize your briefing

The checked-in [preferences](../preferences.json) control local previews and Docker. Systemd keeps a separate copy in `/etc/patchbreak/preferences.json`. Run the wizard again or edit that copy with `sudoedit` and rerun `sudo sh install.sh` to apply a schedule change.

- Set `time` in 24-hour HH:MM format and `timezone` to an IANA name. Both the timer and article dates follow this timezone.
- Choose `mint` or `indigo` for `theme`. Set `interests` to technology names. Use exact [feed names](../SOURCES.md) in `disabled`. An empty list disables no feeds.
- Set `ollama_model` to an already installed model name only if Ollama runs on the same host. The default empty string disables this feature. On a multi-sentence lead, the model can choose an existing sentence from the publisher excerpt. A timeout or invalid choice preserves the original excerpt. The request uses loopback only. A host Ollama instance is outside the Compose container.
- Preview the Sunday supplement with `python3 patchbreak.py --weekly`. It uses the selected day plus up to six prior dated JSON files in the same output directory. The first week can be partial. The daily email includes the supplement on Sundays. No additional email is scheduled.

## Docker Compose

Use this only when the systemd timer is off. Create `smtp.json` beside `compose.yaml` using the example in step 3. This file is ignored by Git and excluded from image builds. The non-root container runs as UID 10001. On a standard rootful Linux Docker engine, grant that account read access to the file using a file ACL or ownership. Keep the file private.

```sh
sudo chown 10001:10001 smtp.json
sudo chmod 600 smtp.json
docker compose build
docker compose run --rm patchbreak python patchbreak.py --today --output /data
docker compose up -d
docker compose logs -f
```

Starting the worker after the configured time can send immediately. It records one attempt per local day in the persistent data volume. Check logs before retrying an uncertain delivery. Stop it with `docker compose down`. Do not run both schedulers.

## Delivery checks

The systemd archive includes `health.json` with the latest completed collection time, warnings and pick count. Check the journal if the timestamp is stale. A failed email run leaves a pending marker. The next successful email flags the earlier unconfirmed delivery. This is a delayed warning, so a continuing outage requires checking the logs.


## Retry policy in 1.1

Both schedulers use the same worker. It makes up to three attempts per feed for network errors and selected temporary HTTP failures. SMTP setup failures and explicit temporary SMTP rejections can also be retried up to three times. Authentication failures with permanent rejection codes stop immediately. Correct the settings before restarting the service.

For scheduled delivery, the worker creates a dated `.delivery` file immediately before submission. Explicit rejection releases the reservation. If the SMTP acknowledgement is lost, the reservation remains and the worker refuses to send that edition automatically again. Check the inbox and server logs before removing any unresolved reservation. This guard is local to the archive directory. Manual CLI runs using `--email` without `--scheduled` bypass it.
