from core.registry import SuiteRegistry

from .system import SystemSuite
from .cpu import CPUSuite
from .memory import MemorySuite
from .pandas_suite import PandasSuite
from .numpy_suite import NumPySuite
from .sklearn_suite import SklearnSuite
from .xgboost_suite import XGBoostSuite
from .sqlite_suite import SQLiteSuite
from .json_suite import JSONSuite
from .filesystem_suite import FilesystemSuite
from .multitask_suite import MultitaskSuite
from .compression_suite import CompressionSuite
from .git_suite import GitSuite
from .python_suite import PythonEnvSuite
from .e2e_ml_suite import E2EMLSuite
from .nextjs_suite import NextJSSuite
from .ai_suite import AISuite
from .browser_suite import BrowserSuite

_ALL_SUITES = [
    SystemSuite(),
    CPUSuite(),
    MemorySuite(),
    PandasSuite(),
    NumPySuite(),
    SklearnSuite(),
    XGBoostSuite(),
    SQLiteSuite(),
    JSONSuite(),
    FilesystemSuite(),
    MultitaskSuite(),
    CompressionSuite(),
    GitSuite(),
    PythonEnvSuite(),
    E2EMLSuite(),
    NextJSSuite(),
    AISuite(),
    BrowserSuite(),
]

for _suite in _ALL_SUITES:
    SuiteRegistry.register(_suite)
