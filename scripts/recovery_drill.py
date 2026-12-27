"""Record EBS lab recovery milestones; offline by default, no AWS credentials in reports."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

VERSION = "1.1.0"
STAGES = ("restore_started", "volume_available", "attached", "verified")
SNAP = re.compile(r"snap-[0-9a-f]{8,17}\Z")
VOL = re.compile(r"vol-[0-9a-f]{8,17}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


def utcnow():
    return datetime.now(timezone.utc)


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a timezone (e.g. Z)")
    return dt.astimezone(timezone.utc)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")


def seconds(a, b):
    value = (timestamp(b) - timestamp(a)).total_seconds()
    if value < 0:
        raise ValueError("Chronology invalid; check clock synchronization")
    return value


def target(value):
    n = float(value)
    if not math.isfinite(n) or n <= 0:
        raise ValueError("Targets must be positive finite seconds")
    return n


def new_state(snapshot, recovery_point, failure_at, expected_sha256, rto, rpo,
              mode="aws", now=None):
    if not SNAP.fullmatch(snapshot) or not SHA.fullmatch(expected_sha256):
        raise ValueError("Invalid snapshot ID or expected SHA-256")
    point, failure = timestamp(recovery_point), timestamp(failure_at)
    if not point <= failure <= (now or utcnow()):
        raise ValueError("Require recovery point <= failure <= current UTC")
    if mode not in ("aws", "simulation"):
        raise ValueError("Invalid mode")
    return {"version": VERSION, "mode": mode, "snapshot_id": snapshot,
            "recovery_point": iso(point), "failure_at": iso(failure),
            "expected_sha256": expected_sha256, "rto_target_s": target(rto),
            "rpo_target_s": target(rpo), "events": {}, "volume_id": None,
            "actual_sha256": None, "integrity": "pending", "error": None}


def record(state, stage, now=None):
    events = state["events"]
    if state["error"] or stage not in STAGES or tuple(events) != STAGES[:STAGES.index(stage)]:
        raise ValueError("Unexpected stage or terminal failure; start a new drill")
    previous = next(reversed(events.values())) if events else state["failure_at"]
    time = iso(now or utcnow())
    seconds(previous, time)
    events[stage] = time


def sha256_file(file):
    if not file.is_file() or file.is_symlink():
        raise ValueError("Expected a regular file.txt, not a symlink")
    h = hashlib.sha256()
    with file.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_file(state, directory, now=None):
    if tuple(state["events"]) != STAGES[:3] or state["error"]:
        raise ValueError("Record volume availability and attachment first")
    try:
        state["actual_sha256"] = sha256_file(directory / "file.txt")
    except (OSError, ValueError):
        state["integrity"], state["error"] = "fail", "file_missing_or_unreadable"
        return
    state["integrity"] = "pass" if state["expected_sha256"] == state["actual_sha256"] else "fail"
    if state["integrity"] == "fail":
        state["error"] = "checksum_mismatch"
        return
    record(state, "verified", now)


def assert_restored_mount(state, directory):
    """Require exactly the expected restored Nitro EBS disk, mounted read-only."""
    if not VOL.fullmatch(state["volume_id"] or ""):
        raise ValueError("Missing restored volume ID")
    by_id = Path("/dev/disk/by-id") / (
        "nvme-Amazon_Elastic_Block_Store_" + state["volume_id"].replace("-", ""))
    source = subprocess.run(
        ["findmnt", "--noheadings", "--raw", "--output", "SOURCE,OPTIONS",
         "--mountpoint", str(directory.resolve())],
        check=True, capture_output=True, text=True).stdout.strip().split()
    if (len(source) != 2 or "ro" not in source[1].split(",") or
            not by_id.exists() or not by_id.resolve().is_block_device() or
            Path(source[0]).resolve() != by_id.resolve()):
        raise ValueError("Mount must be the restored EBS disk, read-only; do not format it")


def summarize(state):
    e = state["events"]
    rpo = seconds(state["recovery_point"], state["failure_at"])
    verified = e.get("verified") if state["integrity"] == "pass" and not state["error"] else None
    outage = seconds(state["failure_at"], verified) if verified else None
    restore = seconds(e["restore_started"], verified) if verified else None
    rto_ok = outage <= state["rto_target_s"] if outage is not None else None
    rpo_ok = rpo <= state["rpo_target_s"]
    status = ("failed" if state["error"] else "incomplete" if verified is None else
              "pass" if rto_ok and rpo_ok else "objective_breach")

    def duration(start, finish):
        return seconds(e[start], e[finish]) if start in e and finish in e else None

    return {"version": VERSION, "mode": state["mode"], "status": status,
            "rto_target_s": state["rto_target_s"], "rpo_target_s": state["rpo_target_s"],
            "rto_observed_s": outage, "rpo_observed_s": rpo,
            "restore_to_verified_s": restore, "rto_met": rto_ok, "rpo_met": rpo_ok,
            "create_to_available_s": duration("restore_started", "volume_available"),
            "available_to_attached_s": duration("volume_available", "attached"),
            "attached_to_verified_s": duration("attached", "verified"),
            "integrity": state["integrity"], "error": state["error"],
            "failure_at": state["failure_at"], "recovery_point": state["recovery_point"],
            "events": e.copy()}


def save(path, state, initial=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if initial:
        with path.open("x", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        return
    # Atomic replacement after each milestone; never use reports as trusted state.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(state, f, indent=2)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load(path):
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("version") != VERSION or state.get("mode") not in ("aws", "simulation"):
        raise ValueError("Unsupported drill state")
    return state


def report(state, output):
    result = summarize(state)
    output.mkdir(parents=True, exist_ok=True)
    # Exclusive outputs avoid accidentally replacing evidence from another drill.
    json_path, csv_path = output / "recovery-report.json", output / "recovery-report.csv"
    if json_path.exists() or csv_path.exists():
        raise ValueError("Report directory already contains output; choose a new directory")
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    row = {k: v for k, v in result.items() if k != "events"}
    row.update({stage + "_at": result["events"].get(stage) for stage in STAGES})
    with csv_path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    return result


def restore(state, path, zone):
    if state["mode"] != "aws" or os.environ.get("ALLOW_AWS_CHARGES") != "I_ACCEPT_AWS_CHARGES":
        raise ValueError("Live mode needs prior cost approval and ALLOW_AWS_CHARGES")
    record(state, "restore_started")
    save(path, state)
    command = ["bash", str(Path(__file__).with_name("restore.sh")),
               state["snapshot_id"], zone, "--execute"]
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True)
        # Existing script reports any newly created ID on stderr before waiting.
        if result.stderr:
            print(result.stderr.rstrip(), file=sys.stderr)
        matches = re.findall(r"Restored volume created: (vol-[0-9a-f]{8,17})", result.stderr)
        if matches:
            state["volume_id"] = matches[-1]
        if result.returncode or not VOL.fullmatch(result.stdout.strip()):
            raise RuntimeError("restore_command_failed")
        state["volume_id"] = result.stdout.strip()
        record(state, "volume_available")
    except (OSError, RuntimeError, ValueError):
        state["error"] = "restore_failed_or_clock_invalid"
        save(path, state)
        raise ValueError("Restore failed; inspect stderr/state and clean up any created volume. Do not retry blindly.")
    save(path, state)


def demo(output, scenario):
    # Deterministic, labeled simulated times, real SHA-256 over locally copied bytes.
    base = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    payload = b"academic EBS recovery sample\n"
    expected = hashlib.sha256(payload).hexdigest()
    state = new_state("snap-0123456789abcdef0",
                      iso(base - timedelta(seconds=1800 if scenario == "rpo-breach" else 120)),
                      iso(base), expected, 300, 600, "simulation", base)
    record(state, "restore_started", base + timedelta(seconds=10))
    if scenario == "restore-failure":
        state["error"] = "restore_failed_or_clock_invalid"
    else:
        state["volume_id"] = "vol-0123456789abcdef1"
        record(state, "volume_available", base + timedelta(seconds=60))
        record(state, "attached", base + timedelta(seconds=90))
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            if scenario != "missing-file":
                (folder / "file.txt").write_bytes(payload if scenario != "corruption" else b"corrupted")
            verify_file(state, folder, base + timedelta(seconds=400 if scenario == "rto-breach" else 120))
    return report(state, output)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    start = subs.add_parser("start", help="initialize live state; does not call AWS")
    start.add_argument("state", type=Path)
    for k in ("snapshot", "recovery-point", "failure-at", "expected-sha256"):
        start.add_argument("--" + k, required=True)
    for k in ("rto", "rpo"):
        start.add_argument("--" + k, required=True, type=float, help="target in seconds")
    for name in ("restore", "attached", "verify", "report"):
        sub = subs.add_parser(name)
        sub.add_argument("state", type=Path)
        if name == "restore":
            sub.add_argument("--zone", required=True)
            sub.add_argument("--execute", action="store_true", required=True)
        elif name == "verify":
            sub.add_argument("--mount", required=True, type=Path)
        elif name == "report":
            sub.add_argument("--output", required=True, type=Path)
    simulate = subs.add_parser("demo", help="offline simulation; never invokes AWS")
    simulate.add_argument("--output", required=True, type=Path)
    simulate.add_argument("--scenario", choices=("success", "corruption", "missing-file",
        "rto-breach", "rpo-breach", "restore-failure"), default="success")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            print(json.dumps(demo(args.output, args.scenario), indent=2))
            return 0
        if args.command == "start":
            state = new_state(args.snapshot, args.recovery_point, args.failure_at,
                              args.expected_sha256, args.rto, args.rpo)
            save(args.state, state, initial=True)
            return 0
        state = load(args.state)
        if args.command == "report":
            print(json.dumps(report(state, args.output), indent=2))
            return 0
        if state["mode"] != "aws":
            raise ValueError("Live milestones require aws mode")
        if args.command == "restore":
            restore(state, args.state, args.zone)
            print(state["volume_id"])
        elif args.command == "attached":
            record(state, "attached")
            save(args.state, state)
        else:
            if tuple(state["events"]) != STAGES[:3] or state["error"]:
                raise ValueError("Record volume availability and attachment first")
            try:
                assert_restored_mount(state, args.mount)
            except (OSError, ValueError, subprocess.CalledProcessError):
                state["error"], state["integrity"] = "wrong_or_unmounted_device", "fail"
            else:
                verify_file(state, args.mount)
            save(args.state, state)
            print(json.dumps(summarize(state), indent=2))
            return 0 if summarize(state)["status"] == "pass" else 1
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print("ERROR:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
