#!/bin/sh
# Restores a backup into a throwaway local Postgres container (Neon is never touched), checks every
# table has at least the rows counted at backup time and every uploaded PDF is in the tarball, then
# removes the container.
# Usage, from the repo root: deploy/restore-test.sh backups/20261110-020000
set -eu

dir=${1:?usage: deploy/restore-test.sh BACKUP_DIR}
scratch=tumpak-restore-test
pg() { docker exec -i "$scratch" sh -c "$1"; }

docker rm -f "$scratch" >/dev/null 2>&1 || true
docker run -d --name "$scratch" -e POSTGRES_PASSWORD=scratch postgres:17-alpine >/dev/null
trap 'docker rm -f "$scratch" >/dev/null' EXIT
# Over TCP: the image's first-boot server listens on the socket only, then restarts.
until docker exec "$scratch" pg_isready -h 127.0.0.1 -U postgres -q; do sleep 1; done

pg 'createdb -U postgres tumpak_restore_test'
# Neon's roles and grants don't exist here, so skip owners and privileges.
pg 'pg_restore -U postgres -d tumpak_restore_test --no-owner --no-privileges --exit-on-error' < "$dir/tumpak.dump"

psql_scratch='psql -U postgres -d tumpak_restore_test -At -v ON_ERROR_STOP=1'
restored=$(pg "$psql_scratch" < deploy/count-rows.sql)
failed=0
while IFS='|' read -r table expected; do
    actual=$(printf '%s\n' "$restored" | awk -F'|' -v t="$table" '$1 == t { print $2 }')
    if [ "${actual:-0}" -ge "$expected" ]; then
        echo "ok    $table: $actual rows (backup counted $expected)"
    else
        echo "FAIL  $table: ${actual:-missing} rows, backup counted $expected"
        failed=1
    fi
done < "$dir/counts.txt"

# Seeded invoices have no file; every other source document must be in the PDF tarball.
keys=$(echo "SELECT 'storage/' || storage_key FROM source_documents WHERE source <> 'seed'" | pg "$psql_scratch")
files=$(mktemp)
tar tzf "$dir/pdfs.tar.gz" > "$files"
missing=$(printf '%s\n' "$keys" | grep -vxFf "$files" | grep . || true)
rm -f "$files"
if [ -n "$missing" ]; then
    echo "FAIL  PDFs missing from pdfs.tar.gz:"
    echo "$missing"
    failed=1
else
    echo "ok    all $(printf '%s\n' "$keys" | grep -c . || true) uploaded PDFs are in pdfs.tar.gz"
fi

[ "$failed" -eq 0 ] && echo "Restore test passed." || { echo "Restore test FAILED."; exit 1; }
