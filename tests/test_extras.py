"""Check the shared development-tool dependency groups."""

from pathlib import Path

from martinpdes_maintenance.cli import tomllib


def test_shared_tool_extras() -> None:
    """Keep the testing and quality tools available to consumer projects."""
    project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
    extras = project["optional-dependencies"]

    assert set(extras["testing"]) == {
        "pytest>=8,<9",
        "pytest-cov>=5,<7",
        "pytest-json-report~=1.5",
        "coverage>=7.6,<8",
    }
    assert set(extras["lint"]) == {"flake8==7.4.1", "ruff==0.17.2"}
    assert set(extras["packaging"]) == {"build>=1,<2", "wheel", "twine>=6,<7"}
    assert "martinpdes-maintenance[lint,packaging,testing]" in extras["quality"]
    assert {"mypy>=1.15", "numpydoc>=1.8"} <= set(extras["quality"])
    assert set(extras["dev"]) == {"martinpdes-maintenance[quality]", "pre-commit>=4,<5"}
    assert set(extras["benchmarking"]) == {"martinpdes-maintenance[testing]", "pytest-benchmark>=5,<6"}
    assert set(extras["testing"]).isdisjoint(project["dependencies"])
