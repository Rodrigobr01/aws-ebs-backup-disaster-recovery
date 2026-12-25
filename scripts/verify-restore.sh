#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 2 ]] || { echo "Usage: verify-restore.sh mountpoint expected-sha256"; exit 2; }
mountpoint -q "$1" || { echo "Not a mounted filesystem" >&2; exit 1; }
[[ "$2" =~ ^[0-9a-f]{64}$ ]] || { echo "Invalid hash"; exit 2; }
actual="$(sha256sum "$1/file.txt" | cut -d' ' -f1)"
[[ "$actual" == "$2" ]] || { echo "FAIL: checksum mismatch" >&2; exit 1; }
echo "PASS: restored file SHA-256 matches original"
