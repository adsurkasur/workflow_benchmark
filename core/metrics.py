"""Scoring / metrics functions for benchmark results.

Two families of scorers are provided:

1. **Simple scorers** (``score_lower_is_better``, ``score_higher_is_better``,
   ``score_target``, ``mean_score``) — return values rounded to 1 decimal.

2. **Linear scorers** (``score_linear_lower_is_better``,
   ``score_linear_higher_is_better``, ``score_target_window``,
   ``weighted_average_metric_score``) — return values rounded to 2 decimals
   and include additional guard-rails.
"""

from typing import Any, Callable, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# Family 1 – simple scorers
# ---------------------------------------------------------------------------

def score_lower_is_better(value, fast: float, slow: float) -> Optional[float]:
    """Score where *lower* measured values are better.

    Returns 100 when ``value <= fast`` and 0 when ``value >= slow``.
    """
    if value is None:
        return None
    try:
        value = float(value)
        if slow == fast:
            return 100.0
        score = 100.0 * (slow - value) / (slow - fast)
        return round(max(0.0, min(100.0, score)), 1)
    except Exception:
        return None


def score_higher_is_better(value, low: float, high: float) -> Optional[float]:
    """Score where *higher* measured values are better.

    Returns 100 when ``value >= high`` and 0 when ``value <= low``.
    """
    if value is None:
        return None
    try:
        value = float(value)
        if high == low:
            return 100.0
        score = 100.0 * (value - low) / (high - low)
        return round(max(0.0, min(100.0, score)), 1)
    except Exception:
        return None


def score_target(value, target: float, tolerance: float) -> Optional[float]:
    """Score based on distance from a *target* value within a *tolerance*."""
    if value is None:
        return None
    try:
        value = float(value)
        if tolerance <= 0:
            return 100.0 if value == target else 0.0
        distance = abs(value - target)
        score = 100.0 * max(0.0, 1.0 - (distance / tolerance))
        return round(max(0.0, min(100.0, score)), 1)
    except Exception:
        return None


def mean_score(values) -> float:
    """Return the arithmetic mean of non-*None* values, or 0."""
    filtered = [value for value in values if value is not None]
    return round(sum(filtered) / len(filtered), 1) if filtered else 0.0


# ---------------------------------------------------------------------------
# Family 2 – linear scorers with stricter validation
# ---------------------------------------------------------------------------

def score_linear_lower_is_better(value, fast: float, slow: float) -> Optional[float]:
    """Linear score where lower is better; returns *None* on bad input."""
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


def score_linear_higher_is_better(value, low: float, high: float) -> Optional[float]:
    """Linear score where higher is better; returns *None* on bad input."""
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


def score_target_window(value, target: float, tolerance: float) -> Optional[float]:
    """Score based on distance from *target* within a *tolerance* window."""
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
    metrics: Sequence[Tuple[Any, float]],
    scorer: Callable[[Any], Optional[float]],
) -> float:
    """Compute a weighted average score over *(metric_value, weight)* pairs.

    Pairs whose scorer returns *None* are skipped.
    """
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
