"""
Plain-text report writer for the Workflow Benchmark.

Produces the exact same output format as the original ``write_report``
function in ``benchmark_runner.py`` (lines 1931-2087).
"""

import datetime
from pathlib import Path
from typing import Any, Dict, List


def write_text_report(
    results: dict,
    category_scores: Dict[str, float],
    overall_score: float,
    total_elapsed: float,
    output_path: str,
) -> None:
    """Generate and write a plain-text benchmark report.

    The output mirrors the original format exactly so existing parsers
    and CI pipelines continue to work without changes.
    """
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

    def s(d: dict, k: str, default: str = "N/A") -> str:
        return str(d.get(k, default))

    def status(d: dict) -> str:
        override = d.get("status_override")
        if override:
            return str(override)
        return str(d.get("status", "N/A"))

    def section(title: str, rows: List[str]) -> List[str]:
        return [title, *rows, ""]

    lines: List[str] = [
        "=" * 60,
        "  WORKFLOW BENCHMARK REPORT",
        f"  Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60,
        "",
        "CATEGORY SCORES",
        f"  DATA SCIENCE SCORE : {category_scores.get('DATA SCIENCE SCORE', 0.0)} / 100",
        f"  DEVELOPER SCORE    : {category_scores.get('DEVELOPER SCORE', 0.0)} / 100",
        f"  MULTITASK SCORE    : {category_scores.get('MULTITASK SCORE', 0.0)} / 100",
        f"  STORAGE SCORE      : {category_scores.get('STORAGE SCORE', 0.0)} / 100",
    ]

    # Include any new categories
    for cat_name, cat_score in category_scores.items():
        if cat_name not in (
            "DATA SCIENCE SCORE",
            "DEVELOPER SCORE",
            "MULTITASK SCORE",
            "STORAGE SCORE",
        ):
            label = f"  {cat_name:<21s}"
            lines.append(f"{label}: {cat_score} / 100")

    lines += [
        f"  OVERALL SCORE      : {overall_score} / 100",
        "",
    ]

    lines += section(
        "SYSTEM",
        [
            f"  CPU         : {s(sys_d, 'cpu')}",
            f"  Cores       : {s(sys_d, 'physical_cores')} physical / {s(sys_d, 'logical_cores')} logical",
            f"  RAM Total   : {s(sys_d, 'ram_total')}",
            f"  RAM Avail   : {s(sys_d, 'ram_available')}",
            f"  Windows     : {s(sys_d, 'windows_release')} ({s(sys_d, 'windows_version')})",
            f"  Power Source: {s(sys_d, 'power_source')}",
            f"  Battery     : {s(sys_d, 'battery_percent', 'N/A')}%",
            f"  Node        : {s(meta.get('machine_summary', {}), 'node_version', 'N/A')}",
            f"  Git         : {s(meta.get('machine_summary', {}), 'git_version', 'N/A')}",
        ],
    )

    lines += section(
        "DISK",
        [
            f"  Seq Write   : {s(disk_d, 'seq_write')} ({s(disk_d, 'seq_write_s')}s)",
            f"  Seq Read    : {s(disk_d, 'seq_read')} ({s(disk_d, 'seq_read_s')}s)",
            f"  Rand Write   : {s(disk_d, 'rand_write')} ({s(disk_d, 'rand_write_s')}s)",
            f"  Rand Read    : {s(disk_d, 'rand_read')} ({s(disk_d, 'rand_read_s')}s)",
            f"  Status      : {status(disk_d)}",
        ],
    )

    lines += section(
        "DATA SCIENCE",
        [
            f"  Pandas Groupby   : {s(pd_d, 'groupby_s')}s   [{status(pd_d)}]",
            f"  Pandas Merge     : {s(pd_d, 'merge_s')}s   [{status(pd_d)}]",
            f"  Pandas Pivot     : {s(pd_d, 'pivot_s')}s   [{status(pd_d)}]",
            f"  Pandas Rolling   : {s(pd_d, 'rolling_s')}s   [{status(pd_d)}]",
            f"  NumPy Matmul     : {s(np_d, 'matmul_s')}s   [{status(np_d)}]",
            f"  NumPy Sort       : {s(np_d, 'sort_s')}s   [{status(np_d)}]",
            f"  NumPy VecOps     : {s(np_d, 'vector_ops_s')}s   [{status(np_d)}]",
            f"  RandomForest     : {s(sk_d, 'random_forest_train_s')}s   [{status(sk_d)}]",
            f"  LogisticReg      : {s(sk_d, 'logistic_regression_train_s')}s   [{status(sk_d)}]",
            f"  SVM              : {s(sk_d, 'svm_train_s')}s   [{status(sk_d)}]",
            f"  XGBoost Train    : {s(xg_d, 'train_s')}s   [{status(xg_d)}]",
            f"  E2E Pipeline     : {s(e2e_d, 'pipeline_runtime_s')}s   [{status(e2e_d)}]",
            f"  E2E RF Train     : {s(e2e_d, 'train_random_forest_s')}s   [{status(e2e_d)}]",
            f"  E2E XGBoost      : {s(e2e_d, 'train_xgboost_s')}s   [{status(e2e_d)}]",
        ],
    )

    lines += section(
        "SOFTWARE DEVELOPMENT",
        [
            f"  SQLite Insert    : {s(sq_d, 'insert_s')}s [{status(sq_d)}]",
            f"  SQLite Query     : {s(sq_d, 'query_s')}s [{status(sq_d)}]",
            f"  JSON Serialize   : {s(js_d, 'serialize_s')}s ({s(js_d, 'serialized_mb')} MB) [{status(js_d)}]",
            f"  JSON Deserialize : {s(js_d, 'deserialize_s')}s [{status(js_d)}]",
            f"  FS Create Files  : {s(fs_d, 'create_files_s')}s [{status(fs_d)}]",
            f"  FS Traversal     : {s(fs_d, 'traversal_s')}s [{status(fs_d)}]",
            f"  FS Hashing       : {s(fs_d, 'hash_s')}s [{status(fs_d)}]",
            f"  FS Delete        : {s(fs_d, 'delete_s')}s [{status(fs_d)}]",
            f"  Next.js Install  : {s(next_d, 'install_s')}s [{status(next_d)}]",
            f"  Next.js Build    : {s(next_d, 'cold_build_s')}s cold / {s(next_d, 'warm_build_s')}s warm [{status(next_d)}]",
            f"  Git Add          : {s(git_d, 'add_s')}s [{status(git_d)}]",
            f"  Git Commit       : {s(git_d, 'commit_s')}s [{status(git_d)}]",
            f"  Git Checkout     : {s(git_d, 'checkout_s')}s [{status(git_d)}]",
            f"  Python Env Create: {s(py_d, 'env_create_s')}s [{status(py_d)}]",
            f"  Python Env Inst. : {s(py_d, 'install_s')}s [{status(py_d)}]",
            f"  Python Env Import: {s(py_d, 'import_s')}s [{status(py_d)}]",
        ],
    )

    lines += section(
        "STORAGE",
        [
            f"  Compression Gen  : {s(zip_d, 'data_generated_s')}s [{status(zip_d)}]",
            f"  Compression Zip  : {s(zip_d, 'compression_s')}s [{status(zip_d)}]",
            f"  Compression Ext  : {s(zip_d, 'extraction_s')}s [{status(zip_d)}]",
            f"  Compression Ratio: {s(zip_d, 'compression_ratio')} ({s(zip_d, 'compression_ratio_pct')}%)",
        ],
    )

    lines += section(
        "CONCURRENT WORKLOAD",
        [
            f"  Runtime          : {s(mt_d, 'runtime_s')}s   [{status(mt_d)}]",
            f"  Avg CPU          : {s(mt_d, 'avg_cpu_pct')}%",
            f"  Peak CPU         : {s(mt_d, 'peak_cpu_pct')}%",
            f"  Avg RAM          : {s(mt_d, 'avg_ram_pct')}%",
            f"  Peak RAM         : {s(mt_d, 'peak_ram_pct')}%",
        ],
    )

    lines += section(
        "BATTERY SNAPSHOT",
        [
            f"  Percent          : {s(bat_d, 'percent', 'N/A')}%",
            f"  Charging         : {s(bat_d, 'charging', 'N/A')}",
            f"  Est. Remaining   : {s(bat_d, 'estimated_remaining_min', 'N/A')} min",
            f"  Stress Duration  : {s(bat_d, 'stress_duration_s', 'N/A')}s",
            f"  Battery Drop     : {s(bat_d, 'battery_drop_pct', 'N/A')}%",
            f"  Drain per Hour   : {s(bat_d, 'estimated_drain_per_hour_pct', 'N/A')}%",
        ],
    )

    lines += [
        "=" * 60,
        f"  TOTAL BENCHMARK TIME : {total_elapsed:.1f}s",
        f"  OVERALL SCORE        : {overall_score} / 100",
        "=" * 60,
    ]

    report = "\n".join(lines)
    Path(output_path).write_text(report, encoding="utf-8")
