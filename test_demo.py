"""Run python test_demo.py to see a broken mesh, its diagnosis and a repair."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

TOOL = Path(__file__).resolve().with_name("preflight.py")
VERTICES = """v 0 0 0
v 1 0 0
v 1 1 0
v 0 1 0
"""


class RepairDemo(unittest.TestCase):
    def test_broken_export(self):
        self.check_panel(
            "Broken export", "f 1 2 3\nf 1 3 5\n", 1,
            "panel.obj: 4 vertex records, 1 estimated triangles\n"
            "  line 6: invalid vertex reference 5\n",
        )

    def test_repaired_export(self):
        self.check_panel(
            "Use vertex 4 for the upper left corner", "f 1 2 3\nf 1 3 4\n", 0,
            "panel.obj: 4 vertex records, 2 estimated triangles\n",
        )

    def check_panel(self, title, faces, code, expected):
        with TemporaryDirectory() as directory:
            panel = Path(directory) / "panel.obj"
            panel.write_text(VERTICES + faces, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(TOOL), "--budget", "2", panel.name],
                cwd=directory, capture_output=True, text=True, timeout=10,
            )
            if __name__ == "__main__":
                print(f"\n{title}")
                for line, record in enumerate((VERTICES + faces).splitlines(), 1):
                    print(f"{line:2} | {record}")
                print("$ python preflight.py --budget 2 panel.obj")
                print(result.stdout, end="", flush=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(result.stdout, expected)


if __name__ == "__main__":
    unittest.main()
