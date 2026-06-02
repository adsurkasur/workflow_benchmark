from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import logging

log = logging.getLogger("benchmark")

class MemorySuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "Memory"
    
    @property
    def category(self) -> str:
        return "compute"
    
    @property
    def description(self) -> str:
        return "Memory performance (bandwidth, random access, allocation)"
        
    def is_available(self) -> bool:
        try:
            import numpy
            return True
        except ImportError:
            return False
            
    def run(self, config) -> BenchmarkResult:
        if not self.is_available():
            return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error="NumPy not available")
            
        import numpy as np
        
        array_mb = config.get_param('memory', 'memory_array_mb', 256)
        elements = (array_mb * 1024 * 1024) // 8  # 64-bit float is 8 bytes
        
        metrics = {}
        
        # 1. Bandwidth
        log.info(f"  Testing memory bandwidth (copying {array_mb}MB array)...")
        t0 = time.perf_counter()
        arr = np.ones(elements, dtype=np.float64)
        create_time = time.perf_counter() - t0
        
        t0 = time.perf_counter()
        arr2 = np.copy(arr)
        copy_time = time.perf_counter() - t0
        
        del arr2
        
        metrics["bandwidth_mb_s"] = round(array_mb / copy_time, 2)
        
        # 2. Random Access
        log.info("  Testing random access (1M reads)...")
        indices = np.random.randint(0, elements, 1000000)
        
        t0 = time.perf_counter()
        _ = np.sum(arr[indices])
        access_time = time.perf_counter() - t0
        
        metrics["random_access_ns"] = round((access_time / 1000000) * 1e9, 2)
        
        del arr
        del indices
        
        # 3. Allocation
        log.info("  Testing allocation speed (5s)...")
        t0 = time.perf_counter()
        alloc_cycles = 0
        chunk_elements = (10 * 1024 * 1024) // 8  # 10MB chunks
        
        while time.perf_counter() - t0 < 5.0:
            for _ in range(100):
                temp = np.zeros(chunk_elements, dtype=np.float64)
                del temp
            alloc_cycles += 100
            
        alloc_time = time.perf_counter() - t0
        
        metrics["alloc_cycles"] = alloc_cycles
        metrics["alloc_rate_per_s"] = round(alloc_cycles / alloc_time, 2)
        metrics["total_memory_s"] = round(create_time + copy_time + access_time + alloc_time, 4)
        
        return self._make_result(BenchmarkStatus.PASS, metrics["total_memory_s"], metrics)
