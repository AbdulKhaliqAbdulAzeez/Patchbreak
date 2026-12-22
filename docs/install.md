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

## 2. Install the daily worker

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

Each start sends a real copy of yesterday’s briefing.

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
