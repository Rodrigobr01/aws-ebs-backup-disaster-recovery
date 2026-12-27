import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import recovery_drill as dr


class RecoveryDrill(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.base = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        self.sha = hashlib.sha256(b"file").hexdigest()
        self.state = dr.new_state("snap-0123456789abcdef0",
            dr.iso(self.base - timedelta(seconds=60)), dr.iso(self.base),
            self.sha, 300, 600, now=self.base)

    def advance(self):
        for i, stage in enumerate(dr.STAGES[:3], start=1):
            dr.record(self.state, stage, self.base + timedelta(seconds=10*i))

    def test_success_demo_and_csv(self):
        result = dr.demo(self.directory, "success")
        self.assertEqual(result["mode"], "simulation")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["rto_observed_s"], 120)
        self.assertEqual(result["rpo_observed_s"], 120)
        self.assertEqual(result["restore_to_verified_s"], 110)
        self.assertEqual(sum(result[s] for s in (
            "create_to_available_s","available_to_attached_s","attached_to_verified_s")), 110)
        with (self.directory/"recovery-report.csv").open(newline="") as f:
            row = next(csv.DictReader(f))
        self.assertEqual(row["mode"], "simulation")
        self.assertEqual(row["restore_to_verified_s"], "110.0")
        self.assertEqual(json.loads((self.directory/"recovery-report.json").read_text()), result)

    def test_corruption(self):
        result = dr.demo(self.directory, "corruption")
        self.assertEqual(result["error"], "checksum_mismatch")
        self.assertEqual(result["integrity"], "fail")
        self.assertIsNone(result["rto_observed_s"])
        self.assertIsNone(result["restore_to_verified_s"])

    def test_missing_file(self):
        result = dr.demo(self.directory, "missing-file")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "file_missing_or_unreadable")

    def test_rto_breach(self):
        result = dr.demo(self.directory, "rto-breach")
        self.assertEqual(result["status"], "objective_breach")
        self.assertFalse(result["rto_met"])
        self.assertTrue(result["rpo_met"])

    def test_rpo_breach(self):
        result = dr.demo(self.directory, "rpo-breach")
        self.assertEqual(result["status"], "objective_breach")
        self.assertTrue(result["rto_met"])
        self.assertFalse(result["rpo_met"])

    def test_restore_failure(self):
        result = dr.demo(self.directory, "restore-failure")
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(result["create_to_available_s"])
        self.assertIsNone(result["rto_observed_s"])

    def test_incomplete_does_not_claim_rto(self):
        self.assertEqual(dr.summarize(self.state)["status"], "incomplete")
        self.assertIsNone(dr.summarize(self.state)["rto_met"])

    def test_reject_missing_timezone(self):
        with self.assertRaises(ValueError):
            dr.timestamp("2026-01-01T12:00:00")

    def test_reject_invalid_target(self):
        for n in (0,-1,float("nan"),float("inf")):
            with self.subTest(n=n), self.assertRaises(ValueError):
                dr.target(n)

    def test_reject_future_recovery_point(self):
        with self.assertRaises(ValueError):
            dr.new_state("snap-0123456789abcdef0", dr.iso(self.base+timedelta(seconds=10)),
                dr.iso(self.base), self.sha, 300, 600, now=self.base)

    def test_reject_out_of_order(self):
        with self.assertRaises(ValueError):
            dr.record(self.state,"attached",self.base)

    def test_reject_clock_rollback(self):
        dr.record(self.state,"restore_started",self.base+timedelta(seconds=10))
        with self.assertRaises(ValueError):
            dr.record(self.state,"volume_available",self.base)

    def test_verified_integrity_and_exact_threshold(self):
        self.advance()
        (self.directory/"file.txt").write_bytes(b"file")
        dr.verify_file(self.state,self.directory,self.base+timedelta(seconds=300))
        self.assertEqual(dr.summarize(self.state)["status"],"pass")
        self.assertEqual(dr.summarize(self.state)["rto_observed_s"],300)

    def test_reject_symlink_file(self):
        self.advance()
        source = self.directory/"original"
        source.write_bytes(b"file")
        try:
            (self.directory/"file.txt").symlink_to(source)
        except OSError:
            self.skipTest("Symlinks unavailable")
        dr.verify_file(self.state,self.directory)
        self.assertEqual(self.state["integrity"],"fail")

    def test_restore_cost_guard(self):
        with patch.dict(os.environ, {"ALLOW_AWS_CHARGES":""}), patch.object(dr.subprocess,"run") as run:
            with self.assertRaises(ValueError):
                dr.restore(self.state,self.directory/"state.json","us-west-2a")
            run.assert_not_called()

    def test_mock_restore_records_availability(self):
        path = self.directory/"state.json"
        fake = subprocess.CompletedProcess([],0,"vol-0123456789abcdef1\n","")
        with patch.dict(os.environ, {"ALLOW_AWS_CHARGES":"I_ACCEPT_AWS_CHARGES"}), patch.object(dr.subprocess,"run", return_value=fake) as run:
            dr.restore(self.state,path,"us-west-2a")
            self.assertIn("--execute",run.call_args.args[0])
        self.assertEqual(dr.load(path)["volume_id"],"vol-0123456789abcdef1")
        self.assertIn("volume_available",dr.load(path)["events"])

    def test_mock_wait_failure_retains_volume_id(self):
        path = self.directory/"state.json"
        fake = subprocess.CompletedProcess([],1,"","Restored volume created: vol-0123456789abcdef1\n")
        with patch.dict(os.environ, {"ALLOW_AWS_CHARGES":"I_ACCEPT_AWS_CHARGES"}), patch.object(dr.subprocess,"run",return_value=fake):
            with self.assertRaises(ValueError):
                dr.restore(self.state,path,"us-west-2a")
        self.assertEqual(dr.load(path)["volume_id"],"vol-0123456789abcdef1")
        self.assertEqual(dr.summarize(dr.load(path))["status"],"failed")

    def test_mount_rejects_wrong_device(self):
        self.state["volume_id"]="vol-0123456789abcdef1"
        fake = subprocess.CompletedProcess([],0,"/dev/wrong rw,relatime\n","")
        with patch.object(dr.subprocess,"run",return_value=fake):
            with self.assertRaises(ValueError):
                dr.assert_restored_mount(self.state,self.directory)

    def test_no_overwrite_state(self):
        path=self.directory/"state.json"
        dr.save(path,self.state,initial=True)
        with self.assertRaises(FileExistsError):
            dr.save(path,self.state,initial=True)

    def test_no_overwrite_reports(self):
        dr.demo(self.directory,"success")
        with self.assertRaises(ValueError):
            dr.demo(self.directory,"corruption")

    def test_report_omits_resource_identifiers_and_hash(self):
        result=dr.summarize(self.state)
        self.assertNotIn("snapshot_id", result)
        self.assertNotIn("volume_id", result)
        self.assertNotIn("expected_sha256", result)

    def test_demo_cli_never_calls_aws(self):
        with patch.object(dr.subprocess,"run") as run:
            self.assertEqual(dr.main(["demo","--output",str(self.directory),
                                     "--scenario","success"]),0)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
