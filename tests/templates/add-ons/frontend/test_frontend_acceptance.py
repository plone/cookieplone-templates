"""Test the acceptance tests setup of the generated add-on."""

import json

CYPRESS_FILES = ("cypress.config.js", "cypress/tests/example.cy.js")
PLAYWRIGHT_FILES = ("playwright.config.ts", "acceptance/tests/example.test.ts")


def test_cypress_before_volto_20(cutter_result_volto_19):
    """Volto 19 has the acceptance tests in Cypress."""
    path = cutter_result_volto_19.project_path
    package = json.loads((path / "package.json").read_text())

    assert all((path / name).is_file() for name in CYPRESS_FILES)
    assert not (path / "playwright.config.ts").exists()
    assert not (path / "acceptance").exists()
    assert "@playwright/test" not in package["devDependencies"]
    assert "playwright test" not in (path / "Makefile").read_text()


def test_playwright_in_volto_20(cutter_result_volto_20):
    """Volto 20 has the acceptance tests in Playwright, with Volto's version."""
    path = cutter_result_volto_20.project_path
    package = json.loads((path / "package.json").read_text())

    assert all((path / name).is_file() for name in PLAYWRIGHT_FILES)
    assert package["devDependencies"]["@playwright/test"] == "catalog:"


def test_no_cypress_in_volto_20(cutter_result_volto_20):
    """Volto 20 doesn't ship Cypress, so no generated file mentions it."""
    path = cutter_result_volto_20.project_path
    generated = [
        item for item in path.rglob("*") if ".git" not in item.relative_to(path).parts
    ]

    assert not [item for item in generated if "cypress" in item.name.lower()]
    assert not [
        item
        for item in generated
        if item.is_file() and b"cypress" in item.read_bytes().lower()
    ]
