"""Compile and run the C++ version in a temporary folder. Skipped without a compiler."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("c++"), "no C++ compiler")
class CppStoreTests(unittest.TestCase):
    def test_cpp_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "z001"
            build = subprocess.run(
                ["c++", "-std=c++17", "-Wall", "-Wextra", str(HERE / "detection_store_test.cpp"), "-o", str(binary)],
                capture_output=True, text=True, timeout=60)
            self.assertEqual((build.returncode, build.stderr), (0, ""))
            run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=30)
            self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == "__main__":
    unittest.main()
