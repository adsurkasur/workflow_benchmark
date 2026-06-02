"""Core benchmark result types."""

import enum
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


class BenchmarkStatus(enum.Enum):
    """Possible outcomes for a single benchmark run."""

    PASS = "PASS"
    FAIL = "FAIL"
    SKIPPED = "SKIPPED"


@dataclass
class BenchmarkResult:
    """Container for the outcome of a single benchmark suite execution."""

    name: str
    category: str
    status: BenchmarkStatus
    elapsed_s: float
    metrics: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the result to a plain dictionary."""
        return {
            "name": self.name,
            "category": self.category,
            "status": self.status.value,
            "elapsed_s": self.elapsed_s,
            "metrics": self.metrics,
            "error": self.error,
            "resource_usage": self.resource_usage,
        }
