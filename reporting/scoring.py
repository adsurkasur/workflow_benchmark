"""
Scoring module for the Workflow Benchmark.

Extracts and extends the scoring logic from benchmark_runner.py.
Scoring functions are defined locally (mirroring core.metrics) so this
module is fully self-contained.

Key change from original: failed suites contribute 0 to the category
score instead of being silently excluded.  Skipped suites are excluded
from the weighted average entirely.
"""

from typing import Any, Dict, Optional, List, Tuple, Callable


# ── scoring primitives ────────────────────────────────────────────────

def score_linear_lower_is_better(value: Any, fast: float, slow: float) -> Optional[float]:
    """Score where lower values are better.  Returns 100 at *fast*, 0 at *slow*."""
    try:
        numeric_value = float(value)
    except Exception:
        return None
    if slow <= fast:
        return None
    if numeric_value <= fast:
        return 100.0
    if numeric_value >= slow:
        return 0.0
    return round(100.0 * (slow - numeric_value) / (slow - fast), 2)


def score_linear_higher_is_better(value: Any, low: float, high: float) -> Optional[float]:
    """Score where higher values are better.  Returns 0 at *low*, 100 at *high*."""
    try:
        numeric_value = float(value)
    except Exception:
        return None
    if high <= low:
        return None
    if numeric_value <= low:
        return 0.0
    if numeric_value >= high:
        return 100.0
    return round(100.0 * (numeric_value - low) / (high - low), 2)


def score_target_window(value: Any, target: float, tolerance: float) -> Optional[float]:
    """Score that peaks at *target* and falls to 0 at ±*tolerance*."""
    try:
        numeric_value = float(value)
    except Exception:
        return None
    if tolerance <= 0:
        return None
    distance = abs(numeric_value - target)
    if distance >= tolerance:
        return 0.0
    return round(100.0 * (1.0 - distance / tolerance), 2)


def weighted_average_metric_score(
    metrics: List[Tuple[Any, float]],
    scorer: Callable[[Any], Optional[float]],
) -> float:
    """Compute a weighted average of scored metrics, ignoring ``None`` scores."""
    score_total = 0.0
    weight_total = 0.0
    for metric_value, weight in metrics:
        score = scorer(metric_value)
        if score is None:
            continue
        score_total += score * weight
        weight_total += weight
    if weight_total == 0:
        return 0.0
    return round(score_total / weight_total, 1)


# ── status-aware metric helper ────────────────────────────────────────

def _get_metric(results: dict, suite_name: str, key: str) -> Any:
    """Return a metric value that respects suite status.

    * FAIL   → returns ``0.0`` so the metric penalises the category score.
    * SKIPPED → returns ``None`` so the metric is excluded from averages.
    * Otherwise → returns the raw value from results.
    """
    suite_data = results.get(suite_name, {})
    status = suite_data.get("status", "N/A")
    if status == "FAIL":
        return 0.0  # Failed suites penalize the score
    if status == "SKIPPED":
        return None  # Skipped suites excluded from average
    return suite_data.get(key)


# ── category score computation ────────────────────────────────────────

