import json
import datetime
import shutil
from pathlib import Path
import logging

log = logging.getLogger("benchmark")

class HistoryComparator:
    def __init__(self, history_dir):
        self.history_dir = Path(history_dir)
        self.runs_dir = self.history_dir / "previous_runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
    
    def save_run(self, results_path):
        """Archive current results to history."""
        results_path = Path(results_path)
        if not results_path.exists():
            return None
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        dest = self.runs_dir / f"{timestamp}.json"
        shutil.copy2(results_path, dest)
        log.info(f"  History: Saved run to {dest}")
        return dest
    
    def get_previous_run(self):
        """Get the most recent previous run."""
        runs = sorted(self.runs_dir.glob("*.json"), reverse=True)
        if len(runs) < 2:  # Need at least current + previous
            if len(runs) == 1:
                return runs[0]
            return None
        return runs[1]  # Second most recent (most recent is current)
    
    def get_latest_run(self):
        runs = sorted(self.runs_dir.glob("*.json"), reverse=True)
        return runs[0] if runs else None
    
    def compare(self, current_path, previous_path=None):
        """Compare current run with previous. Returns comparison dict."""
        if previous_path is None:
            previous_path = self.get_previous_run()
        if previous_path is None:
            return None
        
        try:
            with open(current_path, encoding="utf-8") as f:
                current = json.load(f)
            with open(previous_path, encoding="utf-8") as f:
                previous = json.load(f)
        except Exception as e:
            log.warning(f"  History: Could not load runs for comparison: {e}")
            return None
        
        comparison = {
            "previous_timestamp": previous.get("_meta", {}).get("timestamp", "unknown"),
            "current_timestamp": current.get("_meta", {}).get("timestamp", "unknown"),
            "score_change": None,
            "category_changes": {},
            "metric_changes": [],
        }
        
        prev_score = previous.get("_meta", {}).get("overall_score", 0)
        curr_score = current.get("_meta", {}).get("overall_score", 0)
        if prev_score is not None and curr_score is not None:
            comparison["score_change"] = round(curr_score - prev_score, 1)
        
        prev_cats = previous.get("_meta", {}).get("category_scores", {})
        curr_cats = current.get("_meta", {}).get("category_scores", {})
        for cat in set(list(prev_cats.keys()) + list(curr_cats.keys())):
            p = prev_cats.get(cat, 0)
            c = curr_cats.get(cat, 0)
            if p is not None and c is not None:
                comparison["category_changes"][cat] = {
                    "previous": p,
                    "current": c,
                    "change": round(c - p, 1),
                    "pct_change": round((c - p) / p * 100, 1) if p != 0 else None,
                }
        
        # Compare individual metrics
        for suite_name in current:
            if suite_name.startswith("_"):
                continue
            curr_suite = current.get(suite_name, {})
            prev_suite = previous.get(suite_name, {})
            for key, curr_val in curr_suite.items():
                if not isinstance(curr_val, (int, float)):
                    continue
                prev_val = prev_suite.get(key)
                if prev_val is None or not isinstance(prev_val, (int, float)):
                    continue
                if prev_val == 0:
                    continue
                pct_change = round((curr_val - prev_val) / abs(prev_val) * 100, 1)
                if abs(pct_change) >= 5.0:  # Only report significant changes
                    change_type = "regression" if (key.endswith("_s") and pct_change > 0) else "improvement" if (key.endswith("_s") and pct_change < 0) else "change"
                    comparison["metric_changes"].append({
                        "suite": suite_name,
                        "metric": key,
                        "previous": prev_val,
                        "current": curr_val,
                        "pct_change": pct_change,
                        "type": change_type,
                    })
        
        return comparison
    
    def format_comparison(self, comparison):
        if comparison is None:
            return "No previous run found for comparison."
        
        lines = [
            "",
            "=" * 60,
            "  HISTORICAL COMPARISON",
            f"  Previous: {comparison['previous_timestamp']}",
            f"  Current:  {comparison['current_timestamp']}",
            "=" * 60,
        ]
        
        sc = comparison.get("score_change")
        if sc is not None:
            direction = "+" if sc > 0 else "-" if sc < 0 else "~"
            lines.append(f"  Overall Score Change: {direction} {sc:+.1f}")
        
        lines.append("")
        for cat, data in comparison.get("category_changes", {}).items():
            direction = "+" if data["change"] > 0 else "-" if data["change"] < 0 else "~"
            pct = f" ({data['pct_change']:+.1f}%)" if data.get('pct_change') is not None else ""
            lines.append(f"  {cat}: {data['previous']:.1f} -> {data['current']:.1f} {direction}{pct}")
        
        regressions = [m for m in comparison.get("metric_changes", []) if m["type"] == "regression"]
        improvements = [m for m in comparison.get("metric_changes", []) if m["type"] == "improvement"]
        
        if regressions:
            lines.append("")
            lines.append("  REGRESSIONS (>5% slower):")
            for m in sorted(regressions, key=lambda x: x["pct_change"], reverse=True)[:10]:
                lines.append(f"    {m['suite']}/{m['metric']}: {m['previous']:.4f} -> {m['current']:.4f} ({m['pct_change']:+.1f}%)")
        
        if improvements:
            lines.append("")
            lines.append("  IMPROVEMENTS (>5% faster):")
            for m in sorted(improvements, key=lambda x: x["pct_change"])[:10]:
                lines.append(f"    {m['suite']}/{m['metric']}: {m['previous']:.4f} -> {m['current']:.4f} ({m['pct_change']:+.1f}%)")
        
        lines.append("=" * 60)
        return "\n".join(lines)
