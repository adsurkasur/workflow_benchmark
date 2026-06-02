from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import json
import logging

log = logging.getLogger("benchmark")

class JSONSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "JSON"
    
    @property
    def category(self) -> str:
        return "developer"
    
    @property
    def description(self) -> str:
        return "JSON serialization/deserialization benchmark"
    
    def run(self, config) -> BenchmarkResult:
        records_count = config.get_param('json', 'json_records', 100000)
        
        log.info(f"  Generating {records_count} nested records...")
        t0 = time.perf_counter()
        data = []
        for i in range(records_count):
            data.append({
                "id": i,
                "uuid": f"123e4567-e89b-12d3-a456-42661417400{i%10}",
                "isActive": i % 2 == 0,
                "balance": f"${(i*1.5):.2f}",
                "age": 20 + (i % 40),
                "eyeColor": "blue" if i % 3 == 0 else "brown",
                "name": f"User {i}",
                "company": f"COMPANY_{i%100}",
                "email": f"user{i}@example.com",
                "phone": "+1 (800) 555-1234",
                "address": f"{i} Main St, City, ST, 12345",
                "registered": "2020-01-01T00:00:00 -00:00",
                "tags": [
                    "tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7"
                ],
                "friends": [
                    {"id": 0, "name": "Friend 0"},
                    {"id": 1, "name": "Friend 1"},
                    {"id": 2, "name": "Friend 2"}
                ]
            })
        generate_time = time.perf_counter() - t0
        
        log.info("  Serializing to JSON string...")
        t0 = time.perf_counter()
        json_str = json.dumps(data)
        serialize_time = time.perf_counter() - t0
        json_size_mb = len(json_str) / 1024 / 1024
        
        log.info("  Deserializing from JSON string...")
        t0 = time.perf_counter()
        parsed_data = json.loads(json_str)
        deserialize_time = time.perf_counter() - t0
        
        metrics = {
            "records": records_count,
            "json_size_mb": round(json_size_mb, 2),
            "generate_s": round(generate_time, 4),
            "serialize_s": round(serialize_time, 4),
            "deserialize_s": round(deserialize_time, 4),
            "total_s": round(generate_time + serialize_time + deserialize_time, 4)
        }
        
        return self._make_result(BenchmarkStatus.PASS, metrics["total_s"], metrics)
