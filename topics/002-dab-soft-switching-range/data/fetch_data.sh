#!/bin/sh
# Fetches the release data asset of the AIPE Semiconductor Database v3.6.0 (datasheet-tier records).
# The values are not redistributed here: their rights are not established (database LICENSING.md).
# Usage: sh data/fetch_data.sh && export AIPE_DEVICES_DATA="$PWD/data/aipe-semiconductor-data/data"
set -e
cd "$(dirname "$0")"
URL=https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/releases/download/v3.6.0/aipe-semiconductor-data-3.6.0.zip
SUM=578a7a58bb503b74e8473c0f0f24f9d762fbeb5433fdd4fa3c2b38874491aa38
curl -sL -o aipe-semiconductor-data-3.6.0.zip "$URL"
echo "$SUM  aipe-semiconductor-data-3.6.0.zip" | sha256sum -c -
mkdir -p aipe-semiconductor-data
unzip -q -o aipe-semiconductor-data-3.6.0.zip -d aipe-semiconductor-data
echo "export AIPE_DEVICES_DATA=$PWD/aipe-semiconductor-data/data"
