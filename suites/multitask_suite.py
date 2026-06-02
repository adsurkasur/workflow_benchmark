from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import math
import multiprocessing
import logging

log = logging.getLogger("benchmark")

def _cpu_worker(duration_s, result_dict, idx):
    start = time.perf_counter()
    iterations = 0
    while time.perf_counter() - start < duration_s:
        for i in range(1000):
            _ = math.sqrt(i * i * 3.14159)
        iterations += 1
    result_dict[idx] = iterations

class MultitaskSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "Multitask"
    
    @property
    def category(self) -> str:
        return "multitask"
    
    @property
    def description(self) -> str:
        return "Concurrent workload stress test"
    
    def run(self, config) -> BenchmarkResult:
        duration_s = config.get_param('multitask', 'multitask_duration_s', 30)
        
        workers = min(multiprocessing.cpu_count(), 4)
        log.info(f"  Starting {workers} background workers for {duration_s} seconds...")
        
        manager = multiprocessing.Manager()
        results = manager.dict()
        processes = []
        
        t0 = time.perf_counter()
        
        for i in range(workers):
            p = multiprocessing.Process(target=_cpu_worker, args=(duration_s, results, i))
            processes.append(p)
            p.start()
            
        for p in processes:
            p.join()
            
        total_time = time.perf_counter() - t0
        total_iters = sum(results.values())
        
        metrics = {
            "duration_target_s": duration_s,
            "workers": workers,
            "total_iterations": total_iters,
            "iterations_per_sec": round(total_iters / total_time, 2),
            "actual_duration_s": round(total_time, 4)
        }
        
        return self._make_result(BenchmarkStatus.PASS, metrics["actual_duration_s"], metrics)
