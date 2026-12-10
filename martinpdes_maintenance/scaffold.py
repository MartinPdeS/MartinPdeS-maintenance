"""Generate a local scientific Python package repository."""

import keyword
import os
import re
import shutil
import subprocess
from datetime import date
from importlib.resources import files
from pathlib import Path
from jinja2 import Environment, StrictUndefined
from .readme import update_readme


def initialize_repository(*, parent: Path, name: str, package: str | None, owner: str, author: str, description: str | None) -> Path:
    """Create and initialize a new package repository in an existing directory.

    Parameters
    ----------
    parent : Path
        Existing directory in which to create the repository.
    name : str
        Distribution name and name of the new directory.
    package : str or None
        Python import name. By default, use the distribution name with hyphens
        and dots replaced by underscores.
    owner : str
        GitHub owner used in repository and documentation URLs.
    author : str
        Author and copyright holder.
    description : str or None
        One-line package summary for package metadata and documentation.

    Returns
    -------
    pathlib.Path
        Newly initialized repository.
    """
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name):
        raise ValueError("name must be a Python distribution name")
    package = package if package is not None else re.sub(r"[.-]+", "_", name)
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", package) or keyword.iskeyword(package) or package.lower() in {"build", "dist", "docs", "tests"}:
        raise ValueError("use --package to provide a usable Python import name")
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", owner):
        raise ValueError("owner must be a GitHub account or organization name")
    summary = description if description is not None else f"A scientific Python package for {name}."
    if any(not value.strip() or any(not character.isprintable() for character in value) for value in (summary, author)):
        raise ValueError("author and description must be nonempty single lines")

    destination = parent / name
    environment = Environment(
        variable_start_string="<<",
        variable_end_string=">>",
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        autoescape=False,
    )
    environment.policies["json.dumps_kwargs"] = {"ensure_ascii": False}
    templates = files(__package__).joinpath("repository_template")
    template_paths = {
        "pyproject.toml": "pyproject.toml.j2",
        f"{package}/__init__.py": "package.py.j2",
        f"{package}/_version.py": "version.py.j2",
        "tests/test_import.py": "test_import.py.j2",
        "pytest.ini": "pytest.ini.j2",
        "ruff.toml": "ruff.toml.j2",
        "Makefile": "Makefile.j2",
        ".gitignore": "gitignore.j2",
        "AGENTS.md": "AGENTS.md.j2",
        "CONTRIBUTING.md": "CONTRIBUTING.md.j2",
        "LICENSE": "LICENSE.j2",
        "readme.yml": "readme.yml.j2",
        "docs/source/conf.py": "conf.py.j2",
        "docs/source/index.rst": "index.rst.j2",
        "conda.recipe/meta.yaml": "meta.yaml.j2",
        ".github/workflows/tests.yml": "tests.yml.j2",
        ".github/workflows/quality.yml": "quality.yml.j2",
        ".github/workflows/deploy_documentation.yml": "documentation.yml.j2",
        ".github/workflows/deploy_release.yml": "release.yml.j2",
    }
    context = {
        "name": name,
        "package": package,
        "owner": owner,
        "author": author,
        "description": summary,
        "conda_name": name.lower().replace("_", "-"),
        "version": "0.1.0",
        "year": date.today().year,
    }
    destination.mkdir()
    try:
        for relative_path, template_name in template_paths.items():
            output_path = destination / relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            template = environment.from_string(templates.joinpath(template_name).read_text(encoding="utf-8"))
            output_path.write_text(template.render(context), encoding="utf-8")
        update_readme(root=destination, check=False)
        git_environment = os.environ.copy()
        for setting in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR"):
            git_environment.pop(setting, None)
        subprocess.run(
            ["git", "init", "--template=", "--initial-branch=master", str(destination)],
            check=True,
            capture_output=True,
            text=True,
            env=git_environment,
        )
    except Exception:
        shutil.rmtree(destination)
        raise
    return destination
