"""NumPy numerical computing benchmark suite."""

import logging
import time

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite

log = logging.getLogger("benchmark")


class NumPySuite(BenchmarkSuite):
    """Benchmarks NumPy matmul, sorting, and vectorized math ops."""

    @property
    def name(self) -> str:
        return "NumPy"

    @property
    def category(self) -> str:
        return "data_science"

    @property
    def description(self) -> str:
        return "NumPy numerical computing benchmark"

    def is_available(self) -> bool:
        try:
            import numpy  # noqa: F401
            return True
        except ImportError:
            return False

    def run(self, config) -> BenchmarkResult:
        import numpy as np

        t_start = time.perf_counter()
        metrics = {}

        SIZE = config.get_param("numpy", "matrix_size", 2048)

        log.info(f"  NumPy: Matrix multiplication ({SIZE}x{SIZE})...")
        A = np.random.randn(SIZE, SIZE).astype(np.float64)
        B = np.random.randn(SIZE, SIZE).astype(np.float64)
        t0 = time.perf_counter()
        _ = np.dot(A, B)
        metrics["matmul_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  NumPy: Matmul done ({metrics['matmul_s']}s)")

        N_SORT = config.get_param("numpy", "n_sort", 10_000_000)
        log.info(f"  NumPy: Sorting {N_SORT:,} elements...")
        arr = np.random.randn(N_SORT)
        t0 = time.perf_counter()
        arr.sort()
        metrics["sort_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  NumPy: Sort done ({metrics['sort_s']}s)")

        N_VEC = config.get_param("numpy", "n_vec", 20_000_000)
        log.info(f"  NumPy: Vector operations ({N_VEC:,} elements)...")
        x = np.random.randn(N_VEC)
        y = np.random.randn(N_VEC)
        t0 = time.perf_counter()
        _ = np.sqrt(np.abs(x)) * np.log1p(np.abs(y)) + np.sin(x) - np.cos(y)
        metrics["vector_ops_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  NumPy: Vector ops done ({metrics['vector_ops_s']}s)")

        elapsed = time.perf_counter() - t_start
        return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
