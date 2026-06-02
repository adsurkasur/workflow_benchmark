"""Python environment benchmark suite – venv creation, pip install, imports."""

import json
import logging
import shutil
import sys
import tempfile
import time
import uuid
from pathlib import Path

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from core.helpers import run_command_logged

log = logging.getLogger("benchmark")


class PythonEnvSuite(BenchmarkSuite):
    """Measures venv creation, pip install and module import times."""

    @property
    def name(self) -> str:
        return "Python Environment"

    @property
    def category(self) -> str:
        return "developer"

    @property
    def description(self) -> str:
        return "Python virtual-environment creation, pip install and import benchmarks"

    def run(self, config) -> BenchmarkResult:
        t0_total = time.perf_counter()

        tmp = Path(tempfile.gettempdir()) / f"wfb_pyenv_{uuid.uuid4().hex}"
        tmp.mkdir(parents=True, exist_ok=True)
        venv_dir = tmp / "venv"

        try:
            log.info("  PythonEnv: Creating virtual environment...")
            t0 = time.perf_counter()
            run_command_logged([sys.executable, "-m", "venv", str(venv_dir)], tmp, "PythonEnv Create", heartbeat_s=20.0)
            env_create_s = round(time.perf_counter() - t0, 4)

            env_python = venv_dir / "Scripts" / "python.exe"
            if not env_python.exists():
                raise RuntimeError("virtual environment python executable was not created")

            log.info("  PythonEnv: Installing workload packages...")
            t0 = time.perf_counter()
            install_output = run_command_logged(
                [
                    str(env_python),
                    "-m",
                    "pip",
                    "install",
                    "--disable-pip-version-check",
                    "--no-input",
                    "--progress-bar",
                    "off",
                    "pandas",
                    "numpy",
                    "scikit-learn",
                    "fastapi",
                    "xgboost",
                ],
                tmp,
                "PythonEnv Pip Install",
                heartbeat_s=30.0,
            )
            install_s = round(time.perf_counter() - t0, 4)

            log.info("  PythonEnv: Measuring import timings...")
            import_script = r'''
import json
import time

modules = ["numpy", "pandas", "sklearn", "fastapi", "xgboost"]
timings = {}
for module in modules:
    print(f"importing {module}...")
    start = time.perf_counter()
    __import__(module)
    timings[module] = round(time.perf_counter() - start, 4)
    print(f"imported {module} in {timings[module]}s")
print(json.dumps(timings))
'''
            t0 = time.perf_counter()
            import_output = run_command_logged([str(env_python), "-c", import_script], tmp, "PythonEnv Imports", heartbeat_s=10.0)
            import_s = round(time.perf_counter() - t0, 4)

            lines = [line.strip() for line in import_output.splitlines() if line.strip()]
            import_timings = json.loads(lines[-1]) if lines else {}
            import_total_s = round(sum(float(value) for value in import_timings.values()), 4) if import_timings else 0.0

            elapsed = round(time.perf_counter() - t0_total, 4)
            metrics = {
                "env_create_s": env_create_s,
                "install_s": install_s,
                "import_s": import_s,
                "import_total_s": import_total_s,
                "install_output_lines": len(install_output.splitlines()) if install_output else 0,
                "imports": import_timings,
            }

            return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0_total, 4)
            return self._make_result(BenchmarkStatus.FAIL, elapsed, error=str(exc))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
