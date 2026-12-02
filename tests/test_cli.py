"""命令行界面端到端冒烟测试。"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent


class TestCLI(unittest.TestCase):
    def test_cli_forward_example_5_6(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "cli_test.db"
            proc = subprocess.run(
                [sys.executable, "main.py", "--db", str(db_path)],
                cwd=PROJECT_DIR,
                input="7\nF1 F3 F12 F13\n0\n",
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("R9", proc.stdout)
            self.assertIn("DEDUCES", proc.stdout)
            self.assertIn("豹", proc.stdout)


if __name__ == "__main__":
    unittest.main()
