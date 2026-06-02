#!/usr/bin/env python3
"""
run.py — Rich CLI entry point for the Workflow Benchmark Framework.

Usage:
    python run.py                        # quick mode (default)
    python run.py --mode full            # full mode
    python run.py --mode quick           # explicit quick mode
    python run.py --suite pandas         # run single suite
    python run.py --suite pandas numpy   # run multiple suites
    python run.py --list                 # list available suites
    python run.py --compare              # compare with last run
    python run.py --config path.json     # custom config file
"""

import os
import sys
import json
import time
import argparse
import datetime
import logging
from pathlib import Path

_SCRIPT_PATH = Path(__file__).resolve()
_BASE_DIR = _SCRIPT_PATH.parent

# Ensure the project root is on sys.path so 'core' and 'suites' are importable
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

# Auto-restart in venv if available
_VENV_PYTHON = _BASE_DIR / "venv" / "Scripts" / "python.exe"
if _VENV_PYTHON.exists() and Path(sys.executable).resolve() != _VENV_PYTHON.resolve():
    os.execv(str(_VENV_PYTHON), [str(_VENV_PYTHON), str(_SCRIPT_PATH), *sys.argv[1:]])


def parse_args():
    parser = argparse.ArgumentParser(
        description="Workflow Benchmark Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                          Quick mode (5-10 minutes)
  python run.py --mode full              Full mode (30-60 minutes)
  python run.py --suite pandas numpy     Run specific suites only
  python run.py --list                   List all available suites
  python run.py --compare                Show comparison with previous run
        """,
    )
    parser.add_argument(
        "--mode",
        choices=["quick", "full"],
        default=None,
        help="Benchmark mode: quick (5-10 min) or full (30-60 min). Overrides config file.",
    )
    parser.add_argument(
        "--suite",
        nargs="+",
        default=None,
        help="Run only specific suite(s) by name.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_suites",
        help="List all available suites and exit.",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Show comparison with previous run and exit.",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to custom benchmark_config.json.",
    )
    return parser.parse_args()


def list_suites():
    """List all registered suites with availability status."""
    from core.registry import SuiteRegistry
    import suites  # triggers registration

    all_suites = SuiteRegistry.get_all()
    print("\n" + "=" * 60)
    print("  AVAILABLE BENCHMARK SUITES")
    print("=" * 60)
    print(f"\n  {'Name':<25} {'Category':<15} {'Available':<10}")
    print("  " + "-" * 50)
    for s in all_suites:
        avail = "Yes" if s.is_available() else "No"
        print(f"  {s.name:<25} {s.category:<15} {avail:<10}")
    print(f"\n  Total: {len(all_suites)} suites")
    print("=" * 60 + "\n")


def show_comparison():
    """Show comparison with most recent previous run."""
    from history.comparator import HistoryComparator

    json_file = _BASE_DIR / "workflow_benchmark.json"
    comparator = HistoryComparator(_BASE_DIR / "history")

    if not json_file.exists():
        print("No current results found. Run the benchmark first.")
        return

    latest = comparator.get_latest_run()
    if latest is None:
        print("No previous runs found in history.")
        return

    comparison = comparator.compare(json_file, latest)
    print(comparator.format_comparison(comparison))


def run_benchmark(args):
    """Execute the benchmark framework."""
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

    # Setup
    config_path = args.config or str(_BASE_DIR / "benchmark_config.json")
    config = BenchmarkConfig(
        mode=args.mode,
        config_path=config_path if Path(config_path).exists() else None,
    )

    log = setup_logging(_BASE_DIR)
    log.info("=" * 60)
    log.info("  WORKFLOW BENCHMARK SUITE")
    log.info(f"  Mode: {config.mode.upper()}")
    log.info(f"  Started: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info("=" * 60)

    # Determine which suites to run
    if args.suite:
        # Run only specified suites
        requested = [name.lower() for name in args.suite]
        all_suites = SuiteRegistry.get_all()
        selected = [s for s in all_suites if s.name.lower() in requested]
        not_found = [name for name in requested if not any(s.name.lower() == name for s in all_suites)]
        if not_found:
            log.warning(f"Suites not found: {', '.join(not_found)}")
    else:
        selected = SuiteRegistry.get_enabled(config)

    # Execute suites
    executor = SuiteExecutor()
    results = {}
    total_t0 = time.perf_counter()

    for suite in selected:
        if not suite.is_available():
            log.info(f"Skipping {suite.name}: not available (missing dependencies)")
            results[suite.name] = {
                "status": "SKIPPED",
                "reason": "dependencies not available",
            }
            continue

        result = executor.run(suite, config)

        # Convert to dict format for backward compatibility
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
    log.info(f"Mode         : {config.mode}")


def main():
    args = parse_args()

    if args.list_suites:
        list_suites()
        return

    if args.compare:
        show_comparison()
        return

    run_benchmark(args)


if __name__ == "__main__":
    main()
