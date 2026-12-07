#!/bin/sh
# Nightly backup of the production stack: Postgres dump, its row counts, and the PDF volume,
# then a copy to $RCLONE_REMOTE. Run from the repo root. Steps and restore: docs/backups.md.
set -eu

COMPOSE=${TUMPAK_COMPOSE:-docker compose -f docker-compose.prod.yml}
BACKUP_DIR=${BACKUP_DIR:-./backups}
KEEP_DAYS=${KEEP_DAYS:-7}

stamp=$(date +%Y%m%d-%H%M%S)
out="$BACKUP_DIR/$stamp"
mkdir -p "$out"

# The database is on Neon: use the URL the API runs with, and a throwaway Postgres client whose
# major version is at least the Neon project's. `-e DATABASE_URL` keeps the password out of `ps`.
DATABASE_URL=$($COMPOSE exec -T api printenv DATABASE_URL)
export DATABASE_URL
pg_client() { docker run --rm -i -e DATABASE_URL postgres:17-alpine sh -c "$1"; }

# Counted just before the dump. The app never deletes rows, so the dump holds at least these.
pg_client 'psql "$DATABASE_URL" -At -v ON_ERROR_STOP=1' < deploy/count-rows.sql > "$out/counts.txt"
pg_client 'pg_dump "$DATABASE_URL" -Fc' > "$out/tumpak.dump"
$COMPOSE exec -T api sh -c 'tar czf - -C /app storage' > "$out/pdfs.tar.gz"
echo "Backed up to $out"

if [ -n "${RCLONE_REMOTE:-}" ]; then
    rclone copy "$out" "$RCLONE_REMOTE/$stamp"
    echo "Copied to $RCLONE_REMOTE/$stamp"
else
    echo "WARNING: RCLONE_REMOTE is not set, so this backup is only on this machine." >&2
fi

find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '20*' -mtime +"$KEEP_DAYS" -exec rm -rf {} +
