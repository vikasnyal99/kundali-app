#!/usr/bin/env bash
# Run on the EC2 host as root. Requires the instance role to write backups/postgres/.
set -euo pipefail
umask 077
bucket=${KUNDLI_BACKUP_BUCKET:-kundali-milan}
prefix=${KUNDLI_BACKUP_PREFIX:-backups/postgres}
db_container=${KUNDLI_DB_CONTAINER:-kundli-db}
stamp=$(date -u +%Y%m%dT%H%M%SZ)
archive=$(mktemp /tmp/kundli-pg-backup.XXXXXX)
trap 'rm -f "$archive"' EXIT
docker exec "$db_container" sh -c 'exec pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$archive"
test -s "$archive"
docker exec -i "$db_container" pg_restore -l < "$archive" > /dev/null
aws s3 cp "$archive" "s3://$bucket/$prefix/$stamp.dump" --sse AES256 --only-show-errors
aws s3api head-object --bucket "$bucket" --key "$prefix/$stamp.dump" --query 'ServerSideEncryption' --output text | grep -qx AES256
echo "Kundli database backup uploaded: $stamp"
