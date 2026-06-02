from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import logging

log = logging.getLogger("benchmark")

class XGBoostSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "XGBoost"
    
    @property
    def category(self) -> str:
        return "data_science"
    
    @property
    def description(self) -> str:
        return "XGBoost gradient boosting benchmark"
    
    def is_available(self) -> bool:
        try:
            import xgboost
            import numpy
            import sklearn
            return True
        except ImportError:
            return False
            
    def run(self, config) -> BenchmarkResult:
        if not self.is_available():
            return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error="XGBoost or dependencies not available")
            
        import xgboost as xgb
        import numpy as np
        from sklearn.datasets import make_classification
        from sklearn.model_selection import train_test_split
        
        samples = config.get_param('xgboost', 'xgboost_samples', 50000)
        features = config.get_param('xgboost', 'xgboost_features', 30)
        rounds = config.get_param('xgboost', 'xgboost_rounds', 100)
        
        log.info(f"  Generating dataset: {samples} samples, {features} features...")
        X, y = make_classification(n_samples=samples, n_features=features, n_informative=15, n_redundant=5, random_state=42)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        dtrain = xgb.DMatrix(X_train, label=y_train)
        dtest = xgb.DMatrix(X_test, label=y_test)
        
        params = {
            'max_depth': 6,
            'eta': 0.3,
            'objective': 'binary:logistic',
            'eval_metric': 'logloss',
            'tree_method': 'hist',
        }
        
        log.info(f"  Training model ({rounds} rounds)...")
        t0 = time.perf_counter()
        bst = xgb.train(params, dtrain, num_boost_round=rounds)
        train_time = time.perf_counter() - t0
        
        log.info("  Predicting...")
        t0 = time.perf_counter()
        preds = bst.predict(dtest)
        predict_time = time.perf_counter() - t0
        
        metrics = {
            "samples": samples,
            "features": features,
            "rounds": rounds,
            "train_s": round(train_time, 4),
            "predict_s": round(predict_time, 4),
        }
        
        return self._make_result(BenchmarkStatus.PASS, train_time + predict_time, metrics)
