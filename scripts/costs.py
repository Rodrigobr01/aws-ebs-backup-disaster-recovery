"""Illustrative USD estimates, not a live quote."""
import argparse
def estimate(hours, volume_hours, snapshot_gib_month, alarms, restored_gib=1):
    if min(hours, volume_hours, snapshot_gib_month, alarms, restored_gib) < 0:
        raise ValueError("Inputs must be nonnegative")
    return {
        "EC2": hours * 0.0104,
        "IPv4": hours * 0.005,
        "EBS": (9 + restored_gib) * 0.08 * volume_hours / 730,
        "Snapshots": snapshot_gib_month * 0.05,
        "CloudWatch alarms": alarms * 0.10,
    }
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hours", type=float, default=2)
    p.add_argument("--volume-hours", type=float, default=2)
    p.add_argument("--snapshot-gib-month", type=float, default=1)
    p.add_argument("--alarms", type=int, default=1)
    p.add_argument("--restored-gib", type=float, default=1)
    a = p.parse_args()
    parts = estimate(a.hours, a.volume_hours, a.snapshot_gib_month, a.alarms, a.restored_gib)
    for k,v in parts.items(): print(f"{k}: USD {v:.4f}")
    print(f"TOTAL: USD {sum(parts.values()):.4f}")
