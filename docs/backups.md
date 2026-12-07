# Backups

Two things must survive losing the VM or the database:

- **The Neon database**: invoices, decisions and the audit log. Neon keeps its own history for
  point-in-time restore, but only for a short window on the free plan, and only inside Neon.
- **The `pdfs` volume**: the original invoice PDFs. They're the source documents behind every
  audit row, so a database without them can't prove anything.

`deploy/backup.sh` saves both every night and copies them off the VM with rclone.
`deploy/restore-test.sh` proves a backup can be restored. A backup that hasn't been restored
doesn't count.

## What one backup holds

`backups/<YYYYMMDD-HHMMSS>/`:

| File | What |
|---|---|
| `tumpak.dump` | `pg_dump -Fc` of the Neon database |
| `counts.txt` | rows per table, counted just before the dump |
| `pdfs.tar.gz` | the whole `storage/` folder from the API container |

The last 7 days are kept on the VM (`KEEP_DAYS`), and every backup is copied to `$RCLONE_REMOTE`.

The script reads `DATABASE_URL` from the running `api` container, so the stack must be up. It runs
`psql` and `pg_dump` in a throwaway `postgres:17-alpine` container. That client must be at least the
Neon project's Postgres version (17, see `docs/deploy.md`).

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

Restores a backup into a throwaway local `postgres:17-alpine` container on the VM, checks it, then
removes the container. Neon isn't touched.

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

## Restoring for real

### The VM is gone (Neon is fine)

The database survives on Neon; only the PDFs need restoring.

1. Deploy the stack on the new machine (`docs/deploy.md`) with the same environment values,
   including the same `DATABASE_URL`.
2. Pull the latest backup: `rclone copy r2:tumpak-backups/<stamp> ./restore`.
3. Put the PDFs back:
   `docker compose ... run --rm -T --no-deps api sh -c 'tar xzf - -C /app' < restore/pdfs.tar.gz`
4. Check `/healthz` and open an invoice's PDF.

PDFs uploaded after the backup's timestamp are missing; those invoices must be re-sent.

### The database is lost or damaged

1. Inside Neon's history window: in the Neon console, restore the branch to a time before the damage
   (**Branches → Restore**). Nothing else changes, since `DATABASE_URL` stays the same.
2. Outside it, restore the dump into an empty Neon database:
   - Stop writers: `docker compose ... stop api worker`.
   - In the Neon console, create a new empty database (or a new project on Postgres 17), and
     copy its direct connection string.
   - Restore into it from the VM. The string goes in the environment, not on the command line:

     ```sh
     export RESTORE_URL='postgresql://...new database...'
     docker run --rm -i -e RESTORE_URL postgres:17-alpine sh -c 'pg_restore -d "$RESTORE_URL" --no-owner --no-privileges --exit-on-error' < restore/tumpak.dump
     ```
   - Put that string in Dokploy as `DATABASE_URL` and redeploy. `migrate` finds the schema already
     at head and does nothing.

Anything after the restore point or the dump's timestamp is lost: invoices uploaded or decided since
then must be re-sent or re-decided.
