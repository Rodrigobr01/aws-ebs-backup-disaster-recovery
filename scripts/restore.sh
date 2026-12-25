#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[[ $# -eq 2 || $# -eq 3 ]] || die "Usage: restore.sh snap-ID availability-zone [--execute]"
snap="$1"; zone="$2"; mode="${3:---dry-run}"
validate_id snap "$snap"
[[ "$zone" =~ ^${REGION}[a-z]$ ]] || die "AZ must belong to region"
[[ "$mode" == --dry-run || "$mode" == --execute ]] || die "Unknown mode"
if [[ "$mode" == --dry-run ]]; then
  echo "DRY RUN: restore $snap in $zone; no AWS call"
  exit 0
fi
confirm
tag_check snapshot "$snap"
state="$(aws_cli ec2 describe-snapshots --snapshot-ids "$snap" --query 'Snapshots[0].State' --output text)"
[[ "$state" == completed ]] || die "Snapshot is not completed"
vol="$(aws_cli ec2 create-volume --snapshot-id "$snap" --availability-zone "$zone" --volume-type gp3 --encrypted --tag-specifications "ResourceType=volume,Tags=[{Key=Project,Value=$PROJECT},{Key=Name,Value=Restored Volume},{Key=Purpose,Value=restore},{Key=ManagedBy,Value=script}]" --query VolumeId --output text)"
validate_id vol "$vol"
echo "Restored volume created: $vol" >&2
aws_cli ec2 wait volume-available --volume-ids "$vol"
printf '%s\n' "$vol"
