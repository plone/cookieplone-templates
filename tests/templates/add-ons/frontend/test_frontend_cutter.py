"""Test cookiecutter generation with all features enabled."""

import json
from unittest.mock import Mock

import pytest
import yaml

GITHUB_ACTIONS = [
    ".github/workflows/changelog.yml",
    ".github/workflows/config.yml",
    ".github/workflows/main.yml",
]

GITHUB_INSTRUCTIONS = [
    ".github/instructions/docs.instructions.md",
    ".github/instructions/volto.instructions.md",
]

VSCODE_SETTINGS = [
    ".vscode/extensions.json",
    ".vscode/launch.json",
    ".vscode/settings.json",
]


ROOT_FILES = [
    *GITHUB_ACTIONS,
    *GITHUB_INSTRUCTIONS,
    *VSCODE_SETTINGS,
    ".storybook/main.js",
    ".storybook/preview.jsx",
    "cypress/support/commands.js",
    "cypress/support/e2e.js",
    "cypress/tests/.gitkeep",
    "cypress/tests/example.cy.js",
    "cypress/.gitkeep",
    ".eslintrc.js",
    ".gitignore",
    ".npmignore",
    ".npmrc",
    ".prettierignore",
    ".prettierrc",
    ".stylelintrc",
    "cypress.config.js",
    "jest-addon.config.js",
    "Makefile",
    "mrs.developer.json",
    "package.json",
    "pnpm-workspace.yaml",
    "README.md",
    "volto.config.js",
]


PKG_SRC_FILES = [
    ".gitignore",
    ".release-it.json",
    "babel.config.js",
    "CHANGELOG.md",
    "locales/de/LC_MESSAGES/volto.po",
    "locales/en/LC_MESSAGES/volto.po",
    "locales/es/LC_MESSAGES/volto.po",
    "locales/pt_BR/LC_MESSAGES/volto.po",
    "locales/volto.pot",
    "news/.gitkeep",
    "package.json",
    "src/components/.gitkeep",
    "src/config/settings.ts",
    "src/index.ts",
    "towncrier.toml",
    "tsconfig.json",
]


def test_creation(cookies, template_path, context: dict):
    """Generated project should match provided value."""
    result = cookies.bake(extra_context=context, template=template_path)
    assert result.exception is None
    assert result.exit_code == 0
    assert result.project_path.name == context["frontend_addon_name"]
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
    "file_path",
    ROOT_FILES,
)
def test_root_files_generated(cutter_result, file_path):
    """Check if root files were generated."""
    path = cutter_result.project_path / file_path
    assert path.exists()
    assert path.is_file()


@pytest.mark.parametrize("file_path", PKG_SRC_FILES)
def test_pkg_src_files_generated(cutter_result, file_path: str):
    """Check if package files were generated."""
    package_name = cutter_result.context["frontend_addon_name"]
    src_path = cutter_result.project_path / "packages" / package_name
    path = src_path / file_path
    assert path.exists()
    assert path.is_file()


@pytest.mark.parametrize(
    "file_path,schema_name",
    [
        [".github/workflows/changelog.yml", "github-workflow"],
        [".github/workflows/config.yml", "github-workflow"],
        [".github/workflows/main.yml", "github-workflow"],
        ["package.json", "package"],
        ["packages/volto-addon/package.json", "package"],
        ["packages/volto-addon/tsconfig.json", "tsconfig"],
    ],
)
def test_json_schema(
    cutter_result, schema_validate_file, file_path: str, schema_name: str
):
    path = cutter_result.project_path / file_path
    assert schema_validate_file(path, schema_name)


def test_release_it_settings(cutter_result):
    """Test .release-it.json settings are correct."""
    frontend_folder = cutter_result.project_path
    filename = "packages/volto-addon/.release-it.json"
    path = frontend_folder / filename
    data = json.loads(path.read_text())
    assert data["github"]["release"] is True
    assert data["npm"]["publish"] is False
    assert data["plonePrePublish"]["publish"] is True


