"""Suite registry — central catalogue of available benchmark suites."""

import importlib
import logging
import pkgutil
from typing import List, Optional

from .suite import BenchmarkSuite
from .config import BenchmarkConfig

log = logging.getLogger("benchmark")


class SuiteRegistry:
    """Maintains a global list of registered :class:`BenchmarkSuite` instances.

    Suites register themselves by calling :meth:`register` (typically at
    module-import time).
    """

    _suites: List[BenchmarkSuite] = []

    @classmethod
    def register(cls, suite_instance: BenchmarkSuite) -> None:
        """Add a suite instance to the registry."""
        cls._suites.append(suite_instance)
        log.debug(f"Registered suite: {suite_instance.name}")

    @classmethod
    def get_all(cls) -> List[BenchmarkSuite]:
        """Return a copy of the full suite list."""
        return list(cls._suites)

    @classmethod
    def get_enabled(cls, config: BenchmarkConfig) -> List[BenchmarkSuite]:
        """Return suites that are both enabled in *config* and available."""
        return [
            s
            for s in cls._suites
            if config.is_suite_enabled(s.name) and s.is_available()
        ]

    @classmethod
    def discover(cls) -> None:
        """Import all modules inside the ``suites`` sibling package.

        Each suite module is expected to call ``SuiteRegistry.register(...)``
        at import time, which populates the registry automatically.
        """
        try:
            import workflow_benchmark.suites as suites_pkg  # type: ignore[import-untyped]
        except ImportError:
            # Fallback: try a relative import from one level up
            try:
                from .. import suites as suites_pkg  # type: ignore[import-untyped]
            except ImportError:
                log.warning("Could not locate the 'suites' package for discovery.")
                return

        for _importer, modname, _ispkg in pkgutil.walk_packages(
            suites_pkg.__path__,
            prefix=suites_pkg.__name__ + ".",
        ):
            try:
                importlib.import_module(modname)
            except Exception as exc:
                log.warning(f"Failed to import suite module {modname}: {exc}")

    @classmethod
    def get_by_name(cls, name: str) -> Optional[BenchmarkSuite]:
        """Look up a registered suite by its *name* property."""
        for suite in cls._suites:
            if suite.name == name:
                return suite
        return None
