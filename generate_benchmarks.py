"""
generate_benchmarks.py
Legacy compatibility script.

Previously wrote benchmark_runner.py from a string literal.
Now verifies the modular framework is intact.

Run automatically by run_workflow_benchmark.bat if benchmark_runner.py is missing.
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

REQUIRED_FILES = [
    "run.py",
    "benchmark_runner.py",
    "benchmark_config.json",
    "core/__init__.py",
    "core/benchmark.py",
    "core/suite.py",
    "core/registry.py",
    "core/executor.py",
    "core/metrics.py",
    "core/logging_setup.py",
    "core/config.py",
    "core/helpers.py",
    "suites/__init__.py",
    "suites/system.py",
    "suites/cpu.py",
    "suites/memory.py",
    "suites/pandas_suite.py",
    "suites/numpy_suite.py",
    "suites/sklearn_suite.py",
    "suites/xgboost_suite.py",
    "suites/sqlite_suite.py",
    "suites/json_suite.py",
    "suites/filesystem_suite.py",
    "suites/multitask_suite.py",
    "suites/compression_suite.py",
    "suites/git_suite.py",
    "suites/python_suite.py",
    "suites/e2e_ml_suite.py",
    "suites/nextjs_suite.py",
    "suites/ai_suite.py",
    "suites/browser_suite.py",
    "reporting/__init__.py",
    "reporting/scoring.py",
    "reporting/json_report.py",
    "reporting/text_report.py",
    "reporting/markdown_report.py",
    "history/comparator.py",
]


def check_integrity():
    """Verify all framework files exist."""
    missing = []
    for relpath in REQUIRED_FILES:
        full_path = BASE_DIR / relpath
        if not full_path.exists():
            missing.append(relpath)

    if missing:
        print("[generate_benchmarks.py] WARNING: Missing framework files:")
        for f in missing:
            print(f"  - {f}")
        print()
        print("The modular benchmark framework may not be fully installed.")
        print("Please restore the missing files from source control.")
        return False

    print("[generate_benchmarks.py] Framework integrity check passed.")
    print(f"  All {len(REQUIRED_FILES)} required files present.")
    return True


def main():
    ok = check_integrity()
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
