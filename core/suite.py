"""Abstract base class for all benchmark suites."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .benchmark import BenchmarkResult, BenchmarkStatus


class BenchmarkSuite(ABC):
    """Base class that every concrete benchmark suite must extend."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of this benchmark suite."""
        ...

    @property
    @abstractmethod
    def category(self) -> str:
        """Category grouping (e.g. 'cpu', 'io', 'memory')."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Short description of what this suite measures."""
        ...

    @abstractmethod
    def run(self, config: dict) -> BenchmarkResult:
        """Execute the benchmark and return a result."""
        ...

    def is_available(self) -> bool:
        """Return True if all dependencies for this suite are satisfied.

        Subclasses should override this to check for optional tools, libraries,
        or system capabilities.
        """
        return True

    def _make_result(
        self,
        status: BenchmarkStatus,
        elapsed_s: float,
        metrics: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        resource_usage: Optional[Dict[str, Any]] = None,
    ) -> BenchmarkResult:
        """Convenience factory for building a BenchmarkResult pre-filled with
        this suite's name and category."""
        return BenchmarkResult(
            name=self.name,
            category=self.category,
            status=status,
            elapsed_s=elapsed_s,
            metrics=metrics or {},
            error=error,
            resource_usage=resource_usage or {},
        )
