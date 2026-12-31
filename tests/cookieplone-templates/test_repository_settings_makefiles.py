import json
import os
import shutil
import subprocess

import pytest
from jinja2 import Environment, StrictUndefined

MAKEFILES = [
    "add-ons/monorepo/{{ cookiecutter.__folder_name }}/Makefile",
    "projects/monorepo/{{ cookiecutter.__folder_name }}/Makefile",
    "sub/addon_settings/{{ cookiecutter.__folder_name }}/backend/Makefile",
    "sub/addon_settings/{{ cookiecutter.__folder_name }}/frontend/Makefile",
    "sub/project_settings/{{ cookiecutter.__folder_name }}/backend/Makefile",
    "sub/project_settings/{{ cookiecutter.__folder_name }}/frontend/Makefile",
]


@pytest.mark.parametrize("makefile", MAKEFILES)
@pytest.mark.parametrize("scenario", ["valid", "failed", "empty"])
def test_repository_settings_makefile(templates_folder, tmp_path, makefile, scenario):
    template = (templates_folder / makefile).read_text()
    environment = Environment(  # noqa: S701
        undefined=StrictUndefined, keep_trailing_newline=True
    )
    rendered = environment.from_string(template).render(
        cookiecutter={
            "__container_registry_prefix_separator": "-",
            "__supported_versions_python": ["3.12"],
            "__devops_stack_name": "example",
            "__project_slug": "example",
            "__test_framework": "jest",
            "feature_headless": True,
            "github_organization": "example",
            "volto_version": "18",
        },
        versions={"cookiecutter_zope_instance": "3.1.0"},
    )
    rendered += (
        "\n.PHONY: test-settings\n"
        "test-settings:\n"
        '\t@printf "%s\\n" "$(call settings,name)" '
        '"$(call settings,frontend.name)" '
        '"$(call settings,backend.python_version)" '
        '"$(call settings,container_images_prefix)"\n'
    )
    (tmp_path / "Makefile").write_text(rendered)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for command in ("bash", "dirname", "realpath", "which", "find"):
        (bin_dir / command).symlink_to(shutil.which(command))
    (bin_dir / "uv").symlink_to(shutil.which("true"))
    (bin_dir / "node").symlink_to(shutil.which("node"))
    uvx = bin_dir / "uvx"
    uvx.write_text('#!/bin/bash\nprintf "%s" "$MOCK_SETTINGS"\nexit "$MOCK_STATUS"\n')
    uvx.chmod(0o755)
    settings = {
        "name": "example",
        "container_images_prefix": "registry/o'reilly",
        "frontend": {"name": "addon", "volto_version": "18.10.0"},
        "backend": {
            "name": "package",
            "code_path": "src/package",
            "python_version": "3.12",
            "base_package_version": "6.1.0",
        },
    }
    value = json.dumps(settings)
    if scenario == "failed":
        value = ""
    elif scenario == "empty":
        value = "  "
    env = {
        **os.environ,
        "PATH": str(bin_dir),
        "MOCK_SETTINGS": value,
        "MOCK_STATUS": "1" if scenario == "failed" else "0",
    }
    env.pop("REPOSITORY_SETTINGS", None)
    make = shutil.which("make")
    if make is None:
        pytest.fail("make executable not found")
    result = subprocess.run(  # noqa: S603
        [make, "--no-print-directory", "debug-settings", "test-settings"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if scenario == "valid":
        assert result.returncode == 0, result.stderr
        assert "6.1.0" in result.stdout
        assert "example\naddon\n3.12\nregistry/o'reilly\n" in result.stdout
        if "addon_settings" in makefile or "project_settings" in makefile:
            assert "registry/o'reilly-frontend" in result.stdout or (
                "registry/o'reilly-backend" in result.stdout
            )
    else:
        assert result.returncode != 0
        assert f"Unable to read repository settings in {tmp_path}" in result.stderr
