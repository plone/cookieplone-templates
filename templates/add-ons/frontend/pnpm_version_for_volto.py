"""Jinja filter for resolving the pnpm version declared by a Volto release."""

import re

import requests
from cookiecutter.utils import simple_filter
from cookieplone import settings
from cookieplone.utils import console
from packaging.version import Version
from requests import RequestException

PACKAGE_JSON_URL = (
    "https://raw.githubusercontent.com/plone/volto/refs/tags/{tag}/package.json"
)
SEMVER = r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
VOLTO_TAG = re.compile(SEMVER)
# Corepack can append an integrity hash to the version.
PNPM = re.compile(rf"pnpm@(?P<version>{SEMVER})(?:\+\S+)?")


@simple_filter
def volto_uses_pnpm_plugin(volto_version: str) -> bool:
    """Return whether this Volto release uses the pnpm plugin."""
    return Version(volto_version) >= Version("19.9.0")


@simple_filter
def pnpm_version_for_volto(volto_version: str, default: str) -> str:
    """Return the pnpm version declared at the selected Volto tag, or the fallback."""
    # Projects switched to pnpm 12 in 19.9.0, but the repository switched
    # after the tag was cut (https://github.com/plone/volto/pull/8629).
    if volto_version == "19.9.0":
        return "12.30.1"
    if not isinstance(volto_version, str) or not VOLTO_TAG.fullmatch(volto_version):
        console.warning(f"Not a Volto release tag. Using pnpm {default}.")
        return default
    try:
        response = requests.get(
            PACKAGE_JSON_URL.format(tag=volto_version),
            timeout=settings.REQUESTS_TIMEOUT,
        )
        response.raise_for_status()
        package = response.json()
    except (RequestException, ValueError):
        console.warning(
            f"Could not read package.json for Volto {volto_version}. "
            f"Using pnpm {default}."
        )
        return default
    manager = package.get("packageManager") if isinstance(package, dict) else None
    if isinstance(manager, str) and (match := PNPM.fullmatch(manager)):
        return match["version"]
    console.warning(f"Volto {volto_version} does not pin pnpm. Using pnpm {default}.")
    return default
