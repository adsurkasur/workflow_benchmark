from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import math
import multiprocessing
import threading
import logging

log = logging.getLogger("benchmark")

def _cpu_math_loop(duration_s, result_dict, idx):
    start = time.perf_counter()
    iterations = 0
    while time.perf_counter() - start < duration_s:
        for i in range(1000):
            _ = math.sqrt(i * i * 3.14159)
        iterations += 1
    result_dict[idx] = iterations

class CPUSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "CPU"
    
    @property
    def category(self) -> str:
        return "compute"
    
    @property
    def description(self) -> str:
        return "CPU performance (single, multi-core, sustained)"
    
    def run(self, config) -> BenchmarkResult:
        sustained_s = config.get_param('cpu', 'cpu_sustained_s', 10)
        
        metrics = {}
        
        # 1. Single Thread
        log.info("  Testing single-thread performance (5s)...")
        results_st = {}
        t0 = time.perf_counter()
        _cpu_math_loop(5.0, results_st, 0)
        st_time = time.perf_counter() - t0
        metrics["single_thread_iterations"] = results_st[0]
        
        # 2. Multi Thread
        workers = multiprocessing.cpu_count()
        log.info(f"  Testing multi-thread performance with {workers} cores (5s)...")
        manager = multiprocessing.Manager()
        results_mt = manager.dict()
        processes = []
        
        t0 = time.perf_counter()
        for i in range(workers):
            p = multiprocessing.Process(target=_cpu_math_loop, args=(5.0, results_mt, i))
            processes.append(p)
            p.start()
        for p in processes:
            p.join()
        mt_time = time.perf_counter() - t0
        
        mt_iters = sum(results_mt.values())
        metrics["multi_thread_iterations"] = mt_iters
        metrics["multi_thread_speedup"] = round(mt_iters / max(1, results_st[0]), 2)
        
        # 3. Sustained (Thermal throttling check)
        log.info(f"  Testing sustained multi-core load ({sustained_s}s)...")
        results_sust = manager.dict()
        processes = []
        
        try:
            import psutil
            can_sample = True
        except ImportError:
            can_sample = False
            
        freq_samples = []
        stop_event = threading.Event()
        
        def _monitor_freq():
            while not stop_event.is_set():
                if can_sample:
                    try:
                        freq = psutil.cpu_freq()
                        if freq and freq.current > 0:
                            freq_samples.append(freq.current)
                    except Exception:
                        pass
                time.sleep(1.0)
                
        monitor = threading.Thread(target=_monitor_freq, daemon=True)
        monitor.start()
        
        t0 = time.perf_counter()
        for i in range(workers):
            p = multiprocessing.Process(target=_cpu_math_loop, args=(sustained_s, results_sust, i))
            processes.append(p)
            p.start()
        for p in processes:
            p.join()
        sustained_time = time.perf_counter() - t0
        
        stop_event.set()
        monitor.join(timeout=2)
        
        if freq_samples:
            metrics["sustained_avg_freq_mhz"] = round(sum(freq_samples) / len(freq_samples), 1)
            metrics["sustained_min_freq_mhz"] = round(min(freq_samples), 1)
            metrics["sustained_throttle_detected"] = metrics["sustained_min_freq_mhz"] < metrics["sustained_avg_freq_mhz"] * 0.9
        
        metrics["total_cpu_s"] = round(st_time + mt_time + sustained_time, 4)
        
        return self._make_result(BenchmarkStatus.PASS, metrics["total_cpu_s"], metrics)
