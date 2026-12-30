"""Test cookiecutter generation with all features enabled."""

import json
import runpy
from pathlib import Path

import pytest
from cookiecutter import hooks
from cookiecutter.utils import work_in


def test_creation(cookies, template_path, context: dict):
    """Generated project should match provided value."""
    result = cookies.bake(extra_context=context, template=template_path)
    assert result.exception is None
    assert result.exit_code == 0
    assert result.project_path.name == "app"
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


@pytest.mark.parametrize(
    "file_path,text,expected",
    [
        [".eslintrc.js", "volto-addon", False],
        ["Makefile", "volto-addon", False],
        ["package.json", "volto-addon-dev", False],
        ["package.json", "project-dev", True],
        ["volto.config.js", "volto-addon", False],
    ],
)
def test_root_files_do_not_mention_addon(
    cutter_result, file_path: Path, text: str, expected: bool
):
    """Check if root files were generated and have no reference to the addon."""
    path = cutter_result.project_path / file_path
    assert path.exists()
    assert path.is_file()
    assert (text in path.read_text()) is expected


def test_project_reuses_addon_package_manager_issue491(
    cookies, template_path, context, volto_release, volto_package_json, monkeypatch
):
    """The project and its nested add-on must resolve the Volto tag only once."""

    def run_hook(script_path, cwd):
        # Keep the nested generator in the same process as the HTTP mock.
        with work_in(cwd):
            runpy.run_path(script_path, run_name="__main__")

    monkeypatch.setattr(hooks, "run_script", run_hook)
    result = cookies.bake(
        extra_context={**context, "volto_version": volto_release.version},
        template=template_path,
    )

    assert result.exception is None
    volto_package_json.assert_called_once()
    package = json.loads((result.project_path / "package.json").read_text())
    assert package["packageManager"] == volto_release.package_manager
    if volto_release.version.startswith(("18.", "19.0.")):
        assert package["pnpm"]["overrides"]["react-refresh"] == "^0.14.2"
        allowed = package["pnpm"].get("onlyBuiltDependencies", [])
        assert ("cypress" in allowed) is volto_release.version.startswith("19.")
    else:
        assert "pnpm" not in package
    makefile = (result.project_path / "Makefile").read_text()
    assert ("pnpm add --config" in makefile) is volto_release.version.startswith("20.")
