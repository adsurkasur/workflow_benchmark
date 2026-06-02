from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import sqlite3
import tempfile
import os
import logging

log = logging.getLogger("benchmark")

class SQLiteSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "SQLite"
    
    @property
    def category(self) -> str:
        return "developer"
    
    @property
    def description(self) -> str:
        return "SQLite database operations benchmark"
    
    def run(self, config) -> BenchmarkResult:
        rows = config.get_param('sqlite', 'sqlite_rows', 100000)
        batch_size = config.get_param('sqlite', 'sqlite_batch', 5000)
        
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Setup
            cursor.execute('''CREATE TABLE test_table (
                                id INTEGER PRIMARY KEY,
                                name TEXT,
                                value REAL,
                                flag INTEGER
                              )''')
            conn.commit()
            
            # Insert
            log.info(f"  Inserting {rows} rows...")
            data = [(i, f"Name_{i}", i * 1.5, i % 2) for i in range(rows)]
            t0 = time.perf_counter()
            for i in range(0, rows, batch_size):
                batch = data[i:i+batch_size]
                cursor.executemany("INSERT INTO test_table (id, name, value, flag) VALUES (?, ?, ?, ?)", batch)
            conn.commit()
            insert_time = time.perf_counter() - t0
            
            # Index
            log.info("  Creating index...")
            t0 = time.perf_counter()
            cursor.execute("CREATE INDEX idx_name ON test_table (name)")
            cursor.execute("CREATE INDEX idx_value ON test_table (value)")
            conn.commit()
            index_time = time.perf_counter() - t0
            
            # Select
            log.info("  Querying data...")
            t0 = time.perf_counter()
            cursor.execute("SELECT COUNT(*) FROM test_table WHERE value > ?", (rows / 2,))
            count = cursor.fetchone()[0]
            cursor.execute("SELECT AVG(value) FROM test_table WHERE flag = 1")
            avg = cursor.fetchone()[0]
            select_time = time.perf_counter() - t0
            
            # Update
            log.info("  Updating data...")
            t0 = time.perf_counter()
            cursor.execute("UPDATE test_table SET flag = 0 WHERE value < ?", (rows / 4,))
            conn.commit()
            update_time = time.perf_counter() - t0
            
            # Delete
            log.info("  Deleting data...")
            t0 = time.perf_counter()
            cursor.execute("DELETE FROM test_table WHERE flag = 0")
            conn.commit()
            delete_time = time.perf_counter() - t0
            
            conn.close()
            
            metrics = {
                "rows": rows,
                "insert_s": round(insert_time, 4),
                "index_s": round(index_time, 4),
                "select_s": round(select_time, 4),
                "update_s": round(update_time, 4),
                "delete_s": round(delete_time, 4),
                "total_db_s": round(insert_time + index_time + select_time + update_time + delete_time, 4)
            }
            
            return self._make_result(BenchmarkStatus.PASS, metrics["total_db_s"], metrics)
            
        finally:
            if os.path.exists(db_path):
                try:
                    os.unlink(db_path)
                except Exception:
                    pass
