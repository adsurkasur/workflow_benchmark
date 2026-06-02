"""Scikit-learn machine learning benchmark suite."""

import logging
import time

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite

log = logging.getLogger("benchmark")


class SklearnSuite(BenchmarkSuite):
    """Benchmarks RandomForest, LogisticRegression, and SVM training."""

    @property
    def name(self) -> str:
        return "Sklearn"

    @property
    def category(self) -> str:
        return "data_science"

    @property
    def description(self) -> str:
        return "Scikit-learn machine learning benchmark"

    def is_available(self) -> bool:
        try:
            import sklearn  # noqa: F401
            return True
        except ImportError:
            return False

    def run(self, config) -> BenchmarkResult:
        import numpy as np
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC
        from sklearn.datasets import make_classification, make_regression
        from sklearn.preprocessing import StandardScaler

        t_start = time.perf_counter()
        metrics = {}

        log.info("  sklearn: Generating regression dataset...")
        X_reg, y_reg = make_regression(n_samples=50_000, n_features=20, noise=0.1, random_state=42)

        log.info("  sklearn: Training RandomForestRegressor (50k samples, 20 features, 100 trees)...")
        t0 = time.perf_counter()
        rf = RandomForestRegressor(n_estimators=100, n_jobs=-1, random_state=42)
        rf.fit(X_reg, y_reg)
        metrics["random_forest_train_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  sklearn: RandomForest done ({metrics['random_forest_train_s']}s)")

        log.info("  sklearn: Generating classification dataset...")
        X_cls, y_cls = make_classification(
            n_samples=50_000, n_features=20, n_informative=10,
            n_classes=2, random_state=42
        )
        scaler = StandardScaler()
        X_cls_scaled = scaler.fit_transform(X_cls)

        log.info("  sklearn: Training LogisticRegression...")
        t0 = time.perf_counter()
        lr = LogisticRegression(max_iter=500, solver="saga", n_jobs=-1, random_state=42)
        lr.fit(X_cls_scaled, y_cls)
        metrics["logistic_regression_train_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  sklearn: LogisticRegression done ({metrics['logistic_regression_train_s']}s)")

        log.info("  sklearn: Training SVM (10k sample subset)...")
        X_svm = X_cls_scaled[:10_000]
        y_svm = y_cls[:10_000]
        t0 = time.perf_counter()
        svm = SVC(kernel="rbf", C=1.0, random_state=42)
        svm.fit(X_svm, y_svm)
        metrics["svm_train_s"] = round(time.perf_counter() - t0, 4)
        log.info(f"  sklearn: SVM done ({metrics['svm_train_s']}s)")

        elapsed = time.perf_counter() - t_start
        return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
