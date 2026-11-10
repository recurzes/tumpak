# Backups

Two things must survive losing the VM:

- **The Postgres database**: invoices, decisions and the audit log.
- **The `pdfs` volume**: the original invoice PDFs. They're the source documents behind every
  audit row, so a database without them can't prove anything.

`deploy/backup.sh` saves both every night and copies them off the VM with rclone.
`deploy/restore-test.sh` proves a backup can be restored. A backup that hasn't been restored
doesn't count.

## What one backup holds

`backups/<YYYYMMDD-HHMMSS>/`:

| File | What |
|---|---|
| `tumpak.dump` | `pg_dump -Fc` of the database |
| `counts.txt` | rows per table, counted just before the dump |
| `pdfs.tar.gz` | the whole `storage/` folder from the API container |

The last 7 days are kept on the VM (`KEEP_DAYS`), and every backup is copied to `$RCLONE_REMOTE`.

## Set up (once, on the VM)

1. Install rclone and add a remote off the VM: Cloudflare R2, Backblaze B2, Oracle Object
   Storage, Google Drive, anything rclone supports.

   ```sh
   sudo apt install rclone
   rclone config                 # e.g. a remote named "r2" with a bucket "tumpak-backups"
   rclone lsd r2:                # check it works
   ```
   Set a lifecycle rule on the bucket (e.g. delete after 90 days) so old copies don't pile up.
   The bucket holds client invoices: keep it private.
2. Run one backup by hand from the stack's folder (see `docs/deploy.md` for `<appName>`):

   ```sh
   cd /etc/dokploy/compose/<appName>/code
   export TUMPAK_COMPOSE="docker compose -p <appName> -f docker-compose.prod.yml"
   BACKUP_DIR=/var/backups/tumpak RCLONE_REMOTE=r2:tumpak-backups sh deploy/backup.sh
   ```
3. Schedule it nightly at 02:00 Manila time with `crontab -e` (cron uses the VM's clock; check
   it with `timedatectl`):

   ```cron
   0 2 * * * cd /etc/dokploy/compose/<appName>/code && TUMPAK_COMPOSE="docker compose -p <appName> -f docker-compose.prod.yml" BACKUP_DIR=/var/backups/tumpak RCLONE_REMOTE=r2:tumpak-backups sh deploy/backup.sh >> /var/log/tumpak-backup.log 2>&1
   ```

If `RCLONE_REMOTE` is unset, the script still backs up but warns that the copy is only on the VM.

## Restore test (do it after setup, then monthly)

Restores a backup into a scratch database `tumpak_restore_test` on the same Postgres server,
checks it, then drops it. Production data isn't touched.

```sh
sh deploy/restore-test.sh /var/backups/tumpak/20261110-020000
```

It passes when:

- every table has at least the rows `counts.txt` recorded (the app never deletes rows, so the
  dump can only have more, never fewer), and
- every uploaded PDF named in `source_documents` is in `pdfs.tar.gz`.

To test a copy from the remote (the real disaster case), pull it first:
`rclone copy r2:tumpak-backups/20261110-020000 /tmp/restore-check`.

Example output:

```
ok    invoices: 50 rows (backup counted 50)
...
ok    all 50 uploaded PDFs are in pdfs.tar.gz
Restore test passed.
```

## Restoring for real (the VM is gone)

1. Deploy the stack on the new machine (`docs/deploy.md`) with the same `.env` values. Let
   `migrate` run, then stop the API and worker so nothing writes:
   `docker compose ... stop api worker`.
2. Pull the latest backup: `rclone copy r2:tumpak-backups/<stamp> ./restore`.
3. Replace the empty database with the dump:

   ```sh
   docker compose ... exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
   docker compose ... exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --exit-on-error' < restore/tumpak.dump
   ```
4. Put the PDFs back:
   `docker compose ... run --rm -T --no-deps api sh -c 'tar xzf - -C /app' < restore/pdfs.tar.gz`
5. `docker compose ... start api worker`, then check `/healthz` and open an invoice's PDF.

Anything after the backup's timestamp is lost: invoices uploaded or decided since then must be
re-sent or re-decided.
