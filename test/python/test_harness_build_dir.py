"""A custom test build must contain the executable the integration suite runs."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class HarnessBuildDirTests(unittest.TestCase):
    def test_make_test_builds_and_tests_one_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source"
            shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(".git", "build", "__pycache__"))
            build = Path(directory) / "verification build"
            result = subprocess.run(
                ["make", "test", f"BUILD_DIR={build}", f"CMAKE={os.environ.get('CMAKE', 'cmake')}"],
                cwd=source, capture_output=True, text=True, timeout=150,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((build / "apron").is_file())
            self.assertIn("All micro-benchmarks completed successfully.", result.stdout)
            self.assertFalse((source / "build").exists(), "test silently rebuilt and used the default directory")


if __name__ == "__main__":
    unittest.main()
