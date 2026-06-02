"""End-to-end machine learning pipeline benchmark suite."""

import json
import logging
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Dict

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite

log = logging.getLogger("benchmark")


class E2EMLSuite(BenchmarkSuite):
    """Full ML pipeline: dataset gen → CSV I/O → feature eng → train → save → inference."""

    @property
    def name(self) -> str:
        return "End-to-End ML"

    @property
    def category(self) -> str:
        return "data_science"

    @property
    def description(self) -> str:
        return "End-to-end ML pipeline covering data generation through inference"

    def is_available(self) -> bool:
        try:
            import pandas  # noqa: F401
            import numpy  # noqa: F401
            import sklearn  # noqa: F401
            import joblib  # noqa: F401
            import xgboost  # noqa: F401
            return True
        except ImportError:
            return False

    def run(self, config) -> BenchmarkResult:
        t0_total = time.perf_counter()

        import pandas as pd
        import numpy as np
        import joblib
        from sklearn.datasets import make_regression
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.metrics import mean_squared_error, r2_score
        from sklearn.model_selection import train_test_split

        try:
            import xgboost as xgb
        except ImportError as exc:
            return self._make_result(
                BenchmarkStatus.SKIPPED, 0.0,
                error="xgboost not installed",
            )

        # Config-aware sample count: quick=40000, full=80000
        n_samples = config.get_param("e2e_ml", "e2e_ml_samples", 80_000)
        if config.mode == "quick":
            n_samples = config.get_param("e2e_ml", "e2e_ml_samples", 40_000)

        tmp = Path(tempfile.gettempdir()) / f"wfb_e2e_ml_{uuid.uuid4().hex}"
        tmp.mkdir(parents=True, exist_ok=True)

        csv_path = tmp / "dataset.csv"
        rf_path = tmp / "random_forest.joblib"
        xgb_path = tmp / "xgboost.joblib"
        report_path = tmp / "pipeline_report.txt"

        stage_timings: Dict[str, float] = {}

        try:
            log.info("  E2E ML: Generating dataset...")
            t0 = time.perf_counter()
            X, y = make_regression(n_samples=n_samples, n_features=24, noise=0.25, random_state=42)
            raw = pd.DataFrame(X, columns=[f"feature_{i}" for i in range(X.shape[1])])
            raw["target"] = y
            stage_timings["generate_dataset_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Saving CSV...")
            t0 = time.perf_counter()
            raw.to_csv(csv_path, index=False)
            stage_timings["save_csv_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Loading CSV...")
            t0 = time.perf_counter()
            loaded = pd.read_csv(csv_path)
            stage_timings["load_csv_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Feature engineering...")
            t0 = time.perf_counter()
            engineered = loaded.copy()
            feature_cols = [column for column in engineered.columns if column.startswith("feature_")]
            engineered["feature_sum"] = engineered[feature_cols].sum(axis=1)
            engineered["feature_mean"] = engineered[feature_cols].mean(axis=1)
            engineered["feature_abs_mean"] = engineered[feature_cols].abs().mean(axis=1)
            engineered["interaction_01"] = engineered["feature_0"] * engineered["feature_1"]
            engineered["interaction_23"] = engineered["feature_2"] * engineered["feature_3"]
            engineered["feature_ratio"] = engineered["feature_4"] / (engineered["feature_5"].abs() + 1.0)
            engineered["target_log"] = np.log1p(np.abs(engineered["target"]))
            stage_timings["feature_engineering_s"] = round(time.perf_counter() - t0, 4)

            target = engineered.pop("target")
            engineered = engineered.fillna(0.0)
            train_frame, test_frame, train_target, test_target = train_test_split(
                engineered,
                target,
                test_size=0.2,
                random_state=42,
            )

            rf_features = train_frame.columns.tolist()
            x_train = train_frame[rf_features]
            x_test = test_frame[rf_features]

            log.info("  E2E ML: Training RandomForest with progress logging...")
            t0 = time.perf_counter()
            rf_model = RandomForestRegressor(
                n_estimators=25,
                warm_start=True,
                n_jobs=-1,
                random_state=42,
            )
            for trees in (25, 50, 75, 100):
                rf_model.set_params(n_estimators=trees)
                rf_model.fit(x_train, train_target)
                log.info(f"  [E2E ML] RandomForest progress: {trees}%")
            stage_timings["train_random_forest_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Training XGBoost with progress logging...")
            t0 = time.perf_counter()
            xgb_model = xgb.XGBRegressor(
                n_estimators=30,
                max_depth=6,
                learning_rate=0.08,
                subsample=0.9,
                colsample_bytree=0.85,
                tree_method="hist",
                n_jobs=-1,
                random_state=42,
            )
            booster = None
            for rounds in (30, 60, 90, 120):
                xgb_model.set_params(n_estimators=rounds)
                xgb_model.fit(x_train, train_target, xgb_model=booster, verbose=False)
                booster = xgb_model.get_booster()
                log.info(f"  [E2E ML] XGBoost progress: {rounds}%")
            stage_timings["train_xgboost_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Saving models...")
            t0 = time.perf_counter()
            joblib.dump(rf_model, rf_path)
            joblib.dump(xgb_model, xgb_path)
            stage_timings["save_models_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Reloading models...")
            t0 = time.perf_counter()
            loaded_rf = joblib.load(rf_path)
            loaded_xgb = joblib.load(xgb_path)
            stage_timings["reload_models_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Running inference...")
            t0 = time.perf_counter()
            rf_predictions = loaded_rf.predict(x_test)
            xgb_predictions = loaded_xgb.predict(x_test)
            blended_predictions = (rf_predictions + xgb_predictions) / 2.0
            rmse = round(mean_squared_error(test_target, blended_predictions, squared=False), 4)
            r2 = round(r2_score(test_target, blended_predictions), 4)
            stage_timings["inference_s"] = round(time.perf_counter() - t0, 4)

            log.info("  E2E ML: Generating report...")
            t0 = time.perf_counter()
            report_lines = [
                "Workflow Benchmark End-to-End ML Report",
                f"Rows: {len(engineered):,}",
                f"Engineered features: {len(rf_features)}",
                f"RMSE: {rmse}",
                f"R2: {r2}",
                "Stage timings:",
            ]
            for stage_name, value in stage_timings.items():
                report_lines.append(f"  {stage_name}: {value}s")
            report_path.write_text("\n".join(report_lines), encoding="utf-8")
            stage_timings["generate_report_s"] = round(time.perf_counter() - t0, 4)

            total_elapsed = round(time.perf_counter() - t0_total, 4)
            stage_timings["pipeline_runtime_s"] = total_elapsed

            metrics = {
                **stage_timings,
                "rows": len(engineered),
                "engineered_features": len(rf_features),
                "rf_rmse": rmse,
                "rf_r2": r2,
                "report_path": str(report_path),
                "csv_path": str(csv_path),
            }

            return self._make_result(BenchmarkStatus.PASS, total_elapsed, metrics)
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0_total, 4)
            return self._make_result(BenchmarkStatus.FAIL, elapsed, error=str(exc))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