def compute_category_scores(results: dict) -> Dict[str, float]:
    """Compute per-category scores from benchmark *results*.

    Preserves the exact category structure, weights, and scoring bands
    from the original ``benchmark_runner.py`` (lines 1850-1925) while
    adding status-awareness via :func:`_get_metric`.

    New categories (CPU, MEMORY, AI, BROWSER) are appended for suites
    that may be added in the future.
    """

    def get(suite: str, key: str) -> Any:
        return _get_metric(results, suite, key)

    # ── DATA SCIENCE SCORE ────────────────────────────────────────
    data_science = weighted_average_metric_score(
        [
            (get("Pandas", "groupby_s"), 2.0),
            (get("Pandas", "merge_s"), 1.0),
            (get("NumPy", "matmul_s"), 2.0),
            (get("NumPy", "sort_s"), 1.0),
            (get("NumPy", "vector_ops_s"), 1.5),
            (get("Sklearn", "random_forest_train_s"), 3.0),
            (get("Sklearn", "logistic_regression_train_s"), 2.0),
            (get("Sklearn", "svm_train_s"), 1.5),
            (get("XGBoost", "train_s"), 2.0),
            (get("End-to-End ML", "pipeline_runtime_s"), 2.0),
            (get("End-to-End ML", "train_random_forest_s"), 1.5),
            (get("End-to-End ML", "train_xgboost_s"), 1.5),
        ],
        lambda value: score_linear_lower_is_better(value, 0.5, 600.0),
    )

    # ── DEVELOPER SCORE ───────────────────────────────────────────
    developer = weighted_average_metric_score(
        [
            (get("SQLite", "insert_s"), 2.0),
            (get("SQLite", "query_s"), 1.0),
            (get("JSON", "serialize_s"), 1.0),
            (get("JSON", "deserialize_s"), 1.0),
            (get("Filesystem", "create_files_s"), 1.0),
            (get("Filesystem", "hash_s"), 1.0),
            (get("Filesystem", "delete_s"), 1.0),
            (get("Git", "init_s"), 1.0),
            (get("Git", "create_files_s"), 1.5),
            (get("Git", "add_s"), 1.0),
            (get("Git", "commit_s"), 1.5),
            (get("Git", "checkout_s"), 1.0),
            (get("Git", "status_s"), 0.5),
            (get("Next.js", "install_s"), 2.0),
            (get("Next.js", "cold_build_s"), 2.0),
            (get("Next.js", "warm_build_s"), 1.0),
            (get("Python Environment", "env_create_s"), 1.0),
            (get("Python Environment", "install_s"), 2.0),
            (get("Python Environment", "import_s"), 1.0),
        ],
        lambda value: score_linear_lower_is_better(value, 0.05, 900.0),
    )

    # ── MULTITASK SCORE ───────────────────────────────────────────
    multitask = weighted_average_metric_score(
        [
            (get("Multitask", "avg_cpu_pct"), 2.0),
            (get("Multitask", "peak_cpu_pct"), 2.0),
            (get("Multitask", "avg_ram_pct"), 1.0),
            (get("Multitask", "peak_ram_pct"), 1.0),
            (get("Multitask", "runtime_s"), 1.0),
        ],
        lambda value: (
            score_linear_higher_is_better(value, 10.0, 85.0)
            if value is not None
            and isinstance(value, (int, float))
            and float(value) <= 100.0
            else score_target_window(value, 60.0, 20.0)
        ),
    )

    # ── STORAGE SCORE ─────────────────────────────────────────────
    storage = weighted_average_metric_score(
        [
            (get("Disk", "seq_write_s"), 2.0),
            (get("Disk", "seq_read_s"), 2.0),
            (get("Disk", "rand_write_s"), 1.5),
            (get("Disk", "rand_read_s"), 1.5),
            (get("Compression", "compression_s"), 1.5),
            (get("Compression", "extraction_s"), 1.5),
            (get("Compression", "compression_ratio"), 1.0),
            (get("Filesystem", "create_files_s"), 1.0),
            (get("Filesystem", "hash_s"), 1.0),
            (get("Filesystem", "delete_s"), 1.0),
        ],
        lambda value: (
            score_linear_lower_is_better(value, 0.2, 600.0)
            if value is None or float(value) > 1.5
            else score_linear_lower_is_better(value, 0.25, 1.0)
        ),
    )

    scores: Dict[str, float] = {
        "DATA SCIENCE SCORE": data_science,
        "DEVELOPER SCORE": developer,
        "MULTITASK SCORE": multitask,
        "STORAGE SCORE": storage,
    }

    # ── NEW CATEGORIES (for future suites) ────────────────────────

    # CPU SCORE — single-thread & multi-thread iterations (higher is better)
    cpu_metrics = [
        (get("CPU", "single_thread"), 2.0),
        (get("CPU", "multi_thread"), 2.0),
    ]
    if any(m[0] is not None for m in cpu_metrics):
        scores["CPU SCORE"] = weighted_average_metric_score(
            cpu_metrics,
            lambda value: score_linear_higher_is_better(value, 1000.0, 100000.0),
        )

    # MEMORY SCORE — bandwidth (higher is better)
    mem_metrics = [
        (get("Memory", "bandwidth"), 2.0),
    ]
    if any(m[0] is not None for m in mem_metrics):
        scores["MEMORY SCORE"] = weighted_average_metric_score(
            mem_metrics,
            lambda value: score_linear_higher_is_better(value, 1000.0, 50000.0),
        )

    # AI SCORE — tokens/sec (higher is better)
    ai_metrics = [
        (get("AI", "tokens_per_sec"), 2.0),
    ]
    if any(m[0] is not None for m in ai_metrics):
        scores["AI SCORE"] = weighted_average_metric_score(
            ai_metrics,
            lambda value: score_linear_higher_is_better(value, 1.0, 200.0),
        )

    # BROWSER SCORE — page load (lower is better)
    browser_metrics = [
        (get("Browser", "page_load_s"), 2.0),
    ]
    if any(m[0] is not None for m in browser_metrics):
        scores["BROWSER SCORE"] = weighted_average_metric_score(
            browser_metrics,
            lambda value: score_linear_lower_is_better(value, 0.3, 10.0),
        )

    return scores


# ── overall score ─────────────────────────────────────────────────────

def compute_overall_score(
    category_scores: Dict[str, float],
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """Compute an overall benchmark score from category scores.

    If *weights* is provided, each category is weighted accordingly;
    otherwise a simple average is used.
    """
    if not category_scores:
        return 0.0
    if weights:
        total_weight = 0.0
        weighted_sum = 0.0
        for cat, score in category_scores.items():
            w = weights.get(cat, 1.0)
            weighted_sum += score * w
            total_weight += w
        return round(weighted_sum / total_weight, 1) if total_weight > 0 else 0.0
    return round(sum(category_scores.values()) / len(category_scores), 1)
