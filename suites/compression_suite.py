"""Compression benchmark suite – ZIP compress/extract mixed data."""

import json
import logging
import os
import shutil
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from core.helpers import fmt_bytes

log = logging.getLogger("benchmark")


class CompressionSuite(BenchmarkSuite):
    """ZIP compression and extraction of mixed data (text, JSON, binary)."""

    @property
    def name(self) -> str:
        return "Compression"

    @property
    def category(self) -> str:
        return "storage"

    @property
    def description(self) -> str:
        return "ZIP compression and extraction throughput on mixed data"

    def run(self, config) -> BenchmarkResult:
        t0_total = time.perf_counter()

        # Config-aware total size: quick=128MB, full=512MB
        total_target_mb = config.get_param("compression", "compression_total_mb", 1024)
        if config.mode == "quick":
            total_target_mb = config.get_param("compression", "compression_total_mb", 128)
        elif config.mode == "full":
            total_target_mb = config.get_param("compression", "compression_total_mb", 512)

        total_target_bytes = total_target_mb * 1024 * 1024
        file_count = 128
        bytes_per_file = total_target_bytes // file_count
        original_bytes = 0

        tmp = Path(tempfile.gettempdir()) / f"wfb_zip_{uuid.uuid4().hex}"
        source_dir = tmp / "source"
        extract_dir = tmp / "extract"
        zip_path = tmp / "archive.zip"
        source_dir.mkdir(parents=True, exist_ok=True)
        extract_dir.mkdir(parents=True, exist_ok=True)

        def write_repeating_file(path: Path, chunk: bytes, total_size: int):
            written = 0
            with open(path, "wb") as handle:
                while written < total_size:
                    chunk_size = min(len(chunk), total_size - written)
                    handle.write(chunk[:chunk_size])
                    written += chunk_size

        try:
            log.info(f"  Compression: Generating ~{fmt_bytes(total_target_bytes)} of mixed data...")
            t0 = time.perf_counter()
            for index in range(file_count):
                category = index % 3
                file_path = source_dir / f"data_{index:04d}"
                if category == 0:
                    file_path = file_path.with_suffix(".txt")
                    pattern = (("The quick brown fox jumps over the lazy dog.\n") * 64).encode("utf-8")
                    write_repeating_file(file_path, pattern, bytes_per_file)
                elif category == 1:
                    file_path = file_path.with_suffix(".json")
                    payload = {
                        "index": index,
                        "values": list(range(256)),
                        "name": f"record_{index}",
                        "text": "benchmark" * 64,
                    }
                    encoded = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
                    write_repeating_file(file_path, encoded, bytes_per_file)
                else:
                    file_path = file_path.with_suffix(".bin")
                    remaining = bytes_per_file
                    with open(file_path, "wb") as handle:
                        while remaining > 0:
                            chunk = os.urandom(min(1024 * 1024, remaining))
                            handle.write(chunk)
                            remaining -= len(chunk)
                original_bytes += bytes_per_file
                if index and index % 16 == 0:
                    log.info(f"  Compression: Data generation progress: {index / file_count:.0%}")
            generation_s = round(time.perf_counter() - t0, 4)

            log.info("  Compression: Running ZIP compression...")
            t0 = time.perf_counter()
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                for index, file_path in enumerate(sorted(source_dir.iterdir()), start=1):
                    archive.write(file_path, arcname=file_path.name)
                    if index % 16 == 0:
                        log.info(f"  Compression: Compression progress: {index / file_count:.0%}")
            compression_s = round(time.perf_counter() - t0, 4)

            compressed_bytes = zip_path.stat().st_size

            log.info("  Compression: Extracting ZIP archive...")
            t0 = time.perf_counter()
            with zipfile.ZipFile(zip_path, "r") as archive:
                members = archive.namelist()
                for index, member in enumerate(members, start=1):
                    archive.extract(member, path=extract_dir)
                    if index % 16 == 0:
                        log.info(f"  Compression: Extraction progress: {index / len(members):.0%}")
            extraction_s = round(time.perf_counter() - t0, 4)

            compression_ratio = round(compressed_bytes / original_bytes, 4) if original_bytes else None
            compression_percent = round(compression_ratio * 100, 2) if compression_ratio is not None else None

            elapsed = round(time.perf_counter() - t0_total, 4)
            metrics = {
                "data_generated_s": generation_s,
                "compression_s": compression_s,
                "extraction_s": extraction_s,
                "original_bytes": original_bytes,
                "original_gb": round(original_bytes / 1024 / 1024 / 1024, 3),
                "compressed_bytes": compressed_bytes,
                "compressed_gb": round(compressed_bytes / 1024 / 1024 / 1024, 3),
                "compression_ratio": compression_ratio,
                "compression_ratio_pct": compression_percent,
                "files_generated": file_count,
            }

            return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0_total, 4)
            return self._make_result(BenchmarkStatus.FAIL, elapsed, error=str(exc))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
