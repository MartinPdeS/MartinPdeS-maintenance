"""Group terminal test results by suite while retaining pytest's reports."""

from pathlib import PurePosixPath
import pytest


_last_suite = pytest.StashKey[str]()


@pytest.hookimpl(trylast=True)
def pytest_addoption(parser):
    """Use one indented line per test while honoring explicit project settings."""
    parser.addini("verbosity_test_cases", "Verbosity for individual test cases", default="-1")
    parser.addini("console_output_style", "Terminal progress style", default="classic")


@pytest.hookimpl(hookwrapper=True)
def pytest_report_teststatus(report, config):
    """Format the progress line, preserving pytest's outcome category and summary."""
    outcome = yield
    category, letter, status = outcome.get_result()
    if not letter or not hasattr(report, "when") or config.option.verbose < 0:
        return
    if config.get_verbosity("test_cases") >= 0 or config.getini("console_output_style") != "classic":
        return

    filename, separator, test = report.nodeid.partition("::")
    if not separator:
        return
    path = PurePosixPath(filename)
    # Wheel builds run from a temporary directory, so use the suite path
    # relative to tests even when the caller supplied an absolute filename.
    suite = path.parent
    if "tests" in path.parts:
        suite = PurePosixPath(*path.parts[path.parts.index("tests") + 1 : -1])
    heading = suite.as_posix() if suite.parts else "tests"
    prefix = ""
    if config.stash.get(_last_suite, None) != heading:
        prefix = f"\n{heading}:\n"
        config.stash[_last_suite] = heading
    label = status[0] if isinstance(status, tuple) else status
    line = f"{prefix}    {path.name}::{test}  {label}\n"
    outcome.force_result((category, line, status))
