#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[[ $# -eq 1 || $# -eq 2 ]] || die "Usage: backup.sh vol-ID [--execute]"
vol="$1"; validate_id vol "$vol"
mode="${2:---dry-run}"
[[ "$mode" == --dry-run || "$mode" == --execute ]] || die "Unknown mode"
if [[ "$mode" == --dry-run ]]; then
  echo "DRY RUN: snapshot $vol in $REGION; no AWS call"
  exit 0
fi
confirm
[[ "${WRITES_QUIESCED:-}" == YES ]] || die "Pause writes/unmount first; set WRITES_QUIESCED=YES"
tag_check volume "$vol"
snap="$(aws_cli ec2 create-snapshot --volume-id "$vol" --description "Academic EBS DR backup" --tag-specifications "ResourceType=snapshot,Tags=[{Key=Project,Value=$PROJECT},{Key=Name,Value=My Snapshot},{Key=ManagedBy,Value=script}]" --query SnapshotId --output text)"
validate_id snap "$snap"
echo "Snapshot created: $snap" >&2
aws_cli ec2 wait snapshot-completed --snapshot-ids "$snap"
printf '%s\n' "$snap"
