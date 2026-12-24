"""Test that Volto 20 projects don't build the packages that come from npm."""

import re

import pytest

FILES = ("frontend/Makefile", "frontend/Dockerfile")
BUILD_STEPS = re.compile(
    r"build-deps|build:deps|core/packages/registry|packages/registry/src"
)


@pytest.mark.parametrize(
    "volto_version,expected", [("19.9.0", True), ("20.0.0-alpha.0", False)]
)
def test_build_deps(cookies_module, template_path, context, volto_version, expected):
    """Volto 19 builds the shared packages in ``core``, and Volto 20 doesn't."""
    result = cookies_module.bake(
        extra_context={
            **context,
            "feature_headless": True,
            "volto_version": volto_version,
        },
        template=template_path,
    )
    assert result.exit_code == 0
    for filename in FILES:
        content = (result.project_path / filename).read_text()
        assert bool(BUILD_STEPS.search(content)) is expected, filename
