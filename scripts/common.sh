#!/usr/bin/env bash
set -euo pipefail
export AWS_PAGER=""
REGION="${AWS_REGION:-us-west-2}"
PROJECT="aws-ebs-dr"
die() { echo "ERROR: $*" >&2; exit 1; }
aws_cli() { aws --region "$REGION" "$@"; }
validate_id() { [[ "$2" =~ ^$1-[0-9a-f]{8,17}$ ]] || die "Invalid $1 ID"; }
tag_check() {
  local resource="$1" id="$2" value
  value="$(aws_cli ec2 "describe-${resource}s" "--${resource}-ids" "$id" --query "$(case "$resource" in volume) echo 'Volumes[0].Tags[?Key==`Project`].Value | [0]' ;; snapshot) echo 'Snapshots[0].Tags[?Key==`Project`].Value | [0]' ;; esac)" --output text)"
  [[ "$value" == "$PROJECT" ]] || die "Resource is not tagged Project=$PROJECT"
}
confirm() { [[ "${ALLOW_AWS_CHARGES:-}" == I_ACCEPT_AWS_CHARGES ]] || die "Set ALLOW_AWS_CHARGES=I_ACCEPT_AWS_CHARGES only after approval."; }
