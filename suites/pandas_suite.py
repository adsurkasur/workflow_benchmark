"""Pandas DataFrame operations benchmark suite."""

import logging
import time

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite

log = logging.getLogger("benchmark")


class PandasSuite(BenchmarkSuite):
    """Benchmarks core Pandas operations: groupby, merge, pivot, rolling."""

    @property
    def name(self) -> str:
        return "Pandas"

    @property
    def category(self) -> str:
        return "data_science"

    @property
    def description(self) -> str:
        return "Pandas DataFrame operations benchmark"

    def is_available(self) -> bool:
        try:
            import pandas  # noqa: F401
            import numpy   # noqa: F401
            return True
        except ImportError:
            return False

    def run(self, config) -> BenchmarkResult:
        import numpy as np
        import pandas as pd

        t_start = time.perf_counter()

        N = config.get_param("pandas", "pandas_rows", 2_000_000)
        log.info(f"  Pandas: Generating {N:,} row DataFrame...")
        df = pd.DataFrame({
            "group":  np.random.randint(0, 500, size=N),
            "value1": np.random.randn(N),
            "value2": np.random.randn(N),
            "value3": np.random.rand(N),
            "key":    np.random.randint(0, 100, size=N),
        })
        metrics = {}

        log.info("  Pandas: Groupby aggregation...")
        t0 = time.perf_counter()
        _ = df.groupby("group").agg({"value1": "mean", "value2": "sum", "value3": "std"})
        metrics["groupby_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  Pandas: Groupby done ({metrics['groupby_s']}s)")

        log.info("  Pandas: Merge operation...")
        df2 = pd.DataFrame({
            "key":   np.arange(100),
            "label": [f"label_{i}" for i in range(100)],
        })
        t0 = time.perf_counter()
        _ = df.merge(df2, on="key", how="left")
        metrics["merge_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  Pandas: Merge done ({metrics['merge_s']}s)")

        log.info("  Pandas: Pivot table...")
        sample = df.sample(200_000).copy()
        sample["group2"] = np.random.randint(0, 10, size=len(sample))
        t0 = time.perf_counter()
        _ = sample.pivot_table(index="group", columns="group2", values="value1", aggfunc="mean")
        metrics["pivot_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  Pandas: Pivot done ({metrics['pivot_s']}s)")

        log.info("  Pandas: Rolling window...")
        ts_df = pd.DataFrame({"val": np.random.randn(500_000)})
        t0 = time.perf_counter()
        _ = ts_df["val"].rolling(window=50).mean()
        metrics["rolling_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  Pandas: Rolling done ({metrics['rolling_s']}s)")

        elapsed = time.perf_counter() - t_start
        return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
