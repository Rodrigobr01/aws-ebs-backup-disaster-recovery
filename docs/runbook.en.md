# Recovery runbook (EN)

**No cloud deployment without prior cost approval.** Local dry-run and mock tests are the credential-free path; real execution may incur AWS charges. Use AWS CLI v2 with temporary SSO/profile credentials, Terraform and Git Bash/WSL. Do not bypass academy restrictions.

1. After approval, copy terraform.tfvars.example to terraform.tfvars in infra, select region/AZ, set deploy=true and cost_acknowledgment="I_ACCEPT_AWS_CHARGES". Run terraform init, terraform plan -out=approved.tfplan, review, and only then terraform apply approved.tfplan. Keep the state private and retain the same variables for cleanup.
2. Use EC2 Console > Connect > Session Manager; copy prepare-data.sh and verify-restore.sh to the Linux instance. Use lsblk and /dev/disk/by-id to match the newly created data volume ID, never the root disk. Run sudo bash prepare-data.sh <confirmed-by-id-path> --format-empty-volume. Record the original SHA-256.
3. Stop writers, sync and unmount /mnt/data-store. In local Git Bash, set AWS_REGION, ALLOW_AWS_CHARGES=I_ACCEPT_AWS_CHARGES and WRITES_QUIESCED=YES, then bash scripts/backup.sh VOL_ID --execute. Wait for snapshot completion. If the waiter fails, inspect the emitted snapshot ID before retrying. Remount the source; resume writers.
4. Delete only the lab file on the mounted source and confirm absence. Run bash scripts/restore.sh SNAP_ID us-west-2a --execute with the actual snapshot ID and matching AZ. Wait for the new volume. Attach via EC2 console as /dev/sdg to the same lab instance. Identify actual NVMe by-ID path; do not format. Mount it read-only with sudo mount -o ro,noload <restored-path> /mnt/data-store2 (create directory first). Run sudo bash verify-restore.sh /mnt/data-store2 ORIGINAL_SHA256. The expected PASS and matching file prove recovery. Track observed RTO (recovery start to successful verification) and RPO (age of recovery point at time of loss); no SLA is guaranteed.
5. Review EC2 StatusCheckFailed in CloudWatch. No notifications are configured. This metric checks instance status, not backup integrity.
6. Unmount both data filesystems. Detach and delete only the restored volume and snapshot created by scripts after verifying tags and IDs. Terraform does not track them. Review and run terraform destroy with the original state and variables. Check EC2, EBS, snapshots, IAM, VPC, alarms and subsequent billing. A stopped instance can still leave chargeable resources.

See [Portuguese procedure](runbook.pt.md) for expanded command examples.

## 7. Automated measurement v1.1.0
See the [recovery metrics guide](recovery-metrics.md) for recorded failure/recovery point, targets, restore milestones, volume identity and SHA-256 verification. Simulation times are not real AWS measurements.
