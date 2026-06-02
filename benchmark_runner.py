"""
benchmark_runner.py — Backward-compatible entry point for the Workflow Benchmark Framework.

This file was previously a 2150-line monolithic script.
It is now a thin wrapper that delegates to the modular framework in core/ and suites/.

Usage (unchanged):
    python benchmark_runner.py

For richer CLI options, use:
    python run.py --help
"""

import os
import sys
import time
import datetime
import logging
from pathlib import Path

_SCRIPT_PATH = Path(__file__).resolve()
_BASE_DIR = _SCRIPT_PATH.parent

# Auto-restart in venv if available (preserved from original)
_VENV_PYTHON = _BASE_DIR / "venv" / "Scripts" / "python.exe"
if _VENV_PYTHON.exists() and Path(sys.executable).resolve() != _VENV_PYTHON.resolve():
    os.execv(str(_VENV_PYTHON), [str(_VENV_PYTHON), str(_SCRIPT_PATH), *sys.argv[1:]])

# Ensure the project root is on sys.path
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))


def main():
    from core.config import BenchmarkConfig
    from core.logging_setup import setup_logging
    from core.registry import SuiteRegistry
    from core.executor import SuiteExecutor
    from core.benchmark import BenchmarkStatus
    import suites  # triggers registration

    from reporting.scoring import compute_category_scores, compute_overall_score
    from reporting.json_report import write_json_report
    from reporting.text_report import write_text_report
    from reporting.markdown_report import write_markdown_report
    from history.comparator import HistoryComparator

    # Parse simple CLI args for backward compat
    mode = "quick"
    for i, arg in enumerate(sys.argv[1:]):
        if arg == "--mode" and i + 1 < len(sys.argv) - 1:
            mode = sys.argv[i + 2]

    # Setup
    config_path = _BASE_DIR / "benchmark_config.json"
    config = BenchmarkConfig(
        mode=mode,
        config_path=str(config_path) if config_path.exists() else None,
    )

    log = setup_logging(_BASE_DIR)
    log.info("=" * 60)
    log.info("  WORKFLOW BENCHMARK SUITE")
    log.info(f"  Mode: {config.mode.upper()}")
    log.info(f"  Started: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info("=" * 60)

    # Execute all enabled suites
    executor = SuiteExecutor()
    results = {}
    total_t0 = time.perf_counter()

    for suite in SuiteRegistry.get_enabled(config):
        if not suite.is_available():
            log.info(f"Skipping {suite.name}: not available (missing dependencies)")
            results[suite.name] = {
                "status": "SKIPPED",
                "reason": "dependencies not available",
            }
            continue

        result = executor.run(suite, config)

        # Convert to dict format for backward compatibility with existing JSON/report format
        suite_data = {"status": result.status.value}
        suite_data.update(result.metrics)
        if result.error:
            suite_data["error"] = result.error
        results[suite.name] = suite_data

    total_elapsed = time.perf_counter() - total_t0

    # Scoring
    category_scores = compute_category_scores(results)
    weights = config.get_category_weights()
    overall_score = compute_overall_score(category_scores, weights)

    # Reports
    json_path = str(_BASE_DIR / "workflow_benchmark.json")
    report_path = str(_BASE_DIR / "workflow_benchmark_report.txt")
    md_path = str(_BASE_DIR / "workflow_benchmark_report.md")

    write_json_report(results, category_scores, overall_score, total_elapsed, json_path)
    log.info(f"\nJSON results saved to: {json_path}")

    write_text_report(results, category_scores, overall_score, total_elapsed, report_path)
    log.info(f"Report saved to: {report_path}")

    write_markdown_report(results, category_scores, overall_score, total_elapsed, md_path)
    log.info(f"Markdown report saved to: {md_path}")

    # Historical comparison
    comparator = HistoryComparator(_BASE_DIR / "history")
    previous = comparator.get_latest_run()
    comparator.save_run(json_path)

    if previous:
        comparison = comparator.compare(json_path, previous)
        comparison_text = comparator.format_comparison(comparison)
        log.info(comparison_text)

    log.info(f"\nOverall Score: {overall_score} / 100")
    log.info(f"Total time   : {total_elapsed:.1f}s")


if __name__ == "__main__":
    main()
