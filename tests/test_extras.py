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
    for extra in ("quality", "dev"):
        assert "martinpdes-maintenance[testing]" in extras[extra]
        assert set(extras["testing"]).isdisjoint(extras[extra])
    assert {"mypy>=1.15", "numpydoc>=1.8", "ruff==0.17.2", "build>=1,<2"} <= set(extras["quality"])
    assert set(extras["testing"]).isdisjoint(project["dependencies"])
