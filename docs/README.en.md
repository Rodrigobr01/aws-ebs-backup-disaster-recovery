# AWS EBS Backup & Disaster Recovery | v1.1.0
[Português](../README.md)

Academic project by Rodrigo Pereira Brizola, based on a completed AWS EBS lab on December 25, 2026. The deleted test file was recovered using an EBS snapshot. This new infrastructure has not been deployed to AWS.

## Quick start on Windows
Install Git for Windows and Python 3.10+; use Git Bash or WSL. From repository root:
```bash
python -m unittest discover -s tests -v
for f in scripts/*.sh; do bash -n "$f" || exit; done
bash scripts/backup.sh vol-0123456789abcdef0
bash scripts/restore.sh snap-0123456789abcdef0 us-west-2a
python scripts/costs.py
```
These commands require no AWS account. Install Terraform 1.7+ and run `terraform init -backend=false`, `terraform validate`, and `terraform test` from `infra/`. Provider installation needs internet; mock tests do not provision resources.

## Design
Network, compute, data storage and monitoring are separate Terraform modules. Amazon Linux 2023, gp3, ext4, EBS encryption, IMDSv2 and SSM access replace the legacy lab defaults. No inbound rules, no NAT gateway, and no FSR. Public IPv4, EC2, storage, snapshots and alarms may incur charges. Default deployment is disabled; approval is required.

Read the [recovery runbook](runbook.en.md), [security model](security.md), [cost model](costs.md) and [lab evidence](lab-evidence.md). This is a single-AZ academic example, not a production continuity solution. GitHub Actions validates only; it never applies Terraform. GitHub publication instructions are in the Portuguese README. No secrets or account identifiers belong in Git.

## v1.1.0: measurable recovery
Record UTC recovery milestones, observed RTO, recovery-point age (RPO), SHA-256 integrity and JSON/CSV reports. Run six offline scenarios with clearly labeled simulated timings; no live AWS benchmark was performed. See [recovery metrics](recovery-metrics.md).

## v1.2.0
Run `python scripts/local_recovery.py --scenario all` for real local copy timings, immutable JSON history and HTML dashboard. The deliberate failures are test cases, not cloud incidents. Weekly CI runs the local drill.
