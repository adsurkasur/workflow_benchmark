from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
import time
import os
import tempfile
from pathlib import Path
import logging

log = logging.getLogger("benchmark")

class BrowserSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "Browser"
    
    @property
    def category(self) -> str:
        return "browser"
    
    @property
    def description(self) -> str:
        return "Browser automation and DOM manipulation (Playwright)"
        
    def is_available(self) -> bool:
        try:
            import playwright
            return True
        except ImportError:
            return False
            
    def run(self, config) -> BenchmarkResult:
        if not self.is_available():
            return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error="Playwright not installed")
            
        from playwright.sync_api import sync_playwright
        
        metrics = {}
        html_file = Path(tempfile.gettempdir()) / "wf_bench_browser.html"
        
        try:
            html_content = """
            <!DOCTYPE html>
            <html>
            <head><title>Test Page</title></head>
            <body>
                <div id="app"></div>
                <script>
                    window.renderItems = function(count) {
                        const app = document.getElementById('app');
                        app.innerHTML = '';
                        for(let i=0; i<count; i++) {
                            const div = document.createElement('div');
                            div.className = 'item';
                            div.innerText = 'Item ' + i;
                            app.appendChild(div);
                        }
                        return document.querySelectorAll('.item').length;
                    }
                </script>
            </body>
            </html>
            """
            html_file.write_text(html_content, encoding="utf-8")
            
            with sync_playwright() as p:
                log.info("  Launching headless Chromium...")
                try:
                    browser = p.chromium.launch(headless=True)
                except Exception as e:
                    return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error=f"Playwright browser not installed: {e}")
                    
                page = browser.new_page()
                
                log.info("  Testing page load...")
                t0 = time.perf_counter()
                page.goto(f"file:///{html_file.absolute().as_posix().lstrip('/')}")
                load_time = time.perf_counter() - t0
                metrics["page_load_s"] = round(load_time, 4)
                
                log.info("  Testing DOM manipulation (10K elements)...")
                t0 = time.perf_counter()
                count = page.evaluate("window.renderItems(10000)")
                dom_time = time.perf_counter() - t0
                
                metrics["dom_manipulation_s"] = round(dom_time, 4)
                metrics["elements_rendered"] = count
                
                browser.close()
                
            metrics["total_browser_s"] = round(load_time + dom_time, 4)
            return self._make_result(BenchmarkStatus.PASS, metrics["total_browser_s"], metrics)
            
        except Exception as e:
            return self._make_result(BenchmarkStatus.FAIL, 0.0, error=str(e))
        finally:
            if html_file.exists():
                try:
                    html_file.unlink()
                except:
                    pass