@pytest.fixture(scope="module")
def cutter_result_volto_19(template_path, cookies_module, context):
    """Cookiecutter result for Volto 19."""
    return cookies_module.bake(
        extra_context={**context, "volto_version": "19.9.0"},
        template=template_path,
    )


def test_pnpm_12_configuration(cutter_result_volto_19):
    """Volto 19 uses pnpm 12 and gets its settings from the pnpm plugin."""
    project_path = cutter_result_volto_19.project_path
    package = json.loads((project_path / "package.json").read_text())
    workspace = yaml.safe_load((project_path / "pnpm-workspace.yaml").read_text())
    npmrc = (project_path / ".npmrc").read_text()

    assert package["packageManager"] == "pnpm@12.30.1"
    assert "pnpm" not in package
    assert workspace["configDependencies"] == {"@plone/pnpm-plugin-volto": "^19.9.0"}
    assert workspace["minimumReleaseAgeExclude"] == ["@plone/pnpm-plugin-volto"]
    assert "public-hoist-pattern" not in npmrc


def test_pnpm_override_for_volto_19_9_0_issue491(
    cookies, template_path, context, monkeypatch
):
    """Volto 19.9.0 uses pnpm 12 even though its release tag declares pnpm 10."""
    response = Mock()
    response.json.return_value = {"packageManager": "pnpm@10.34.9"}
    monkeypatch.setattr("requests.get", Mock(return_value=response))
    result = cookies.bake(
        extra_context={
            **context,
            "volto_version": "19.9.0",
            "initialize_ci": False,
            "initialize_documentation": False,
        },
        template=template_path,
    )
    assert result.exception is None
    package = json.loads((result.project_path / "package.json").read_text())
    assert package["packageManager"] == "pnpm@12.30.1"


@pytest.mark.parametrize(
    "volto_version,legacy,build_lists",
    [
        ("18.10.0", True, False),
        ("19.0.0-alpha.1", True, True),
        ("19.8.3", True, True),
        ("19.9.0", False, False),
        ("19.10.0", False, False),
        ("20.0.0", False, False),
    ],
)
def test_pnpm_settings_follow_volto_version(
    cookies, template_path, context, volto_version, legacy, build_lists
):
    result = cookies.bake(
        extra_context={
            **context,
            "volto_version": volto_version,
            "initialize_ci": False,
            "initialize_documentation": False,
        },
        template=template_path,
    )
    assert result.exception is None
    project = result.project_path
    package = json.loads((project / "package.json").read_text())
    workspace = yaml.safe_load((project / "pnpm-workspace.yaml").read_text())
    npmrc = (project / ".npmrc").read_text()
    makefile = (project / "Makefile").read_text()
    assert ("pnpm" in package) is legacy
    if legacy:
        # pnpm 10 skips build scripts that are not allowed.
        pnpm = package["pnpm"]
        assert ("ignoredBuiltDependencies" in pnpm) is build_lists
        assert ("onlyBuiltDependencies" in pnpm) is build_lists
        if build_lists:
            assert pnpm["ignoredBuiltDependencies"] == ["@parcel/watcher"]
            assert {"cypress", "esbuild", "lightningcss-cli"} <= set(
                pnpm["onlyBuiltDependencies"]
            )
    assert ("public-hoist-pattern[]=*eslint*" in npmrc) is legacy
    assert ("configDependencies" in workspace) is not legacy
    assert ('pnpm add --config "@plone/pnpm-plugin-volto@^$$version"' in makefile) is (
        not legacy
    )


def test_pnpm_9_configuration(cutter_result):
    """Volto 18 keeps pnpm 9 and its settings in package.json and .npmrc."""
    project_path = cutter_result.project_path
    package = json.loads((project_path / "package.json").read_text())
    workspace = yaml.safe_load((project_path / "pnpm-workspace.yaml").read_text())
    npmrc = (project_path / ".npmrc").read_text()

    assert package["packageManager"] == "pnpm@9.15.9"
    assert package["pnpm"]["overrides"]["react-refresh"] == "^0.14.2"
    assert "configDependencies" not in workspace
    assert "public-hoist-pattern[]=*eslint*" in npmrc
