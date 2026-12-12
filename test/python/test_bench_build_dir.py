"""Exercise the public make bench target with a non-default build directory."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class BenchBuildDirTest(unittest.TestCase):
    def test_build_and_ctest_use_the_same_directory(self):
        for name in ("alternate-build", "alternate build"):
            with self.subTest(name=name):
                self.check_build_dir(name)

    def check_build_dir(self, name):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sandbox = root / "source"
            (sandbox / "tools").mkdir(parents=True)
            (sandbox / "build").mkdir()
            shutil.copy2(ROOT / "Makefile", sandbox)
            shutil.copy2(ROOT / "tools" / "run_benchmarks.py", sandbox / "tools")
            build = root / name
            executable_dir = root / "bin"
            executable_dir.mkdir()
            ctest = executable_dir / "ctest"
            ctest.write_text(
                '#!/bin/sh\n'
                'printf "%s\\n" "$PWD" > "$CTEST_WORKING_DIR"\n',
                encoding="utf-8",
            )
            ctest.chmod(0o755)
            cmake = executable_dir / "cmake"
            cmake.write_text(
                '#!/bin/sh\n'
                '[ "$1" = "--build" ] || [ "$1" = ".." ] && exit 0\n'
                '[ "$1" = "-S" ] && [ "$3" = "-B" ] && mkdir -p "$4"\n',
                encoding="utf-8",
            )
            cmake.chmod(0o755)
            log = root / "ctest-path"
            result = subprocess.run(
                ["make", "bench", f"BUILD_DIR={build}", "MAKE=true"],
                cwd=sandbox,
                env={
                    **os.environ,
                    "PATH": f"{executable_dir}{os.pathsep}{os.environ['PATH']}",
                    "CTEST_WORKING_DIR": str(log),
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(build.is_dir(), "configure must create the requested directory")
            self.assertEqual(log.read_text(encoding="utf-8").strip(), str(build.resolve()))


if __name__ == "__main__":
    unittest.main()
