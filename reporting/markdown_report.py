"""
Markdown report writer for the Workflow Benchmark.

Produces a rich Markdown document with tables, progress bars, and
structured sections suitable for rendering in GitHub, VS Code, etc.
"""

import datetime
from pathlib import Path
from typing import Any, Dict, List


# ── helpers ───────────────────────────────────────────────────────────

def _progress_bar(score: float, width: int = 10) -> str:
    """Return a text-based progress bar like ``████████░░ 80/100``."""
    filled = round(score / 100.0 * width)
    empty = width - filled
    bar = "█" * filled + "░" * empty
    return f"{bar} {score:.1f}/100"


def _status_emoji(d: dict) -> str:
    """Map suite status to a compact emoji."""
    override = d.get("status_override")
    st = str(override) if override else str(d.get("status", "N/A"))
    return {"PASS": "✅", "FAIL": "❌", "SKIPPED": "⏭️"}.get(st, "❓")


def _s(d: dict, key: str, default: str = "N/A") -> str:
    return str(d.get(key, default))


# ── main writer ───────────────────────────────────────────────────────

def write_markdown_report(
    results: dict,
    category_scores: Dict[str, float],
    overall_score: float,
    total_elapsed: float,
    output_path: str,
) -> None:
    """Generate and write a Markdown benchmark report to *output_path*."""

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sys_d = results.get("System", {})
    disk_d = results.get("Disk", {})
    pd_d = results.get("Pandas", {})
    np_d = results.get("NumPy", {})
    sk_d = results.get("Sklearn", {})
    xg_d = results.get("XGBoost", {})
    sq_d = results.get("SQLite", {})
    js_d = results.get("JSON", {})
    fs_d = results.get("Filesystem", {})
    mt_d = results.get("Multitask", {})
    bat_d = results.get("Battery", {})
    next_d = results.get("Next.js", {})
    git_d = results.get("Git", {})
    zip_d = results.get("Compression", {})
    e2e_d = results.get("End-to-End ML", {})
    py_d = results.get("Python Environment", {})
    meta = results.get("_meta", {})

    lines: List[str] = []

    # ── header ────────────────────────────────────────────────────
    lines += [
        "# Workflow Benchmark Report",
        "",
        f"> Generated: **{now}**",
        "",
        "---",
        "",
    ]

    # ── overall score ─────────────────────────────────────────────
    lines += [
        "## Overall Score",
        "",
        f"### {_progress_bar(overall_score, 20)}",
        "",
        f"Total benchmark time: **{total_elapsed:.1f}s**",
        "",
    ]

    # ── category scores ───────────────────────────────────────────
    lines += [
        "## Category Scores",
        "",
        "| Category | Score | Bar |",
        "|----------|------:|-----|",
    ]
    for cat, score in category_scores.items():
        lines.append(f"| {cat} | {score:.1f} | {_progress_bar(score)} |")
    lines.append("")

    # ── system info ───────────────────────────────────────────────
    machine = meta.get("machine_summary", {})
    lines += [
        "## System Information",
        "",
        "| Property | Value |",
        "|----------|-------|",
        f"| CPU | {_s(sys_d, 'cpu')} |",
        f"| Cores | {_s(sys_d, 'physical_cores')} physical / {_s(sys_d, 'logical_cores')} logical |",
        f"| RAM Total | {_s(sys_d, 'ram_total')} |",
        f"| RAM Available | {_s(sys_d, 'ram_available')} |",
        f"| Windows | {_s(sys_d, 'windows_release')} ({_s(sys_d, 'windows_version')}) |",
        f"| Power Source | {_s(sys_d, 'power_source')} |",
        f"| Battery | {_s(sys_d, 'battery_percent', 'N/A')}% |",
        f"| Node.js | {_s(machine, 'node_version', 'N/A')} |",
        f"| Git | {_s(machine, 'git_version', 'N/A')} |",
        f"| Python | {_s(machine, 'python_version', 'N/A')} |",
        "",
    ]

    # ── disk ──────────────────────────────────────────────────────
    lines += [
        "## Disk I/O",
        "",
        "| Metric | Throughput | Time |",
        "|--------|-----------|------|",
        f"| Seq Write | {_s(disk_d, 'seq_write')} | {_s(disk_d, 'seq_write_s')}s |",
        f"| Seq Read | {_s(disk_d, 'seq_read')} | {_s(disk_d, 'seq_read_s')}s |",
        f"| Rand Write | {_s(disk_d, 'rand_write')} | {_s(disk_d, 'rand_write_s')}s |",
        f"| Rand Read | {_s(disk_d, 'rand_read')} | {_s(disk_d, 'rand_read_s')}s |",
        "",
    ]

    # ── data science ──────────────────────────────────────────────
    lines += [
        "## Data Science",
        "",
        "| Suite | Metric | Time | Status |",
        "|-------|--------|------|--------|",
        f"| Pandas | Groupby | {_s(pd_d, 'groupby_s')}s | {_status_emoji(pd_d)} |",
        f"| Pandas | Merge | {_s(pd_d, 'merge_s')}s | {_status_emoji(pd_d)} |",
        f"| Pandas | Pivot | {_s(pd_d, 'pivot_s')}s | {_status_emoji(pd_d)} |",
        f"| Pandas | Rolling | {_s(pd_d, 'rolling_s')}s | {_status_emoji(pd_d)} |",
        f"| NumPy | Matmul | {_s(np_d, 'matmul_s')}s | {_status_emoji(np_d)} |",
        f"| NumPy | Sort | {_s(np_d, 'sort_s')}s | {_status_emoji(np_d)} |",
        f"| NumPy | VecOps | {_s(np_d, 'vector_ops_s')}s | {_status_emoji(np_d)} |",
        f"| Sklearn | RandomForest | {_s(sk_d, 'random_forest_train_s')}s | {_status_emoji(sk_d)} |",
        f"| Sklearn | LogisticReg | {_s(sk_d, 'logistic_regression_train_s')}s | {_status_emoji(sk_d)} |",
        f"| Sklearn | SVM | {_s(sk_d, 'svm_train_s')}s | {_status_emoji(sk_d)} |",
        f"| XGBoost | Train | {_s(xg_d, 'train_s')}s | {_status_emoji(xg_d)} |",
        f"| E2E ML | Pipeline | {_s(e2e_d, 'pipeline_runtime_s')}s | {_status_emoji(e2e_d)} |",
        f"| E2E ML | RF Train | {_s(e2e_d, 'train_random_forest_s')}s | {_status_emoji(e2e_d)} |",
        f"| E2E ML | XGBoost | {_s(e2e_d, 'train_xgboost_s')}s | {_status_emoji(e2e_d)} |",
        "",
    ]

    # ── software development ──────────────────────────────────────
    lines += [
        "## Software Development",
        "",
        "| Suite | Metric | Time | Status |",
        "|-------|--------|------|--------|",
        f"| SQLite | Insert | {_s(sq_d, 'insert_s')}s | {_status_emoji(sq_d)} |",
        f"| SQLite | Query | {_s(sq_d, 'query_s')}s | {_status_emoji(sq_d)} |",
        f"| JSON | Serialize | {_s(js_d, 'serialize_s')}s ({_s(js_d, 'serialized_mb')} MB) | {_status_emoji(js_d)} |",
        f"| JSON | Deserialize | {_s(js_d, 'deserialize_s')}s | {_status_emoji(js_d)} |",
        f"| Filesystem | Create | {_s(fs_d, 'create_files_s')}s | {_status_emoji(fs_d)} |",
        f"| Filesystem | Traversal | {_s(fs_d, 'traversal_s')}s | {_status_emoji(fs_d)} |",
        f"| Filesystem | Hashing | {_s(fs_d, 'hash_s')}s | {_status_emoji(fs_d)} |",
        f"| Filesystem | Delete | {_s(fs_d, 'delete_s')}s | {_status_emoji(fs_d)} |",
        f"| Next.js | Install | {_s(next_d, 'install_s')}s | {_status_emoji(next_d)} |",
        f"| Next.js | Cold Build | {_s(next_d, 'cold_build_s')}s | {_status_emoji(next_d)} |",
        f"| Next.js | Warm Build | {_s(next_d, 'warm_build_s')}s | {_status_emoji(next_d)} |",
        f"| Git | Add | {_s(git_d, 'add_s')}s | {_status_emoji(git_d)} |",
        f"| Git | Commit | {_s(git_d, 'commit_s')}s | {_status_emoji(git_d)} |",
        f"| Git | Checkout | {_s(git_d, 'checkout_s')}s | {_status_emoji(git_d)} |",
        f"| Python Env | Create | {_s(py_d, 'env_create_s')}s | {_status_emoji(py_d)} |",
        f"| Python Env | Install | {_s(py_d, 'install_s')}s | {_status_emoji(py_d)} |",
        f"| Python Env | Import | {_s(py_d, 'import_s')}s | {_status_emoji(py_d)} |",
        "",
    ]

    # ── storage / compression ─────────────────────────────────────
    lines += [
        "## Storage & Compression",
        "",
        "| Metric | Value | Status |",
        "|--------|-------|--------|",
        f"| Data Generation | {_s(zip_d, 'data_generated_s')}s | {_status_emoji(zip_d)} |",
        f"| ZIP Compression | {_s(zip_d, 'compression_s')}s | {_status_emoji(zip_d)} |",
        f"| ZIP Extraction | {_s(zip_d, 'extraction_s')}s | {_status_emoji(zip_d)} |",
        f"| Compression Ratio | {_s(zip_d, 'compression_ratio')} ({_s(zip_d, 'compression_ratio_pct')}%) | — |",
        "",
    ]

    # ── concurrent workload ───────────────────────────────────────
    lines += [
        "## Concurrent Workload",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Runtime | {_s(mt_d, 'runtime_s')}s |",
        f"| Avg CPU | {_s(mt_d, 'avg_cpu_pct')}% |",
        f"| Peak CPU | {_s(mt_d, 'peak_cpu_pct')}% |",
        f"| Avg RAM | {_s(mt_d, 'avg_ram_pct')}% |",
        f"| Peak RAM | {_s(mt_d, 'peak_ram_pct')}% |",
        "",
    ]

    # ── battery ───────────────────────────────────────────────────
    lines += [
        "## Battery Snapshot",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Percent | {_s(bat_d, 'percent', 'N/A')}% |",
        f"| Charging | {_s(bat_d, 'charging', 'N/A')} |",
        f"| Est. Remaining | {_s(bat_d, 'estimated_remaining_min', 'N/A')} min |",
        f"| Stress Duration | {_s(bat_d, 'stress_duration_s', 'N/A')}s |",
        f"| Battery Drop | {_s(bat_d, 'battery_drop_pct', 'N/A')}% |",
        f"| Drain / Hour | {_s(bat_d, 'estimated_drain_per_hour_pct', 'N/A')}% |",
        "",
    ]

    # ── footer ────────────────────────────────────────────────────
    lines += [
        "---",
        "",
        f"**Total Benchmark Time:** {total_elapsed:.1f}s  ",
        f"**Overall Score:** {_progress_bar(overall_score, 20)}",
        "",
    ]

    report = "\n".join(lines)
    Path(output_path).write_text(report, encoding="utf-8")
