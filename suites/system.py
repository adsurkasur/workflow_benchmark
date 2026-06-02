"""System information and hardware detection suite."""

import logging
import platform
import subprocess
import time

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from core.helpers import fmt_bytes

log = logging.getLogger("benchmark")


class SystemSuite(BenchmarkSuite):
    """Collects system information and hardware details."""

    @property
    def name(self) -> str:
        return "System"

    @property
    def category(self) -> str:
        return "system"

    @property
    def description(self) -> str:
        return "System information and hardware detection"

    def run(self, config) -> BenchmarkResult:
        t0 = time.perf_counter()

        import psutil

        cpu_name = platform.processor() or "Unknown"
        logical = psutil.cpu_count(logical=True)
        physical = psutil.cpu_count(logical=False)
        ram_total = psutil.virtual_memory().total
        ram_avail = psutil.virtual_memory().available
        win_ver = platform.version()
        win_rel = platform.release()

        log.info(f"  CPU      : {cpu_name}")
        log.info(f"  Cores    : {physical} physical / {logical} logical")
        log.info(f"  RAM      : {fmt_bytes(ram_total)} total / {fmt_bytes(ram_avail)} available")
        log.info(f"  Windows  : {win_rel} ({win_ver})")

        battery_pct = None
        battery_charge = None
        battery_secs = None
        power_source = "AC"

        try:
            bat = psutil.sensors_battery()
            if bat:
                battery_pct = round(bat.percent, 1)
                battery_charge = bat.power_plugged
                battery_secs = bat.secsleft if bat.secsleft and bat.secsleft > 0 else None
                power_source = "AC" if bat.power_plugged else "Battery"
                log.info(f"  Battery  : {battery_pct}% ({'Charging' if battery_charge else 'Discharging'})")
            else:
                log.info("  Battery  : No battery detected (desktop/VM)")
        except Exception:
            log.info("  Battery  : Could not read battery info")

        power_plan = "Unknown"
        try:
            result = subprocess.run(
                ["powercfg", "/getactivescheme"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                power_plan = result.stdout.strip()
                log.info(f"  Power plan: {power_plan}")
        except Exception:
            pass

        elapsed = time.perf_counter() - t0

        metrics = {
            "cpu": cpu_name,
            "logical_cores": logical,
            "physical_cores": physical,
            "ram_total": fmt_bytes(ram_total),
            "ram_available": fmt_bytes(ram_avail),
            "windows_release": win_rel,
            "windows_version": win_ver,
            "battery_percent": battery_pct,
            "battery_charging": battery_charge,
            "battery_secs_left": battery_secs,
            "power_source": power_source,
            "power_plan": power_plan,
        }

        return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
