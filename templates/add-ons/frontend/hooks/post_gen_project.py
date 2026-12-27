"""Post generation hook."""

import json
from collections import OrderedDict
from pathlib import Path

from cookieplone import generator
from cookieplone.utils import files
from cookieplone.utils.subtemplates import run_subtemplates

context: OrderedDict = {{cookiecutter}}
versions: dict | OrderedDict = {{versions}}

DOCUMENTATION_STARTER_REMOVE = [
    ".github",
    ".git",
]

TEMPLATES_FOLDER = "templates"

LIGHT_APP_FILES = ["babel.config.js", "razzle.config.js", "public", "src"]


def remove_conditional_files(context, output_dir):
    if context["__test_framework"] == "jest":
        (
            output_dir
            / "packages"
            / context["frontend_addon_name"]
            / "vitest.config.mjs"
        ).unlink()
    else:
        (output_dir / "jest-addon.config.js").unlink()

    # Playwright replaces Cypress in Volto 20
    if context["volto_version"] >= "20":
        files.remove_files(output_dir, ["cypress", "cypress.config.js"])
    else:
        files.remove_files(output_dir, ["acceptance", "playwright.config.ts"])

    # Volto 20 projects are a light app on the released packages, with Volto in
    # core/ as an option. Older versions are built from a core/ checkout.
    if context["volto_version"] >= "20":
        # Only repoplone's record of the Volto version: `mrs-developer`, used for
        # other add-ons, must not check out core/ and switch the overlay on.
        mrs_developer = output_dir / "mrs.developer.json"
        data = json.loads(mrs_developer.read_text())
        data["core"]["develop"] = False
        mrs_developer.write_text(json.dumps(data, indent=2) + "\n")

        # The types of the released @plone/volto need no path into core/
        tsconfig = (
            output_dir / "packages" / context["frontend_addon_name"] / "tsconfig.json"
        )
        lines = tsconfig.read_text().splitlines(keepends=True)
        tsconfig.write_text(
            "".join(line for line in lines if '"@plone/volto/*"' not in line)
        )

    if context["volto_version"] < "20":
        files.remove_files(output_dir, LIGHT_APP_FILES)

    if context["volto_version"] < "19":
        (output_dir / ".pnpmfile.cjs").unlink()

    # Oxlint replaces ESLint in Volto 20
    if context["volto_version"] >= "20":
        (output_dir / ".eslintrc.js").unlink()
    else:
        (output_dir / ".oxlintrc.json").unlink()


def generate_docs_starter(context, output_dir):
    """Generate documentation scaffold"""

    folder_name = "docs"
    generator.generate_subtemplate(
        f"{TEMPLATES_FOLDER}/docs/starter",
        output_dir,
        folder_name,
        context,
        DOCUMENTATION_STARTER_REMOVE,
        global_versions=versions,
    )


def generate_ci_gh_frontend_addon(context, output_dir):
    """Generate GitHub CI."""

    ci_context = OrderedDict({
        "npm_package_name": context["__npm_package_name"],
        "node_version": context["__node_version"],
        "volto_version": context["volto_version"],
        "__cookieplone_repository_path": context["__cookieplone_repository_path"],
    })
    generator.generate_subtemplate(
        f"{TEMPLATES_FOLDER}/ci/gh_frontend_addon",
        output_dir,
        ".github",
        ci_context,
        global_versions=versions,
    )


def generate_ide_vscode(context, output_dir):
    """Generate VS Code configuration."""

    vscode_context = OrderedDict({
        "backend_path": "",
        "frontend_path": "./",
        "frontend_linter": "oxlint" if context["volto_version"] >= "20" else "eslint",
        "ansible_path": "",
        "__cookieplone_repository_path": context["__cookieplone_repository_path"],
    })
    generator.generate_subtemplate(
        f"{TEMPLATES_FOLDER}/ide/vscode",
        output_dir,
        ".vscode",
        vscode_context,
        global_versions=versions,
    )


SUBTEMPLATE_HANDLERS = {
    "docs/starter": generate_docs_starter,
    "ci/gh_frontend_addon": generate_ci_gh_frontend_addon,
    "ide/vscode": generate_ide_vscode,
}


def main():
    """Final fixes."""
    output_dir = Path().cwd()

    # {{ cookiecutter.__cookieplone_subtemplates }}
    run_subtemplates(
        context, output_dir, handlers=SUBTEMPLATE_HANDLERS, global_versions=versions
    )

    remove_conditional_files(context, output_dir)


if __name__ == "__main__":
    main()
