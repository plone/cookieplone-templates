{%- if cookiecutter.volto_version >= '20' -%}
// The pnpm catalog of Volto: the versions of the `@plone/*` packages and the
// tools that go with the version of `@plone/pnpm-plugin-volto` in the
// `configDependencies` of `pnpm-workspace.yaml`. pnpm installs config dependencies before it loads
// this file. A version in the `catalog` of `pnpm-workspace.yaml` wins over the
// one of Volto.
//
// The core overlay: develop against an unreleased Volto.
//
// Without a `core/` folder, the overlay does nothing, and the app installs the
// released `@plone/*` packages of the lock file.
//
// With a checkout of the Volto repository in `core/`, which `make core`
// creates, `pnpm install` links every `@plone/*` package of the app and the
// add-ons, and of their dependencies, to the one in `core/packages`, through
// the `core/packages/*` entry of `pnpm-workspace.yaml`. The versions of the
// checkout's catalog replace those of the released catalog, unless this
// repository's catalog sets them. The lock file stays as it is: it keeps the
// released packages for everybody else, and a frozen install, as in CI or in
// the Docker image, refuses the overlay. Run `make remove-core` to use the
// released packages again.
const fs = require('fs');
const path = require('path');

const volto = require('./node_modules/.pnpm-config/@plone/pnpm-plugin-volto/catalog.cjs');

const coreDir = path.join(__dirname, 'core');
const corePackagesDir = path.join(coreDir, 'packages');
const hasCore = fs.existsSync(
  path.join(corePackagesDir, 'volto', 'package.json'),
);

function readJSON(file) {
  return JSON.parse(fs.readFileSync(file, 'utf-8'));
}

// The public packages of the checkout.
function corePackageNames() {
  return fs
    .readdirSync(corePackagesDir)
    .map((dir) => path.join(corePackagesDir, dir, 'package.json'))
    .filter((file) => fs.existsSync(file))
    .map(readJSON)
    .filter((pkg) => pkg.name && !pkg.private)
    .map((pkg) => pkg.name);
}

module.exports = {
  hooks: {
    updateConfig(config) {
      if (!hasCore) return volto.hooks.updateConfig(config);
      config.lockfile = false;
      const catalogFile = path.join(coreDir, 'catalog.json');
      if (fs.existsSync(catalogFile)) {
        config.catalogs ??= {};
        config.catalogs.default = {
          ...readJSON(catalogFile),
          ...config.catalogs.default,
        };
      }
      config.overrides ??= {};
      for (const name of corePackageNames()) {
        config.overrides[name] = 'workspace:*';
      }
      return volto.hooks.updateConfig(config);
    },
  },
};
{%- else -%}
/* eslint-disable */
const fs = require('fs');
const path = require('path');

const catalogPath = path.resolve(__dirname, 'core/catalog.json');
let catalog = {};
if (fs.existsSync(catalogPath)) {
  const catalogData = fs.readFileSync(catalogPath, 'utf-8');
  catalog = JSON.parse(catalogData);
} else {
  console.error('Catalog file does not exist at:', catalogPath);
}

module.exports = {
  hooks: {
    updateConfig(config) {
      if (config.catalogs) {
        config.catalogs.default ??= catalog;
      }
      return config;
    },
  },
};
{%- endif %}
