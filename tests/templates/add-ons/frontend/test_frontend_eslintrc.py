"""Test the generated .eslintrc.js, loaded the way editors do (issue #504).

Editor ESLint integrations load ``.eslintrc.js`` as a library, so they get
neither ``VOLTOCONFIG`` (set by the ``lint`` script) nor ``NODE_PATH`` (set by
pnpm's ``.bin/eslint`` wrapper). The config must work without them.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

# Stand-in for @plone/registry, recording the environment seen by `init`.
FAKE_ADDON_REGISTRY = """
exports.AddonRegistry = {
  init() {
    global.__initEnv = { VOLTOCONFIG: process.env.VOLTOCONFIG };
    return { registry: { packages: {} } };
  },
};
"""

LOADER = """
require(process.argv[1]);
console.log(JSON.stringify({
  initEnv: global.__initEnv,
  VOLTOCONFIG: process.env.VOLTOCONFIG,
  NODE_PATH: process.env.NODE_PATH,
}));
"""


@pytest.fixture(scope="module")
def project_copy(cutter_result, tmp_path_factory) -> Path:
    """Copy of the generated .eslintrc.js next to a fake @plone/registry."""
    root = tmp_path_factory.mktemp("eslintrc")
    shutil.copy(cutter_result.project_path / ".eslintrc.js", root / ".eslintrc.js")
    registry = root / "node_modules" / "@plone" / "registry"
    registry.mkdir(parents=True)
    (registry / "addon-registry.js").write_text(FAKE_ADDON_REGISTRY)
    return root


@pytest.fixture(scope="session")
def node() -> str:
    """Path to the node executable, used to load .eslintrc.js."""
    path = shutil.which("node")
    if path is None:
        pytest.skip("node is required to load .eslintrc.js")
    return path


@pytest.fixture
def load_eslintrc(node, project_copy):
    """Load .eslintrc.js in a clean node process and report the environment."""

    def func(**env_overrides: str) -> dict:
        env = {
            k: v for k, v in os.environ.items() if k not in ("VOLTOCONFIG", "NODE_PATH")
        }
        env.update(env_overrides)
        # The command only uses node from PATH, constants from this module and
        # a tmp path.
        result = subprocess.run(  # noqa: S603
            [node, "-e", LOADER, str(project_copy / ".eslintrc.js")],
            cwd=project_copy,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    return func


@pytest.fixture
def pnpm_hoisted_modules(project_copy) -> str:
    """Folder where pnpm hoists the dependencies of the project."""
    return str(project_copy / "node_modules" / ".pnpm" / "node_modules")


def test_eslintrc_defaults_voltoconfig_before_registry_init_issue_504(
    project_copy, load_eslintrc
):
    """VOLTOCONFIG defaults to the project's volto.config.js when not set."""
    expected = str(project_copy / "volto.config.js")
    result = load_eslintrc()
    assert result["initEnv"]["VOLTOCONFIG"] == expected


def test_eslintrc_keeps_existing_voltoconfig_issue_504(load_eslintrc):
    """An already set VOLTOCONFIG (as in `pnpm lint`) is left untouched."""
    result = load_eslintrc(VOLTOCONFIG="/custom/volto.config.js")
    assert result["initEnv"]["VOLTOCONFIG"] == "/custom/volto.config.js"


def test_eslintrc_unsets_default_voltoconfig_after_registry_init_issue_504(
    load_eslintrc,
):
    """The default VOLTOCONFIG is only set while the add-on registry is built.

    Volto's ``.eslintrc.core.js`` applies its editor-only rules when VOLTOCONFIG
    is unset, and the editor's ESLint server process is shared by every project
    open in the window.
    """
    result = load_eslintrc()
    assert "VOLTOCONFIG" not in result


def test_eslintrc_adds_pnpm_hoisted_modules_to_node_path_issue_504(
    pnpm_hoisted_modules, load_eslintrc
):
    """The pnpm hoisted node_modules is added to NODE_PATH when missing."""
    result = load_eslintrc()
    assert pnpm_hoisted_modules in result["NODE_PATH"].split(os.pathsep)


def test_eslintrc_does_not_duplicate_pnpm_hoisted_modules_issue_504(
    pnpm_hoisted_modules, load_eslintrc
):
    """NODE_PATH already set by pnpm's wrapper keeps a single hoisted entry."""
    node_path = os.pathsep.join(["/other", pnpm_hoisted_modules])
    result = load_eslintrc(NODE_PATH=node_path)
    assert result["NODE_PATH"].split(os.pathsep) == ["/other", pnpm_hoisted_modules]
