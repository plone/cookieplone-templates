"""Jinja filter for the Volto pnpm plugin version boundary."""

from cookiecutter.utils import simple_filter
from packaging.version import Version


@simple_filter
def volto_uses_pnpm_plugin(volto_version: str) -> bool:
    """Return whether this Volto release uses the pnpm plugin."""
    return Version(volto_version) >= Version("19.9.0")
