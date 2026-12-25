#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 2 && "$2" == --format-empty-volume ]] || { echo "Usage: sudo prepare-data.sh /dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_vol... --format-empty-volume"; exit 2; }
[[ "$1" == /dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_vol* ]] || { echo "Use stable EBS ID path"; exit 2; }
dev="$(readlink -f "$1")"
[[ -b "$dev" && "$(lsblk -dn -o TYPE "$dev")" == disk ]] || exit 1
[[ "$(lsblk -nr -o NAME "$dev" | wc -l)" -eq 1 ]] || { echo "Device has partitions"; exit 1; }
[[ -z "$(lsblk -nr -o MOUNTPOINT "$dev" | tr -d '[:space:]')" ]] || { echo "Device mounted"; exit 1; }
[[ -z "$(wipefs -n "$dev")" ]] || { echo "Refusing to format existing filesystem"; exit 1; }
mkdir -p /mnt/data-store
if mountpoint -q /mnt/data-store; then echo "Mount point already used"; exit 1; fi
mkfs.ext4 "$dev"
mount "$dev" /mnt/data-store
printf '%s\n' 'some text has been written' > /mnt/data-store/file.txt
sync
sha256sum /mnt/data-store/file.txt
