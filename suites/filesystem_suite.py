from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from pathlib import Path
import time
import os
import tempfile
import shutil
import hashlib
import logging

log = logging.getLogger("benchmark")

class FilesystemSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "Filesystem"
    
    @property
    def category(self) -> str:
        return "storage"
    
    @property
    def description(self) -> str:
        return "Filesystem operations benchmark"
    
    def run(self, config) -> BenchmarkResult:
        num_files = config.get_param('filesystem', 'filesystem_num_files', 1000)
        disk_test_mb = config.get_param('filesystem', 'filesystem_disk_test_mb', 16)
        
        test_dir = Path(tempfile.mkdtemp(prefix="wf_bench_fs_"))
        
        try:
            # 1. Create small files
            log.info(f"  Creating {num_files} small files...")
            t0 = time.perf_counter()
            for i in range(num_files):
                sub = test_dir / f"dir_{i % 20}"
                sub.mkdir(exist_ok=True)
                file_path = sub / f"file_{i}.txt"
                file_path.write_text(f"This is test file {i} content\n" * 10)
            create_time = time.perf_counter() - t0
            
            # 2. Traverse and hash
            log.info("  Traversing and hashing files...")
            t0 = time.perf_counter()
            total_size = 0
            file_count = 0
            for root, dirs, files in os.walk(test_dir):
                for f in files:
                    p = Path(root) / f
                    total_size += p.stat().st_size
                    file_count += 1
                    h = hashlib.md5()
                    h.update(p.read_bytes())
                    _ = h.hexdigest()
            traverse_time = time.perf_counter() - t0
            
            # 3. Small sequential write/read (Safe Disk IO)
            log.info(f"  Disk IO: Sequential write/read ({disk_test_mb} MB)...")
            disk_file = test_dir / "disk_test.bin"
            chunk_size = 1024 * 1024
            chunks = disk_test_mb
            data = os.urandom(chunk_size)
            
            t0 = time.perf_counter()
            with open(disk_file, "wb") as f:
                for _ in range(chunks):
                    f.write(data)
                f.flush()
                os.fsync(f.fileno())
            seq_write_time = time.perf_counter() - t0
            
            t0 = time.perf_counter()
            with open(disk_file, "rb") as f:
                while f.read(chunk_size):
                    pass
            seq_read_time = time.perf_counter() - t0
            
            # 4. Delete all
            log.info("  Deleting all test files...")
            t0 = time.perf_counter()
            shutil.rmtree(test_dir)
            delete_time = time.perf_counter() - t0
            
            metrics = {
                "num_files": num_files,
                "disk_test_mb": disk_test_mb,
                "create_files_s": round(create_time, 4),
                "traverse_hash_s": round(traverse_time, 4),
                "seq_write_s": round(seq_write_time, 4),
                "seq_read_s": round(seq_read_time, 4),
                "delete_files_s": round(delete_time, 4),
                "total_fs_s": round(create_time + traverse_time + seq_write_time + seq_read_time + delete_time, 4)
            }
            
            return self._make_result(BenchmarkStatus.PASS, metrics["total_fs_s"], metrics)
            
        finally:
            if test_dir.exists():
                try:
                    shutil.rmtree(test_dir)
                except Exception:
                    pass
