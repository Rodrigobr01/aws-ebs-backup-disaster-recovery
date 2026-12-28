import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from local_recovery import run_drill,dashboard

class LocalRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def test_measured_copy(self):
        r=run_drill(self.dir)
        self.assertEqual(r["status"],"pass")
        self.assertGreaterEqual(r["rto_observed_s"],0)
        self.assertEqual(r["expected_sha256"],r["actual_sha256"])
    def test_corruption(self):
        self.assertEqual(run_drill(self.dir,"corruption")["alert"],"checksum_mismatch")
    def test_missing(self):
        self.assertEqual(run_drill(self.dir,"missing")["integrity"],"fail")
    def test_backup_failure(self):
        self.assertEqual(run_drill(self.dir,"backup-failure")["alert"],"injected_backup_failure")
    def test_restore_failure(self):
        self.assertIsNone(run_drill(self.dir,"restore-failure")["rto_observed_s"])
    def test_history(self):
        a=run_drill(self.dir);b=run_drill(self.dir)
        self.assertNotEqual(a["id"],b["id"])
        self.assertEqual(len(list(self.dir.glob("*.json"))),2)
    def test_dashboard(self):
        run_drill(self.dir);run_drill(self.dir,"corruption")
        output=self.dir/"dashboard.html"
        self.assertEqual(dashboard(self.dir,output),2)
        self.assertIn("1 alertas",output.read_text())
    def test_invalid_scenario(self):
        with self.assertRaises(ValueError):run_drill(self.dir,"bad")
