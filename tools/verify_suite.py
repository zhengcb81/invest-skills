"""One command for the complete revenue/invest release gate."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from jsonschema.validators import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
_UNITTEST_MAIN_RE = re.compile(r"\bunittest\.main\s*\(")
_PYTEST_IMPORT_RE = re.compile(r"(?m)^\s*(?:import\s+pytest\b|from\s+pytest\b)")
_PYTEST_PASSED_RE = re.compile(r"(\d+)\s+passed\b")


def run(command: list[str], *, env: dict[str, str], cwd: Path = ROOT) -> str:
    print("RUN", " ".join(command))
    completed = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
    output = completed.stdout + completed.stderr
    if completed.returncode:
        print(output)
        raise SystemExit(completed.returncode)
    return output


def test_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("test_*.py") if not set(path.parts) & {"__pycache__", ".codegraph"})


def is_unittest_script(path: Path) -> bool:
    """Return True for standalone unittest scripts without pytest dependencies."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return bool(_UNITTEST_MAIN_RE.search(text)) and not bool(_PYTEST_IMPORT_RE.search(text))


def _offline_markexpr(project_root: Path) -> str | None:
    """Build an offline marker expression when the target repo declares markers."""
    ini = project_root / "pytest.ini"
    if not ini.is_file():
        return None
    text = ini.read_text(encoding="utf-8", errors="replace")
    clauses: list[str] = []
    if re.search(r"(?m)^\s*live\s*:", text):
        clauses.append("not live")
    if re.search(r"(?m)^\s*composition\s*:", text):
        clauses.append("not composition")
    if sys.platform == "win32" and re.search(r"(?m)^\s*posix_only\s*:", text):
        clauses.append("not posix_only")
    elif sys.platform != "win32" and re.search(r"(?m)^\s*windows_only\s*:", text):
        clauses.append("not windows_only")
    return " and ".join(clauses) if clauses else None


def _run_pytest(
    targets: list[str],
    *,
    env: dict[str, str],
    cwd: Path,
    coverage: bool,
    markexpr: str | None = None,
) -> int:
    command = [sys.executable, "-m", "pytest", "-q", "--tb=short"]
    if coverage:
        command = [sys.executable, "-m", "coverage", "run", "--parallel-mode", "-m", "pytest", "-q", "--tb=short"]
    if markexpr:
        command.extend(["-m", markexpr])
    command.extend(targets)
    output = run(command, env=env, cwd=cwd)
    match = _PYTEST_PASSED_RE.search(output)
    if not match:
        raise SystemExit(f"pytest passed count missing from {' '.join(targets)}")
    return int(match.group(1))


def run_tests(
    files: list[Path],
    *,
    env: dict[str, str],
    coverage: bool,
    cwd: Path = ROOT,
    pytest_root: Path | None = None,
    markexpr: str | None = None,
) -> int:
    if not files:
        raise SystemExit("zero test files discovered")
    unittest_files = [path for path in files if is_unittest_script(path)]
    pytest_files = [path for path in files if path not in unittest_files]

    if pytest_root is not None and pytest_files:
        count = _run_pytest([str(pytest_root)], env=env, cwd=cwd, coverage=coverage, markexpr=markexpr)
        if count == 0:
            raise SystemExit("zero tests executed")
        return count

    count = 0
    for test in unittest_files:
        command = [sys.executable, str(test)]
        if coverage:
            command = [sys.executable, "-m", "coverage", "run", "--parallel-mode", str(test)]
        output = run(command, env=env, cwd=cwd)
        match = re.search(r"Ran (\d+) tests?", output)
        if not match:
            raise SystemExit(f"test count missing from {test}")
        count += int(match.group(1))

    if pytest_files:
        count += _run_pytest(
            [str(path) for path in pytest_files],
            env=env,
            cwd=cwd,
            coverage=coverage,
            markexpr=markexpr,
        )

    if count == 0:
        raise SystemExit("zero tests executed")
    return count


def validate_schemas() -> None:
    import json

    schemas = sorted((ROOT / "schemas").glob("*.schema.json"))
    if not schemas:
        raise SystemExit("zero JSON schemas discovered")
    for path in schemas:
        Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))
    print(f"validated {len(schemas)} JSON schemas")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the complete invest-suite release gate")
    parser.add_argument("--revenue-dir", type=Path, required=True)
    parser.add_argument("--skip-install-check", action="store_true")
    parser.add_argument("--no-coverage", action="store_true")
    args = parser.parse_args()
    revenue = args.revenue_dir.resolve()
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env["REVENUE_FORECAST_DIR"] = str(revenue)
    env.pop("REVENUE_ATTESTATION_PROVIDER", None)

    revenue_tests_dir = revenue / "tests"
    revenue_count = run_tests(
        test_files(revenue_tests_dir),
        env=env,
        coverage=False,
        cwd=revenue,
        pytest_root=revenue_tests_dir,
        markexpr=_offline_markexpr(revenue),
    )
    invest_env = dict(env)
    core_scripts = str(ROOT / "invest-core" / "scripts")
    existing_pythonpath = invest_env.get("PYTHONPATH", "")
    invest_env["PYTHONPATH"] = (
        core_scripts
        if not existing_pythonpath
        else core_scripts + os.pathsep + existing_pythonpath
    )
    if not args.no_coverage:
        run([sys.executable, "-m", "coverage", "erase"], env=invest_env)
    invest_count = run_tests(test_files(ROOT / "tests") + [
        path for skill in ROOT.glob("invest-*") for path in test_files(skill / "tests")
    ], env=invest_env, coverage=not args.no_coverage)
    if not args.no_coverage:
        run([sys.executable, "-m", "coverage", "combine"], env=invest_env)
        print(run([sys.executable, "-m", "coverage", "report", "--include=*/invest-*/scripts/*.py"], env=invest_env))

    run(["ruff", "check", "."], env=env)
    scripts = sorted(str(path) for skill in ROOT.glob("invest-*") for path in (skill / "scripts").glob("*.py"))
    run(["mypy", "--ignore-missing-imports", *scripts], env=env)
    run([sys.executable, "-m", "compileall", "-q", *[str(ROOT / name) for name in (
        "invest-core", "invest-financials", "invest-valuation", "invest-sotp", "invest-management",
        "invest-moat", "invest-distribution", "invest-compare", "invest-psychology", "invest-framework", "tests_support",
    )]], env=env)
    validate_schemas()
    run([sys.executable, str(ROOT / "tools" / "validate_skills.py")], env=env)
    if not args.skip_install_check:
        run([sys.executable, str(ROOT / "tools" / "sync_installations.py")], env=env)
    print(f"PASS revenue_tests={revenue_count} invest_tests={invest_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
