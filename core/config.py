"""Benchmark configuration management.

Loads from ``benchmark_config.json`` when present, otherwise falls back to
sensible built-in defaults.  Supports *quick* and *full* run modes.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("benchmark")

# ---------------------------------------------------------------------------
# Default workload parameters per mode
# ---------------------------------------------------------------------------

_DEFAULT_PARAMS: Dict[str, Dict[str, Any]] = {
    "quick": {
        "pandas_rows": 500_000,
        "numpy_matrix_size": 1024,
        "sqlite_rows": 100_000,
        "multitask_duration_s": 30,
        "compression_total_mb": 128,
        "cpu_sustained_s": 10,
        "memory_array_mb": 256,
        "filesystem_num_files": 1000,
        "json_records": 100_000,
        "git_files": 2500,
        "e2e_ml_samples": 40_000,
    },
    "full": {
        "pandas_rows": 2_000_000,
        "numpy_matrix_size": 2048,
        "sqlite_rows": 500_000,
        "multitask_duration_s": 60,
        "compression_total_mb": 512,
        "cpu_sustained_s": 60,
        "memory_array_mb": 1024,
        "filesystem_num_files": 2000,
        "json_records": 200_000,
        "git_files": 5000,
        "e2e_ml_samples": 80_000,
    },
}

_DEFAULT_CATEGORY_WEIGHTS: Dict[str, float] = {
    "cpu": 1.0,
    "memory": 1.0,
    "io": 1.0,
    "data": 1.0,
    "ml": 1.0,
    "toolchain": 1.0,
    "integration": 1.0,
}


class BenchmarkConfig:
    """Central configuration object for a benchmark run.

    Parameters
    ----------
    mode : str
        ``"quick"`` (default) or ``"full"``.
    config_path : Path or str, optional
        Path to a JSON configuration file.  When *None* the class looks for
        ``benchmark_config.json`` in the current directory.
    cli_suites : list of str, optional
        If provided, only these suites will be enabled regardless of the
        config file contents.
    """

    DEFAULT_PARAMS = _DEFAULT_PARAMS

    def __init__(
        self,
        mode: str = "quick",
        config_path: Optional[str] = None,
        cli_suites: Optional[List[str]] = None,
    ):
        self.mode: str = mode if mode in ("quick", "full") else "quick"
        self._raw: Dict[str, Any] = {}
        self._cli_suites = cli_suites

        # Try loading an external config file
        path = Path(config_path) if config_path else Path("benchmark_config.json")
        if path.is_file():
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    self._raw = json.load(fh)
                log.info(f"Loaded config from {path}")
            except Exception as exc:
                log.warning(f"Failed to load config {path}: {exc}")

        # Override mode from file if present and no explicit argument
        if "mode" in self._raw and mode == "quick":
            file_mode = self._raw["mode"]
            if file_mode in ("quick", "full"):
                self.mode = file_mode

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    @property
    def enabled_suites(self) -> Optional[List[str]]:
        """Return the list of explicitly enabled suite names, or *None* if
        all suites should run."""
        if self._cli_suites is not None:
            return self._cli_suites
        return self._raw.get("enabled_suites", None)

    @property
    def workload_params(self) -> Dict[str, Any]:
        """Return the merged workload parameters for the active mode."""
        base = dict(_DEFAULT_PARAMS.get(self.mode, _DEFAULT_PARAMS["quick"]))
        overrides = self._raw.get("workload_params", {}).get(self.mode, {})
        base.update(overrides)
        return base

    def get_param(self, suite_name: str, param_name: str, default: Any = None) -> Any:
        """Look up a mode-specific parameter, checking suite-level overrides
        first, then global workload params, then *default*."""
        # Suite-level override in config file
        suite_overrides = (
            self._raw
            .get("suite_params", {})
            .get(suite_name, {})
            .get(self.mode, {})
        )
        if param_name in suite_overrides:
            return suite_overrides[param_name]

        # Global workload params
        params = self.workload_params
        if param_name in params:
            return params[param_name]

        return default

    def is_suite_enabled(self, suite_name: str) -> bool:
        """Return *True* if *suite_name* is allowed to run."""
        enabled = self.enabled_suites
        if enabled is None:
            return True
        return suite_name in enabled

    def get_category_weights(self) -> Dict[str, float]:
        """Return category weight mapping used for overall score calculation."""
        weights = dict(_DEFAULT_CATEGORY_WEIGHTS)
        weights.update(self._raw.get("category_weights", {}))
        return weights
