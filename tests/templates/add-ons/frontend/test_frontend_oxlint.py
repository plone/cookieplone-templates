"""Test the linter of the generated add-on."""

import json

import pytest


@pytest.mark.parametrize(
    "result,linter,present,absent,extension",
    [
        (
            "cutter_result_volto_19",
            "eslint",
            ".eslintrc.js",
            ".oxlintrc.json",
            "dbaeumer.vscode-eslint",
        ),
        (
            "cutter_result_volto_20",
            "oxlint",
            ".oxlintrc.json",
            ".eslintrc.js",
            "oxc.oxc-vscode",
        ),
    ],
)
def test_linter(request, result, linter, present, absent, extension):
    """Oxlint replaces ESLint in Volto 20."""
    path = request.getfixturevalue(result).project_path
    scripts = json.loads((path / "package.json").read_text())["scripts"]
    vscode = json.loads((path / ".vscode" / "extensions.json").read_text())
    settings = json.loads((path / ".vscode" / "settings.json").read_text())

    assert linter in scripts["lint"].split()
    assert linter in scripts["lint:fix"].split()
    assert (path / present).is_file()
    assert not (path / absent).exists()
    assert extension in vscode["recommendations"]
    assert ("eslint.workingDirectories" in settings) is (linter == "eslint")


def test_oxlint_extends_volto(cutter_result_volto_20):
    """The configuration extends the one of Volto."""
    path = cutter_result_volto_20.project_path / ".oxlintrc.json"
    config = json.loads(path.read_text())
    assert config["extends"] == ["./node_modules/@plone/volto/oxlint.base.json"]
