"""Logging configuration for the benchmark framework.

Named ``logging_setup`` to avoid shadowing the ``logging`` stdlib module.
"""

import sys
import logging
from pathlib import Path


def setup_logging(
    base_dir: Path,
    log_filename: str = "workflow_benchmark.log",
) -> logging.Logger:
    """Configure root logging to write to both a file and stdout."""
    log_file = str(base_dir / log_filename)
    logging.basicConfig(
        level=logging.DEBUG,
        format="[%(asctime)s] %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, mode="w", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("benchmark")


def suite_start(name: str):
    """Log the start of a benchmark suite."""
    log = logging.getLogger("benchmark")
    log.info(f"Starting {name} Suite...")


def suite_end(name: str, elapsed: float):
    """Log the completion of a benchmark suite."""
    log = logging.getLogger("benchmark")
    log.info(f"Completed {name} Suite. ({elapsed:.2f}s)")
