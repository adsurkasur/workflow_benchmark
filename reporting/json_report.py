"""
JSON report writer for the Workflow Benchmark.

Builds a ``_meta`` block with scoring, machine summary and provenance
information and serialises the full results dict to a JSON file.
"""

import json
import sys
import shutil
import platform
import datetime
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

BENCHMARK_VERSION = "3.0.0"


def _probe_version(command: str, args: Optional[list] = None) -> Optional[str]:
    """Return the version string of a CLI tool, or None if unavailable."""
    executable = shutil.which(command)
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, *(args or ["--version"])],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            output = (result.stdout or result.stderr).strip()
            return output or None
    except Exception:
        return None
    return None


def build_machine_summary(system_results: Dict[str, Any]) -> Dict[str, Any]:
    """Build a machine-description dict from System suite results."""
    return {
        "cpu": system_results.get("cpu"),
        "logical_cores": system_results.get("logical_cores"),
        "physical_cores": system_results.get("physical_cores"),
        "ram_total": system_results.get("ram_total"),
        "ram_available": system_results.get("ram_available"),
        "windows_release": system_results.get("windows_release"),
        "windows_version": system_results.get("windows_version"),
        "battery_percent": system_results.get("battery_percent"),
        "battery_charging": system_results.get("battery_charging"),
        "power_source": system_results.get("power_source"),
        "power_plan": system_results.get("power_plan"),
        "python_version": sys.version,
        "platform": platform.platform(),
        "node_version": _probe_version("node"),
        "npm_version": _probe_version("npm"),
        "git_version": _probe_version("git"),
    }


def write_json_report(
    results: dict,
    category_scores: Dict[str, float],
    overall_score: float,
    total_elapsed: float,
    output_path: str,
) -> None:
    """Write the full JSON benchmark report to *output_path*.

    Adds a ``_meta`` key to *results* in-place before serialisation.
    """
    results["_meta"] = {
        "total_elapsed_s": round(total_elapsed, 2),
        "benchmark_version": BENCHMARK_VERSION,
        "overall_score": overall_score,
        "category_scores": category_scores,
        "machine_summary": build_machine_summary(results.get("System", {})),
        "timestamp": datetime.datetime.now().isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)
