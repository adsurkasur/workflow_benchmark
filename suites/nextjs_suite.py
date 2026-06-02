from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from core.helpers import run_command_logged
import time
import os
import tempfile
import shutil
import logging
from pathlib import Path

log = logging.getLogger("benchmark")

class NextJSSuite(BenchmarkSuite):
    @property
    def name(self) -> str:
        return "Next.js"
    
    @property
    def category(self) -> str:
        return "developer"
    
    @property
    def description(self) -> str:
        return "Next.js project generation and build benchmark"
        
    def _find_package_manager(self):
        import shutil
        for cmd in ['npm', 'npm.cmd', 'pnpm', 'pnpm.cmd', 'yarn', 'yarn.cmd']:
            if shutil.which(cmd):
                return cmd
        
        # Check common Windows paths
        paths_to_check = [
            os.path.expandvars(r"%PROGRAMFILES%\nodejs\npm.cmd"),
            os.path.expandvars(r"%APPDATA%\npm\npm.cmd"),
        ]
        for p in paths_to_check:
            if os.path.exists(p):
                return p
        return None
    
    def is_available(self) -> bool:
        return self._find_package_manager() is not None
        
    def run(self, config) -> BenchmarkResult:
        pkg_mgr = self._find_package_manager()
        if not pkg_mgr:
            return self._make_result(BenchmarkStatus.SKIPPED, 0.0, error="No package manager (npm/pnpm/yarn) found")
            
        test_dir = Path(tempfile.mkdtemp(prefix="wf_bench_next_"))
        project_name = "test-next-app"
        project_dir = test_dir / project_name
        
        try:
            log.info(f"  Using package manager: {pkg_mgr}")
            log.info(f"  Generating Next.js project in {test_dir}...")
            
            npx_cmd = "npx"
            if pkg_mgr.endswith("npm.cmd"):
                npx_cmd = pkg_mgr.replace("npm.cmd", "npx.cmd")
            elif pkg_mgr == "npm" and shutil.which("npx"):
                npx_cmd = shutil.which("npx")
            
            if shutil.which(npx_cmd):
                npx_cmd = shutil.which(npx_cmd)
            
            cmd = [npx_cmd, "--yes", "create-next-app@latest", project_name, "--js", "--tailwind", "--eslint", "--app", "--src-dir", "--import-alias", "@/*", "--use-npm"]
            
            t0 = time.perf_counter()
            env = os.environ.copy()
            env["CI"] = "true"
            env["YES"] = "true"
            
            run_command_logged(cmd, cwd=test_dir, label="create-next-app", env=env, heartbeat_s=15.0)
            create_time = time.perf_counter() - t0
            
            log.info("  Building Next.js project...")
            t0 = time.perf_counter()            
            pkg_mgr_cmd = shutil.which(pkg_mgr) if shutil.which(pkg_mgr) else pkg_mgr
            run_command_logged([pkg_mgr_cmd, "run", "build"], cwd=project_dir, label="next build", env=env, heartbeat_s=15.0)
            build_time = time.perf_counter() - t0
            
            metrics = {
                "create_s": round(create_time, 4),
                "build_s": round(build_time, 4),
                "total_nextjs_s": round(create_time + build_time, 4)
            }
            
            return self._make_result(BenchmarkStatus.PASS, metrics["total_nextjs_s"], metrics)
            
        finally:
            if test_dir.exists():
                try:
                    shutil.rmtree(test_dir, ignore_errors=True)
                except Exception as e:
                    log.warning(f"  Could not completely clean up {test_dir}: {e}")
