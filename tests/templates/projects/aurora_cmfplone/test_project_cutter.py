"""Test cookiecutter generation."""

import json
from pathlib import Path

import pytest
import yaml

# Reads the version of @plone/aurora from the configDependencies.
AURORA_VERSION = "sed -nE \"s/^ *'?@plone\\/aurora'?: *'?([^'+ ]+).*/\\1/p\""


def build_files_list(root_dir: Path) -> list[Path]:
    """Build a list containing absolute paths to the generated files."""
    return [path for path in Path(root_dir).glob("*") if path.is_file()]


def test_default_configuration(cookies, template_path, context: dict):
    """Generated project should replace all variables."""
    result = cookies.bake(extra_context=context, template=template_path)
    assert result.exception is None
    assert result.exit_code == 0
    assert result.project_path.name == context["project_slug"]
    assert result.project_path.is_dir()


def test_variable_substitution(cutter_result, variable_pattern):
    """Check if no file was unprocessed."""
    paths = build_files_list(cutter_result.project_path)
    for path in paths:
        with open(path) as fh:
            for line in fh:
                match = {pattern.search(line) for pattern in variable_pattern}
                msg = f"cookiecutter variable not replaced in {path}"
                assert match == {None}, msg


FOLDERS = [
    ".github",
    ".vscode",
    "backend",
    "devops",
    "frontend",
]


@pytest.mark.parametrize("folder_name", FOLDERS)
def test_root_folders(cutter_result, folder_name: str):
    """Test folders were created."""
    folder = cutter_result.project_path / folder_name
    assert folder.is_dir()


def test_git_initialization(cutter_result):
    from cookieplone.utils import git

    path = cutter_result.project_path
    repo = git.repo_from_path(path)
    assert Path(repo.working_dir) == path


def test_git_initialization_not_set(cookies, template_path, context_no_git):
    from cookieplone.utils import git

    cutter_result = cookies.bake(extra_context=context_no_git, template=template_path)
    path = cutter_result.project_path
    assert git.check_path_is_repository(path) is False


@pytest.mark.parametrize(
    "file_path",
    [
        "Dockerfile",
        "Makefile",
        "package.json",
        "pnpm-workspace.yaml",
        "react-router.config.ts",
        "registry.config.ts",
        "vite.config.ts",
        "app/root.tsx",
        "packages/aurora-ploneorgbr/package.json",
    ],
)
def test_aurora_frontend_files(cutter_result, file_path: str):
    """Generate the Aurora workspace from the Aurora add-on subtemplate."""
    assert (cutter_result.project_path / "frontend" / file_path).is_file()


def test_aurora_frontend_configuration(cutter_result):
    """Keep Aurora configured without unsupported repoplone metadata."""
    project = cutter_result.project_path
    package = json.loads((project / "frontend/package.json").read_text())
    repository = (project / "repository.toml").read_text()
    workspace = yaml.safe_load((project / "frontend/pnpm-workspace.yaml").read_text())
    assert package["dependencies"]["@plone/aurora"] == "catalog:"
    assert workspace["configDependencies"]["@plone/aurora"] == "1.0.0-alpha.5"
    assert package["packageManager"] == "pnpm@12.14.0"
    assert "[frontend.package]" not in repository
    assert "@plone/volto" not in repository
    assert 'base_package = "Products.CMFPlone"' in repository
    makefile = (project / "frontend/Makefile").read_text()
    assert "mrs-developer" not in makefile
    assert "build-deps" not in makefile
    assert not (project / "frontend/mrs.developer.json").exists()
    assert (project / "frontend/.pnpmfile.cjs").exists()
    assert "\nremove-core:" in makefile
    assert "volto_version" not in makefile
    assert ".frontend." not in makefile
    assert not (project / "frontend/volto.config.js").exists()


@pytest.mark.parametrize(
    "target",
    [
        "debug-settings",
        "clean",
        "install",
        "build",
        "format",
        "lint",
        "i18n",
        "test",
        "ci-test",
        "build-image",
        "acceptance-frontend-dev-start",
        "ci-acceptance-test",
    ],
)
def test_aurora_frontend_makefile_targets(cutter_result, target: str):
    """Provide the frontend targets called by the project Makefile and CI."""
    makefile = (cutter_result.project_path / "frontend/Makefile").read_text()
    assert f"\n.PHONY: {target}\n{target}:" in makefile


def test_aurora_frontend_project_files(cutter_result):
    """Use project-level frontend files instead of the add-on ones."""
    project = cutter_result.project_path
    frontend = project / "frontend"
    assert not (project / "_frontend_project_files").exists()
    makefile = (frontend / "Makefile").read_text()
    version = AURORA_VERSION + " $(CURRENT_DIR)/pnpm-workspace.yaml | head -1"
    assert f"AURORA_VERSION := $(shell {version})" in makefile
    assert "PLONE_VERSION=6" not in makefile
    assert ".backend.base_package_version" in makefile
    assert ".container_images_prefix" in makefile
    assert "--build-arg AURORA_VERSION=$(AURORA_VERSION)" in makefile
    assert "@plone/volto" not in makefile
    assert "jest-addon.config.js" not in makefile
    dockerfile = (frontend / "Dockerfile").read_text()
    assert "FROM plone/aurora-builder:${AURORA_VERSION} AS builder" in dockerfile
    assert "FROM plone/aurora-prod-config:${AURORA_VERSION}" in dockerfile
    assert "ARG AURORA_VERSION=1.0.0-alpha.5" in dockerfile
    compose = (project / "docker-compose.yml").read_text()
    assert "AURORA_VERSION=${AURORA_VERSION}" in compose
    dockerignore = (frontend / ".dockerignore").read_text().splitlines()
    assert {"node_modules", "**/node_modules"} <= set(dockerignore)
    assert "core" not in dockerignore
    readme = (frontend / "README.md").read_text()
    assert "npmjs.com" not in readme
    assert "Volto" not in readme

    package = json.loads((frontend / "package.json").read_text())
    workspace = yaml.safe_load((frontend / "pnpm-workspace.yaml").read_text())
    assert cutter_result.context["aurora_version"] == "1.0.0-alpha.5"
    assert package["dependencies"]["@plone/aurora"] == "catalog:"
    assert workspace["configDependencies"]["@plone/aurora"] == "1.0.0-alpha.5"


def test_python_backend_and_aurora_ci(cutter_result):
    """Combine the monorepo Python backend CI with Aurora frontend checks."""
    workflows = cutter_result.project_path / ".github/workflows"
    backend = (workflows / "backend.yml").read_text()
    frontend = (workflows / "frontend.yml").read_text()
    config = (workflows / "config.yml").read_text()
    makefile = (cutter_result.project_path / "Makefile").read_text()
    assert "backend-pytest.yml" in backend
    assert 'name: "Frontend: Lint, test, and build"' in frontend
    assert "@plone/aurora" not in backend
    # The Aurora version is the one in the configDependencies of the frontend app
    version = AURORA_VERSION
    workspace_file = "frontend/pnpm-workspace.yaml"
    assert f"aurora-version=$({version} {workspace_file} | head -1)" in config
    aurora_version = f"$(shell {version} $(CURRENT_DIR)/{workspace_file} | head -1)"
    assert f"AURORA_VERSION := {aurora_version}" in makefile
    assert "mrs.developer.json" not in config
    assert "--build-arg AURORA_VERSION=$(AURORA_VERSION)" in makefile
    assert "frontend-base-version" not in config
    assert "FRONTEND_BASE_VERSION" not in makefile
    assert "volto_version" not in config
    assert "volto_version" not in makefile
