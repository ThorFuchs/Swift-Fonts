#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copies an exported delivery tree into an S3-compatible bucket: upload_delivery.sh <directory> [--dry-run]
#
# Needs rclone and these variables: DELIVERY_ENDPOINT, DELIVERY_BUCKET, DELIVERY_ACCESS_KEY_ID and
# DELIVERY_SECRET_ACCESS_KEY. It only adds files. It never deletes one, and it stops if an address
# already holds other bytes. Providers can share a bucket, because every address contains a digest.
set -euo pipefail
tree="${1:?usage: upload_delivery.sh <directory> [--dry-run]}"
case "${2:-}" in
    "") options=() ;;
    --dry-run) options=(--dry-run) ;;
    *) echo "unknown option $2" >&2; exit 2 ;;
esac
: "${DELIVERY_ENDPOINT:?}" "${DELIVERY_BUCKET:?}" "${DELIVERY_ACCESS_KEY_ID:?}" "${DELIVERY_SECRET_ACCESS_KEY:?}"
[ -d "$tree/files" ] || { echo "$tree has no files directory" >&2; exit 1; }

export RCLONE_CONFIG=/dev/null
export RCLONE_CONFIG_DELIVERY_TYPE=s3
export RCLONE_CONFIG_DELIVERY_PROVIDER="${DELIVERY_PROVIDER:-Cloudflare}"
export RCLONE_CONFIG_DELIVERY_REGION=auto
export RCLONE_CONFIG_DELIVERY_NO_CHECK_BUCKET=true
export RCLONE_CONFIG_DELIVERY_ENDPOINT="$DELIVERY_ENDPOINT"
export RCLONE_CONFIG_DELIVERY_ACCESS_KEY_ID="$DELIVERY_ACCESS_KEY_ID"
export RCLONE_CONFIG_DELIVERY_SECRET_ACCESS_KEY="$DELIVERY_SECRET_ACCESS_KEY"

upload() {
    rclone copy "$tree/files" "delivery:$DELIVERY_BUCKET/files" \
        --checksum --immutable --retries 3 --stats-one-line --stats 30s -v \
        --header-upload "Cache-Control: public, max-age=31536000, immutable" ${options[@]+"${options[@]}"} "$@"
}

# The system's type table calls .otf an OpenDocument template on some machines, so fonts get theirs here.
upload --include "*.ttf" --header-upload "Content-Type: font/ttf"
upload --include "*.otf" --header-upload "Content-Type: font/otf"
upload --include "*.ttc" --header-upload "Content-Type: font/collection"
upload --exclude "*.{ttf,otf,ttc}"
