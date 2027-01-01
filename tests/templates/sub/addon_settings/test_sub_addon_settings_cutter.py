"""Test cookiecutter generation with all features enabled."""

import json

import pytest


def test_creation(cookies, template_path, context: dict):
    """Generated project should match provided value."""
    result = cookies.bake(extra_context=context, template=template_path)
    assert result.exception is None
    assert result.exit_code == 0
    assert result.project_path.name == "collective-addon"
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


GENERATED_FILES = [
    "backend/.dockerignore",
    "backend/Dockerfile.acceptance",
    "backend/Dockerfile",
    "backend/Makefile",
    "backend/scripts/create_site.py",
    "backend/src/packagename/locales/__init__.py",
    "backend/src/packagename/locales/de/LC_MESSAGES/collective.addon.po",
    "backend/src/packagename/locales/en/LC_MESSAGES/collective.addon.po",
    "backend/src/packagename/locales/es/LC_MESSAGES/collective.addon.po",
    "backend/src/packagename/locales/it/LC_MESSAGES/collective.addon.po",
    "backend/src/packagename/locales/pt_BR/LC_MESSAGES/collective.addon.po",
    "backend/src/packagename/locales/collective.addon.pot",
    "backend/src/packagename/locales/__main__.py",
    "backend/src/packagename/profiles/default/registry/.gitkeep",
    "backend/src/packagename/profiles/initial/metadata.xml",
    "backend/src/packagename/setuphandlers/examplecontent/.gitkeep",
    "backend/src/packagename/setuphandlers/examplecontent/content/__metadata__.json",
    "backend/src/packagename/setuphandlers/examplecontent/content/a58ccead718140c1baa98d43595fc3e6/data.json",
    "backend/src/packagename/setuphandlers/examplecontent/content/a58ccead718140c1baa98d43595fc3e6/image/plone-foundation.png",
    "backend/src/packagename/setuphandlers/examplecontent/content/a720393b3c0240e5bd27c43fcd2cfd1e/data.json",
    "backend/src/packagename/setuphandlers/examplecontent/content/plone_site_root/data.json",
    "backend/src/packagename/setuphandlers/examplecontent/principals.json",
    "backend/src/packagename/setuphandlers/examplecontent/redirects.json",
    "backend/src/packagename/setuphandlers/examplecontent/relations.json",
    "backend/src/packagename/setuphandlers/examplecontent/translations.json",
    "backend/src/packagename/setuphandlers/initial.py",
    "frontend/.dockerignore",
    "frontend/Dockerfile",
    "frontend/Makefile",
    "frontend/packages/volto-collective-addon/src/config/settings.ts",
]


@pytest.mark.parametrize("file_path", GENERATED_FILES)
def test_created_files(cutter_result, file_path: str):
    path = (cutter_result.project_path / file_path).resolve()
    assert path.exists()
    assert path.is_file()


@pytest.mark.parametrize(
    "file_path", [f for f in GENERATED_FILES if f.endswith(".json")]
)
def test_json_files_are_valid(cutter_result, file_path: str):
    path = (cutter_result.project_path / file_path).resolve()
    result = json.loads(path.read_text())
    assert isinstance(result, dict | list)


def test_frontend_dockerfile_prunes_dev_dependencies(cutter_result):
    path = (cutter_result.project_path / "frontend/Dockerfile").resolve()
    content = path.read_text()
    assert "pnpm prune --prod" in content
    assert "CI=1 pnpm install --prod" not in content


def test_frontend_dockerfile_installs_pnpm_of_package_json_issue491(cutter_result):
    """Test frontend/Dockerfile caches the pnpm of the frontend's package.json (#491).

    The version is not repeated in the Dockerfile, so it is always the one of the
    ``packageManager`` that runs the add-on in the image.
    """
    content = (cutter_result.project_path / "frontend/Dockerfile").read_text()
    assert "CI=1 corepack install" in content
    assert "corepack prepare" not in content


@pytest.mark.parametrize(
    "volto_version,plugin",
    [("19.8.0", False), ("19.9.0", True), ("19.10.0", True)],
)
def test_frontend_makefile_uses_plugin_at_volto_19_9(
    cookies, template_path, context, volto_version, plugin
):
    result = cookies.bake(
        extra_context={**context, "volto_version": volto_version},
        template=template_path,
    )
    assert result.exception is None
    content = (result.project_path / "frontend/Makefile").read_text()
    assert ("pnpm add --config" in content) is plugin
