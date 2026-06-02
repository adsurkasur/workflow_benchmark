from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import logging

log = logging.getLogger("benchmark")

class AISuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "AI"
    
    @property
    def category(self) -> str:
        return "ai"
    
    @property
    def description(self) -> str:
        return "AI workloads (tokenization, embeddings, ONNX inference)"
        
    def is_available(self) -> bool:
        return True # Individual tasks skip gracefully
            
    def run(self, config) -> BenchmarkResult:
        metrics = {}
        total_time = 0.0
        skipped_count = 0
        
        # 1. Tokenization
        try:
            import tiktoken
            log.info("  Testing tokenization (tiktoken)...")
            enc = tiktoken.get_encoding("cl100k_base")
            sentences = ["The quick brown fox jumps over the lazy dog. " * 10] * 10000
            
            t0 = time.perf_counter()
            tokens = [enc.encode(s) for s in sentences]
            tok_time = time.perf_counter() - t0
            
            total_tokens = sum(len(t) for t in tokens)
            metrics["tokens_per_sec"] = round(total_tokens / tok_time, 2)
            total_time += tok_time
        except ImportError:
            log.info("  Skipping tokenization (tiktoken not installed)")
            skipped_count += 1
            
        # 2. Embeddings
        try:
            from sentence_transformers import SentenceTransformer
            log.info("  Testing embeddings (sentence-transformers)...")
            model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
            sentences = ["This is a test sentence for embedding generation."] * 100
            
            t0 = time.perf_counter()
            _ = model.encode(sentences)
            emb_time = time.perf_counter() - t0
            
            metrics["embedding_sentences_per_sec"] = round(100 / emb_time, 2)
            total_time += emb_time
        except ImportError:
            log.info("  Skipping embeddings (sentence-transformers not installed)")
            skipped_count += 1
            
        # 3. ONNX Inference
        try:
            import onnxruntime as ort
            log.info("  Testing ONNX inference (onnxruntime init)...")
            t0 = time.perf_counter()
            options = ort.SessionOptions()
            options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            ort_time = time.perf_counter() - t0
            metrics["onnx_init_s"] = round(ort_time, 4)
            total_time += ort_time
        except ImportError:
            log.info("  Skipping ONNX (onnxruntime not installed)")
            skipped_count += 1
            
        if skipped_count == 3:
            return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error="All AI dependencies missing")
            
        metrics["total_ai_s"] = round(total_time, 4)
        return self._make_result(BenchmarkStatus.PASS, metrics["total_ai_s"], metrics)
