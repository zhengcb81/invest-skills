from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path


SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))

import verify_suite  # noqa: E402


class VerifySuiteRunnerTests(unittest.TestCase):
    def test_runs_unittest_only_files_via_unittest_runner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            test_file = root / "test_unit_sample.py"
            test_file.write_text(
                "import unittest\n\n"
                "class SampleTests(unittest.TestCase):\n"
                "    def test_ok(self):\n"
                "        self.assertEqual(1 + 1, 2)\n\n"
                "if __name__ == '__main__':\n"
                "    unittest.main()\n",
                encoding="utf-8",
            )
            self.assertTrue(verify_suite.is_unittest_script(test_file))
            count = verify_suite.run_tests([test_file], env=dict(os.environ), coverage=False, cwd=root)
            self.assertEqual(count, 1)

    def test_runs_pytest_style_files_via_pytest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests_dir = root / "tests"
            tests_dir.mkdir()
            test_file = tests_dir / "test_pytest_sample.py"
            test_file.write_text(
                "import pytest\n\n"
                "@pytest.mark.parametrize('x', [1, 2])\n"
                "def test_positive(x):\n"
                "    assert x > 0\n",
                encoding="utf-8",
            )
            self.assertFalse(verify_suite.is_unittest_script(test_file))
            count = verify_suite.run_tests(
                verify_suite.test_files(tests_dir),
                env=dict(os.environ),
                coverage=False,
                cwd=root,
                pytest_root=tests_dir,
            )
            self.assertEqual(count, 2)

    def test_runs_mixed_unittest_and_pytest_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unit_file = root / "test_unit_mix.py"
            unit_file.write_text(
                "import unittest\n\n"
                "class MixUnit(unittest.TestCase):\n"
                "    def test_one(self):\n"
                "        self.assertTrue(True)\n\n"
                "if __name__ == '__main__':\n"
                "    unittest.main()\n",
                encoding="utf-8",
            )
            pytest_file = root / "test_pytest_mix.py"
            pytest_file.write_text(
                "def test_two():\n"
                "    assert 2 == 2\n",
                encoding="utf-8",
            )
            count = verify_suite.run_tests(
                [unit_file, pytest_file],
                env=dict(os.environ),
                coverage=False,
                cwd=root,
            )
            self.assertEqual(count, 2)


if __name__ == "__main__":
    unittest.main()
