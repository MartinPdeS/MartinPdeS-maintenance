"""Verify repository initialization through the public CLI."""

import re
import subprocess
from pathlib import Path
import pytest
import yaml
from martinpdes_maintenance.cli import main


def test_init_creates_repository(tmp_path: Path) -> None:
    """Check that the scaffold works with the existing maintenance commands."""
    name = "new-project"
    description = 'A model of "café" optics.'
    assert main(["--root", str(tmp_path), "init", name, "--description", description]) == 0
    repository = tmp_path / name
    assert (repository / "new_project" / "__init__.py").is_file()
    assert yaml.safe_load((repository / "readme.yml").read_text())["introduction"] == description
    assert main(["--root", str(repository), "check"]) == 0
    assert main(["--root", str(repository), "readme", "--check"]) == 0

    result = subprocess.run(
        ["git", "-C", str(repository), "symbolic-ref", "--short", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == "master"
    recipe = (repository / "conda.recipe" / "meta.yaml").read_text()
    assert "{{ PYTHON }} -m pip install" in recipe
    release = (repository / ".github" / "workflows" / "deploy_release.yml").read_text()
    assert re.search(r'tags: \["v\*"\]', release)
    assert "${{ secrets.PYPI_API_TOKEN }}" in release


def test_init_preserves_existing_directory(tmp_path: Path) -> None:
    """Check that existing contents survive a conflicting invocation."""
    repository = tmp_path / "existing"
    repository.mkdir()
    original = repository / "README.md"
    original.write_text("Preserve me.")
    assert main(["--root", str(tmp_path), "init", repository.name]) == 1
    assert original.read_text() == "Preserve me."
    assert list(repository.iterdir()) == [original]


@pytest.mark.parametrize(
    "arguments",
    [["../outside"], ["bad-name", "--package", "class"], ["sample", "--owner", "bad/owner"]],
)
def test_invalid_arguments_leave_no_files(tmp_path: Path, arguments: list[str]) -> None:
    """Reject invalid names and owners before creating any files."""
    assert main(["--root", str(tmp_path), "init", *arguments]) == 1
    assert not list(tmp_path.iterdir())


def test_failed_git_init_removes_partial_scaffold(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Remove only the new directory if Git cannot initialize it."""
    original = tmp_path / "existing.txt"
    original.write_text("Preserve me.")

    def fail_git(*args: object, **kwargs: object) -> None:
        raise subprocess.CalledProcessError(1, args, stderr="fatal: Git init failed")

    monkeypatch.setattr(subprocess, "run", fail_git)
    assert main(["--root", str(tmp_path), "init", "example"]) == 1
    assert "fatal: Git init failed" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == [original]
