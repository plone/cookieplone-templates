"""Test the Node.js version of the templates with a Volto frontend."""

import json
from pathlib import Path

import pytest
from cookieplone.filters import node_version_for_volto
from jinja2 import Environment

ROOT = Path(__file__).parent.parent.parent
TEMPLATES = (
    "add-ons/frontend",
    "add-ons/monorepo",
    "projects/monorepo",
    "projects/volto_nick",
    "sub/addon_settings",
    "sub/project_settings",
)


def find_key(data, key: str):
    """Return the first value of a key, at any level of the configuration."""
    if isinstance(data, dict):
        if key in data:
            return data[key]
        data = list(data.values())
    if isinstance(data, list):
        for item in data:
            if (value := find_key(item, key)) is not None:
                return value
    return None


@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize(
    "volto_version,expected",
    (
        ("18.36.0", "22"),
        ("19.9.0", "24"),
        ("20.0.0-alpha.0", "26"),
        ("20.0.0", "26"),
    ),
)
def test_node_version(template: str, volto_version: str, expected: str):
    """Volto 20 uses Node.js 26."""
    config = json.loads(
        (ROOT / "templates" / template / "cookieplone.json").read_text()
    )
    environment = Environment(autoescape=True, extensions=[node_version_for_volto])

    default = environment.from_string(find_key(config, "__node_version")["default"])

    assert default.render(cookiecutter={"volto_version": volto_version}) == expected
