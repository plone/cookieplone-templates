"""Test cookiecutter generation with all features enabled."""

from pathlib import Path
from shutil import which
from subprocess import run

import pytest


def _run_make(project_path: Path, *args: str, check: bool = True):
    make = which("make")
    if make is None:
        pytest.fail("make executable is required")
    return run([make, *args], cwd=project_path, check=check)  # noqa: S603


def test_requirements_generation_does_not_rewrite_pyproject_issue_539(cutter_result):
    """Generating requirements must not modify the manifest."""
    project_path = cutter_result.project_path
    pyproject_path = project_path / "pyproject.toml"
    original_pyproject = pyproject_path.read_bytes()

    _run_make(project_path, "requirements-mxdev.txt", "PLONE_VERSION=6.2.4")

    assert pyproject_path.read_bytes() == original_pyproject


def test_requirements_target_is_up_to_date_after_generation_issue_539(cutter_result):
    """Generating requirements must leave the target up to date."""
    project_path = cutter_result.project_path
    _run_make(project_path, "requirements-mxdev.txt", "PLONE_VERSION=6.2.4")
    result = _run_make(
        project_path,
        "-q",
        "requirements-mxdev.txt",
        "PLONE_VERSION=6.2.4",
        check=False,
    )

    assert result.returncode == 0


def test_generated_requirements_keep_plone_constraints_issue_539(cutter_result):
    """Generated requirements must apply Plone constraints from the constraints file."""
    project_path = cutter_result.project_path
    _run_make(project_path, "requirements-mxdev.txt", "PLONE_VERSION=6.2.4")

    requirements = (project_path / "requirements-mxdev.txt").read_text()
    constraints = (project_path / "constraints-mxdev.txt").read_text()

    assert "-c constraints-mxdev.txt" in requirements
    assert "Products.CMFPlone==6.2.4" in constraints


def test_creation(cookies, template_path, context: dict):
    """Generated project should match provided value."""
    result = cookies.bake(extra_context=context, template=template_path)
    assert result.exception is None
    assert result.exit_code == 0
    assert result.project_path.name == context["python_package_name"]
    assert result.project_path.is_dir()


def test_variable_substitution(build_files_list, variable_pattern, cutter_result):
    """Check if no file was unprocessed."""
    paths = build_files_list(cutter_result.project_path)
    for path in paths:
        with open(path) as fh:
            for line in fh:
                match = {pattern.search(line) for pattern in variable_pattern}
                msg = f"cookiecutter variable not replaced in {path}"
                assert match == {None}, msg


def test_root_files_generated(cutter_result, root_file_path):
    """Check if root files were generated."""
    path = cutter_result.project_path / root_file_path
    assert path.exists()
    assert path.is_file()


def test_pkg_src_files_generated(cutter_result, pkg_file_path: str):
    """Check if distribution files were generated."""
    package_path = cutter_result.context["__package_path"]
    src_path = cutter_result.project_path / "src" / package_path
    path = src_path / pkg_file_path
    assert path.exists()
    assert path.is_file()


def test_native_namespace_generated(cutter_result):
    """Check if distribution uses native namespace."""
    package_path = cutter_result.context["__package_path"]
    src_path = cutter_result.project_path / "src" / package_path
    namespace_init_file = (src_path.parent) / "__init__.py"
    assert not namespace_init_file.exists()


def test_pkg_src_feature_files_generated(cutter_result, pkg_file_path_headless: str):
    """Check if feature-specific files were generated."""
    package_path = cutter_result.context["__package_path"]
    src_path = cutter_result.project_path / "src" / package_path
    path = src_path / pkg_file_path_headless
    assert path.exists()
    assert path.is_file()


@pytest.mark.parametrize(
    "file_path,schema_name",
    [
        ["pyproject.toml", "pyproject"],
    ],
)
def test_json_schema(
    cutter_result, schema_validate_file, file_path: str, schema_name: str
):
    path = cutter_result.project_path / file_path
    assert schema_validate_file(path, schema_name)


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


def test_pkg_src_files_generated_without_namespace(
    cutter_result_no_namespace, pkg_file_path: str
):
    """Check package contents with no namespaces."""
    src_path = cutter_result_no_namespace.project_path / "src/addon"
    path = src_path / pkg_file_path
    assert path.exists()
    assert path.is_file()


def test_pkg_src_files_generated_with_two_namespaces(
    cutter_result_two_namespaces, pkg_file_path: str
):
    """Check package contents with 2 namespaces."""
    src_path = cutter_result_two_namespaces.project_path / "src/foo/bar/baz"
    path = src_path / pkg_file_path
    assert path.exists()
    assert path.is_file()


def test_gitignore_entries(cutter_result, gitignore_entry: str):
    """Check if .gitignore contains required entries."""
    gitignore_path = cutter_result.project_path / ".gitignore"
    assert gitignore_path.exists()
    assert gitignore_path.is_file()
    content = gitignore_path.read_text()
    assert gitignore_entry in content
