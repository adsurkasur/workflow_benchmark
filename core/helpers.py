"""Shared utility functions used across benchmark suites."""

import datetime
import logging
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

log = logging.getLogger("benchmark")


def ts() -> str:
    """Return the current wall-clock time as HH:MM:SS."""
    return datetime.datetime.now().strftime("%H:%M:%S")


def fmt_bytes(n) -> str:
    """Format a byte count into a human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} TB"


def fmt_speed(bytes_count: int, seconds: float) -> str:
    """Format a transfer rate as MB/s."""
    if seconds <= 0:
        return "N/A"
    mb = bytes_count / 1024 / 1024
    return f"{mb / seconds:.2f} MB/s"


def command_display(command) -> str:
    """Return a shell-safe display string for a command list."""
    try:
        return subprocess.list2cmdline([str(part) for part in command])
    except Exception:
        return " ".join(str(part) for part in command)


def detect_command(name: str) -> bool:
    """Return True if *name* is found on the system PATH."""
    return shutil.which(name) is not None


def run_command_logged(
    command,
    cwd,
    label: str,
    env=None,
    heartbeat_s: float = 10.0,
):
    """Run *command* in a subprocess, streaming output to the logger.

    Raises ``subprocess.CalledProcessError`` on non-zero exit.
    """
    log.info(f"  {label}: {command_display(command)}")
    output_lines: list = []

    proc = subprocess.Popen(
        command,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    def stream_output():
        assert proc.stdout is not None
        for line in iter(proc.stdout.readline, ""):
            line = line.rstrip()
            if line:
                output_lines.append(line)
                log.info(f"  {label}: {line}")

    reader = threading.Thread(target=stream_output, daemon=True)
    reader.start()

    last_heartbeat = time.perf_counter()
    while proc.poll() is None:
        if time.perf_counter() - last_heartbeat >= heartbeat_s:
            log.info(f"  {label}: still running...")
            last_heartbeat = time.perf_counter()
        time.sleep(0.5)

    reader.join(timeout=2)

    if proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, command)

    return "\n".join(output_lines)


def probe_version(command: str, args=None) -> Optional[str]:
    """Try to run *command --version* and return the first line of output."""
    executable = shutil.which(command)
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, *(args or ["--version"])],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            output = (result.stdout or result.stderr).strip()
            return output or None
    except Exception:
        return None
    return None
