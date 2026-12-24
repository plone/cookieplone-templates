"""Test what changes in an add-on generated for Volto 20."""

import json

import pytest
import yaml


@pytest.fixture(scope="module")
def volto_19(cutter_result_volto_19):
    return cutter_result_volto_19.project_path


@pytest.fixture(scope="module")
def volto_20(cutter_result_volto_20):
    return cutter_result_volto_20.project_path


def test_pnpm_plugin_version(volto_20):
    """The pnpm plugin has the settings of the same Volto major version."""
    workspace = yaml.safe_load((volto_20 / "pnpm-workspace.yaml").read_text())
    assert workspace["configDependencies"] == {
        "@plone/pnpm-plugin-volto": "^20.0.0-alpha.0"
    }


def test_vite_from_volto_catalog(volto_19, volto_20):
    """Vitest 5 has Vite as a peer dependency."""

    def dev_dependencies(path):
        package = path / "packages" / "volto-addon" / "package.json"
        return json.loads(package.read_text())["devDependencies"]

    assert dev_dependencies(volto_20)["vite"] == "catalog:"
    assert "vite" not in dev_dependencies(volto_19)


def test_storybook_11(volto_19, volto_20):
    """Volto 20 has Storybook 11, without `@storybook/addon-essentials`."""
    config_19 = (volto_19 / ".storybook" / "main.js").read_text()
    config_20 = (volto_20 / ".storybook" / "main.js").read_text()

    assert "'@storybook/addon-essentials'" in config_19
    assert "babelRule.include" in config_19
    assert "@storybook/addon-essentials" not in config_20
    assert "resolveFromVolto('@storybook/addon-docs')" in config_20
    assert "babelRule.include" not in config_20


def test_shared_packages_from_npm(volto_19, volto_20):
    """Volto 20 installs the packages shared with Aurora from npm.

    There's nothing left to build in ``core`` before starting Volto.
    """

    def load(path):
        root = json.loads((path / "package.json").read_text())
        addon = json.loads(
            (path / "packages" / "volto-addon" / "package.json").read_text()
        )
        return root, addon

    for path, version in ((volto_19, "workspace:*"), (volto_20, "catalog:")):
        root, addon = load(path)
        assert root["dependencies"]["@plone/registry"] == version
        assert addon["devDependencies"]["@plone/registry"] == version
        assert addon["devDependencies"]["@plone/types"] == version
        assert root["dependencies"]["@plone/volto"] == "workspace:*"
        assert ("build:deps" in root["scripts"]) is (path == volto_19)
        assert ("build-deps" in (path / "Makefile").read_text()) is (path == volto_19)
        assert ("packages/registry/src" in (path / ".eslintrc.js").read_text()) is (
            path == volto_19
        )
