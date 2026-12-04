"""Exercise the shared terminal reporter with real pytest outcomes."""

import pytest
from martinpdes_maintenance import pytest_report


pytest_plugins = ("pytester",)


@pytest.fixture
def test_suites(pytester, monkeypatch):
    """Create two test directories with a passing and a failing case."""
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    for suite, name, statement in (
        ("api", "launch", "assert True"),
        ("physics", "phase", "assert 2 == 4"),
    ):
        directory = pytester.path / "tests" / suite
        directory.mkdir(parents=True)
        (directory / f"test_{name}.py").write_text(f"def test_{name}():\n    {statement}\n", encoding="utf-8")
    return pytester


def test_grouped_output_retains_failure_report(test_suites):
    """Show short grouped paths and retain failure diagnostics and totals."""
    run = test_suites.runpytest_inprocess(plugins=[pytest_report])
    run.assert_outcomes(passed=1, failed=1)
    run.stdout.fnmatch_lines(
        [
            "api:",
            "    test_launch.py::test_launch  PASSED",
            "physics:",
            "    test_phase.py::test_phase  FAILED",
            "*assert 2 == 4*",
            "FAILED tests/physics/test_phase.py::test_phase*",
        ]
    )


@pytest.mark.parametrize("option", ["-q", "-o console_output_style=progress"])
def test_grouped_output_respects_display_options(test_suites, option):
    """Preserve compact and explicitly configured progress output."""
    run = test_suites.runpytest_inprocess(*option.split(), plugins=[pytest_report])
    run.assert_outcomes(passed=1, failed=1)
    assert "physics:" not in run.stdout.lines
    assert "api:" not in run.stdout.lines
