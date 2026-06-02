"""Git operations benchmark suite."""

import logging
import shutil
import tempfile
import time
import uuid
from pathlib import Path

from core.benchmark import BenchmarkResult, BenchmarkStatus
from core.suite import BenchmarkSuite
from core.helpers import detect_command, run_command_logged

log = logging.getLogger("benchmark")


class GitSuite(BenchmarkSuite):
    """Measures Git init, add, commit, branch and checkout performance."""

    @property
    def name(self) -> str:
        return "Git"

    @property
    def category(self) -> str:
        return "developer"

    @property
    def description(self) -> str:
        return "Git repository operations benchmark"

    def is_available(self) -> bool:
        return detect_command("git")

    def run(self, config) -> BenchmarkResult:
        t0_total = time.perf_counter()

        # Config-aware file count: quick=2500, full=5000
        file_count = config.get_param("git", "git_files", 5000)
        if config.mode == "quick":
            file_count = config.get_param("git", "git_files", 2500)

        tmp = Path(tempfile.gettempdir()) / f"wfb_git_{uuid.uuid4().hex}"
        repo = tmp / "repo"
        repo.mkdir(parents=True, exist_ok=True)

        git_cmd = "git"

        try:
            t0 = time.perf_counter()
            run_command_logged([git_cmd, "init"], repo, "Git Init", heartbeat_s=10.0)
            init_s = round(time.perf_counter() - t0, 4)

            run_command_logged([git_cmd, "config", "user.name", "Workflow Benchmark"], repo, "Git Config Name")
            run_command_logged([git_cmd, "config", "user.email", "benchmark@example.com"], repo, "Git Config Email")

            log.info(f"  Git: Creating {file_count} files...")
            t0 = time.perf_counter()
            for index in range(file_count):
                file_path = repo / f"file_{index:05d}.txt"
                file_path.write_text(
                    f"workflow benchmark file {index}\n" + ("x" * (64 + (index % 128))),
                    encoding="utf-8",
                )
                if index and index % 500 == 0:
                    log.info(f"  Git: File creation progress: {index / file_count:.0%}")
            create_files_s = round(time.perf_counter() - t0, 4)

            log.info("  Git: Adding files to index...")
            t0 = time.perf_counter()
            run_command_logged([git_cmd, "add", "."], repo, "Git Add", heartbeat_s=20.0)
            add_s = round(time.perf_counter() - t0, 4)

            log.info("  Git: Committing index...")
            t0 = time.perf_counter()
            run_command_logged([git_cmd, "commit", "-m", "workflow benchmark commit"], repo, "Git Commit", heartbeat_s=20.0)
            commit_s = round(time.perf_counter() - t0, 4)

            current_branch_output = run_command_logged([git_cmd, "branch", "--show-current"], repo, "Git Branch")
            current_branch = current_branch_output.splitlines()[-1].strip() if current_branch_output.strip() else "master"

            run_command_logged([git_cmd, "branch", "benchmark-alt"], repo, "Git Branch Create")

            log.info("  Git: Checkout to benchmark-alt...")
            t0 = time.perf_counter()
            run_command_logged([git_cmd, "checkout", "benchmark-alt"], repo, "Git Checkout", heartbeat_s=10.0)
            checkout_s = round(time.perf_counter() - t0, 4)

            log.info("  Git: Returning to original branch...")
            t0 = time.perf_counter()
            run_command_logged([git_cmd, "checkout", current_branch], repo, "Git Checkout Back", heartbeat_s=10.0)
            checkout_back_s = round(time.perf_counter() - t0, 4)

            log.info("  Git: Checking repository status...")
            t0 = time.perf_counter()
            status_output = run_command_logged([git_cmd, "status", "--short"], repo, "Git Status")
            status_s = round(time.perf_counter() - t0, 4)

            elapsed = round(time.perf_counter() - t0_total, 4)
            metrics = {
                "init_s": init_s,
                "create_files_s": create_files_s,
                "add_s": add_s,
                "commit_s": commit_s,
                "checkout_s": checkout_s,
                "checkout_back_s": checkout_back_s,
                "status_s": status_s,
                "status_clean": status_output.strip() == "",
                "files_created": file_count,
            }

            return self._make_result(BenchmarkStatus.PASS, elapsed, metrics)
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0_total, 4)
            return self._make_result(BenchmarkStatus.FAIL, elapsed, error=str(exc))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
