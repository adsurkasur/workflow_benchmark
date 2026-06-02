"""Suite executor with resource monitoring."""

import logging
import threading
import time
import traceback
from typing import Any, Dict, List

from .benchmark import BenchmarkResult, BenchmarkStatus
from .suite import BenchmarkSuite
from .logging_setup import suite_start, suite_end

log = logging.getLogger("benchmark")

RESOURCE_SAMPLE_INTERVAL = 0.5


def collect_resource_samples(
    stop_event: threading.Event,
    samples: List[Dict[str, Any]],
) -> None:
    """Background thread that periodically samples CPU / RAM usage."""
    try:
        import psutil  # type: ignore[import-untyped]
    except Exception:
        return

    while not stop_event.is_set():
        sample: Dict[str, Any] = {}
        try:
            sample["cpu_pct"] = psutil.cpu_percent(interval=None)
        except Exception:
            sample["cpu_pct"] = None
        try:
            sample["ram_pct"] = psutil.virtual_memory().percent
        except Exception:
            sample["ram_pct"] = None
        try:
            freq = psutil.cpu_freq()
            if freq:
                sample["cpu_freq_current_mhz"] = freq.current
                sample["cpu_freq_max_mhz"] = (
                    freq.max if freq.max and freq.max > 0 else None
                )
            else:
                sample["cpu_freq_current_mhz"] = None
                sample["cpu_freq_max_mhz"] = None
        except Exception:
            sample["cpu_freq_current_mhz"] = None
            sample["cpu_freq_max_mhz"] = None

        samples.append(sample)
        stop_event.wait(RESOURCE_SAMPLE_INTERVAL)


def aggregate_resource_samples(samples: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Reduce a list of per-interval samples into summary statistics."""
    cpu_values = [s.get("cpu_pct") for s in samples if s.get("cpu_pct") is not None]
    ram_values = [s.get("ram_pct") for s in samples if s.get("ram_pct") is not None]
    freq_values = [
        s.get("cpu_freq_current_mhz")
        for s in samples
        if s.get("cpu_freq_current_mhz") is not None
    ]
    freq_max_values = [
        s.get("cpu_freq_max_mhz")
        for s in samples
        if s.get("cpu_freq_max_mhz") is not None
    ]

    avg_cpu = round(sum(cpu_values) / len(cpu_values), 1) if cpu_values else None
    peak_cpu = round(max(cpu_values), 1) if cpu_values else None
    avg_ram = round(sum(ram_values) / len(ram_values), 1) if ram_values else None
    peak_ram = round(max(ram_values), 1) if ram_values else None
    current_freq = (
        round(sum(freq_values) / len(freq_values), 1) if freq_values else None
    )
    max_freq = round(max(freq_max_values), 1) if freq_max_values else None

    return {
        "avg_cpu_pct": avg_cpu,
        "peak_cpu_pct": peak_cpu,
        "avg_ram_pct": avg_ram,
        "peak_ram_pct": peak_ram,
        "cpu_avg_pct": avg_cpu,
        "cpu_peak_pct": peak_cpu,
        "ram_avg_pct": avg_ram,
        "ram_peak_pct": peak_ram,
        "cpu_freq_current_mhz": current_freq,
        "cpu_freq_max_mhz": max_freq,
        "resource_samples": len(samples),
    }


class SuiteExecutor:
    """Run a single :class:`BenchmarkSuite` with resource monitoring."""

    def run(self, suite: BenchmarkSuite, config: dict) -> BenchmarkResult:
        """Execute *suite* and return the enriched result."""
        suite_start(suite.name)

        samples: List[Dict[str, Any]] = []
        stop_event = threading.Event()
        monitor_thread = threading.Thread(
            target=collect_resource_samples,
            args=(stop_event, samples),
            daemon=True,
        )
        monitor_thread.start()

        start = time.perf_counter()
        try:
            result = suite.run(config)
            elapsed = time.perf_counter() - start

            # Merge resource usage
            resource_data = aggregate_resource_samples(samples)
            result.resource_usage.update(resource_data)
            result.elapsed_s = round(elapsed, 4)

            # Inject elapsed into metrics for backward compat
            result.metrics["elapsed_s"] = result.elapsed_s
            result.metrics["runtime_s"] = result.elapsed_s
            for k, v in resource_data.items():
                result.metrics[k] = v

            suite_end(suite.name, elapsed)
            return result

        except Exception:
            elapsed = time.perf_counter() - start
            tb = traceback.format_exc()
            log.error(f"Suite {suite.name} FAILED after {elapsed:.2f}s:\n{tb}")
            resource_data = aggregate_resource_samples(samples)
            return BenchmarkResult(
                name=suite.name,
                category=suite.category,
                status=BenchmarkStatus.FAIL,
                elapsed_s=round(elapsed, 4),
                metrics={
                    "elapsed_s": round(elapsed, 4),
                    "runtime_s": round(elapsed, 4),
                    **resource_data,
                },
                error=tb,
                resource_usage=resource_data,
            )
        finally:
            stop_event.set()
            monitor_thread.join(timeout=2)
