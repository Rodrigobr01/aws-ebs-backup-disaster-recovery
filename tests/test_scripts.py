import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from costs import estimate

FAKE = """#!/usr/bin/env bash
echo "$*" >> "$MOCK_LOG"
case "$*" in
  *describe-volumes*) echo "${MOCK_TAG:-aws-ebs-dr}";;
  *describe-snapshots*State*) echo "${MOCK_STATE:-completed}";;
  *describe-snapshots*) echo "${MOCK_TAG:-aws-ebs-dr}";;
  *create-snapshot*) echo snap-0123456789abcdef0;;
  *create-volume*) echo vol-0123456789abcdef1;;
  *wait*) exit 0;;
  *) exit 99;;
esac
"""
class Scripts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        fake = self.path / "aws"
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.log = self.path / "calls"
        self.env = dict(os.environ, PATH=str(self.path)+os.pathsep+os.environ["PATH"], MOCK_LOG=str(self.log), AWS_REGION="us-west-2")
        self.env.pop("ALLOW_AWS_CHARGES", None)
        self.env.pop("WRITES_QUIESCED", None)
    def run_script(self, name, *args, **extra):
        return subprocess.run(["bash",str(ROOT/"scripts"/name),*args],env=dict(self.env,**extra),capture_output=True,text=True)
    def approved(self):
        return dict(ALLOW_AWS_CHARGES="I_ACCEPT_AWS_CHARGES", WRITES_QUIESCED="YES")
    def test_backup_dry_run(self):
        r=self.run_script("backup.sh","vol-0123456789abcdef0")
        self.assertEqual(r.returncode,0); self.assertFalse(self.log.exists())
    def test_restore_dry_run(self):
        r=self.run_script("restore.sh","snap-0123456789abcdef0","us-west-2a")
        self.assertEqual(r.returncode,0); self.assertFalse(self.log.exists())
    def test_no_approval(self):
        self.assertNotEqual(self.run_script("backup.sh","vol-0123456789abcdef0","--execute").returncode,0)
        self.assertFalse(self.log.exists())
    def test_no_quiesce(self):
        self.assertNotEqual(self.run_script("backup.sh","vol-0123456789abcdef0","--execute",ALLOW_AWS_CHARGES="I_ACCEPT_AWS_CHARGES").returncode,0)
        self.assertFalse(self.log.exists())
    def test_invalid_id(self):
        self.assertNotEqual(self.run_script("backup.sh","bad").returncode,0)
    def test_invalid_zone(self):
        self.assertNotEqual(self.run_script("restore.sh","snap-0123456789abcdef0","eu-west-1a").returncode,0)
    def test_tag_rejected(self):
        r=self.run_script("backup.sh","vol-0123456789abcdef0","--execute",MOCK_TAG="other",**self.approved())
        self.assertNotEqual(r.returncode,0); self.assertNotIn("create-snapshot",self.log.read_text())
    def test_backup(self):
        r=self.run_script("backup.sh","vol-0123456789abcdef0","--execute",**self.approved())
        self.assertEqual(r.returncode,0,r.stderr); self.assertIn("snap-0123456789abcdef0",r.stdout); self.assertIn("wait snapshot-completed",self.log.read_text())
    def test_restore(self):
        r=self.run_script("restore.sh","snap-0123456789abcdef0","us-west-2a","--execute",**self.approved())
        self.assertEqual(r.returncode,0,r.stderr); self.assertIn("vol-0123456789abcdef1",r.stdout); self.assertIn("--encrypted",self.log.read_text())
    def test_restore_pending(self):
        r=self.run_script("restore.sh","snap-0123456789abcdef0","us-west-2a","--execute",MOCK_STATE="pending",**self.approved())
        self.assertNotEqual(r.returncode,0); self.assertNotIn("create-volume",self.log.read_text())
    def test_restore_no_approval(self):
        r=self.run_script("restore.sh","snap-0123456789abcdef0","us-west-2a","--execute")
        self.assertNotEqual(r.returncode,0); self.assertFalse(self.log.exists())
    def test_invalid_mode(self):
        self.assertNotEqual(self.run_script("backup.sh","vol-0123456789abcdef0","--typo").returncode,0)
        self.assertFalse(self.log.exists())
    def test_cost(self):
        self.assertAlmostEqual(sum(estimate(730,730,1,1).values()),12.192)
    def test_cost_negative(self):
        with self.assertRaises(ValueError): estimate(-1,1,1,1)
if __name__ == "__main__":
    unittest.main()
