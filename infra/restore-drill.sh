#!/usr/bin/env bash
# Restore the latest encrypted S3 backup into a temporary database on the host.
set -euo pipefail
umask 077
bucket=${KUNDLI_BACKUP_BUCKET:-kundali-milan}
prefix=${KUNDLI_BACKUP_PREFIX:-backups/postgres}
db_container=${KUNDLI_DB_CONTAINER:-kundli-db}
key=$(aws s3api list-objects-v2 --bucket "$bucket" --prefix "$prefix/" \
  --query 'sort_by(Contents,&LastModified)[-1].Key' --output text)
if [[ -z "$key" || "$key" == None ]]; then echo 'No backup found' >&2; exit 1; fi
archive=$(mktemp /tmp/kundli-restore.XXXXXX)
scratch="kundli_restore_$$_$(date +%s)"
created=0
cleanup() {
  if [[ "$created" == 1 ]]; then
    docker exec "$db_container" sh -c 'dropdb -U "$POSTGRES_USER" --if-exists "$1"' sh "$scratch" || true
  fi
  rm -f "$archive"
}
trap cleanup EXIT
aws s3 cp "s3://$bucket/$key" "$archive" --only-show-errors
docker exec -i "$db_container" pg_restore -l < "$archive" > /dev/null
docker exec "$db_container" sh -c 'createdb -U "$POSTGRES_USER" "$1"' sh "$scratch"
created=1
docker exec -i "$db_container" sh -c 'pg_restore -e --no-owner --no-privileges -U "$POSTGRES_USER" -d "$1"' sh "$scratch" < "$archive"
docker exec "$db_container" sh -c 'psql -U "$POSTGRES_USER" -d "$1" -Atc "SELECT count(*) FROM information_schema.tables WHERE table_schema = '\''public'\''"' sh "$scratch" | awk '$1 >= 6 {ok=1} END {exit !ok}'
echo "Kundli restore drill passed using $key"
