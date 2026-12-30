const fs = require('fs');
const path = require('path');
const projectRootPath = __dirname;
const { AddonRegistry } = require('@plone/registry/addon-registry');

// Editor ESLint integrations do not run through `pnpm lint`, so they get
// neither VOLTOCONFIG (needed to register the add-on aliases) nor the NODE_PATH
// set by pnpm's `.bin/eslint` wrapper (needed to resolve hoisted packages).
const pnpmHoistedModules = path.join(
  projectRootPath,
  'node_modules/.pnpm/node_modules',
);
const nodePaths = (process.env.NODE_PATH || '')
  .split(path.delimiter)
  .filter(Boolean);
if (!nodePaths.includes(pnpmHoistedModules)) {
  process.env.NODE_PATH = [...nodePaths, pnpmHoistedModules].join(
    path.delimiter,
  );
  // Node reads NODE_PATH only at startup. The internal `_initPaths` reads it
  // again. It stays set, because the import resolver uses it while linting.
  require('module').Module._initPaths();
}

// VOLTOCONFIG is only set while the add-on registry is built. Volto's
// `.eslintrc.core.js` applies its editor-only rules when it is unset, and the
// editor's ESLint server is shared by every project open in the window.
function withVoltoConfig(callback) {
  const voltoConfig = process.env.VOLTOCONFIG;
  if (!voltoConfig) {
    process.env.VOLTOCONFIG = path.join(projectRootPath, 'volto.config.js');
  }
  try {
    return callback();
  } finally {
    if (voltoConfig === undefined) delete process.env.VOLTOCONFIG;
    else process.env.VOLTOCONFIG = voltoConfig;
  }
}

let coreLocation;
if (fs.existsSync(`${projectRootPath}/core`))
  coreLocation = `${projectRootPath}/core`;
else if (fs.existsSync(`${projectRootPath}/../../core`))
  coreLocation = `${projectRootPath}/../../core`;

const { registry } = withVoltoConfig(() =>
  AddonRegistry.init(`${coreLocation}/packages/volto`),
);

// Extends ESlint configuration for adding the aliases to `src` directories in Volto addons
const addonAliases = Object.keys(registry.packages).map((o) => [
  o,
  registry.packages[o].modulePath,
]);

module.exports = {
  extends: `${coreLocation}/packages/volto/.eslintrc`,
  rules: {
    'import/no-unresolved': 1,
  },
  settings: {
    'import/resolver': {
      alias: {
        map: [
          ['@plone/volto', `${coreLocation}/packages/volto/src`],
          ['@plone/volto-slate', `${coreLocation}/packages/volto-slate/src`],
          ['@plone/registry', `${coreLocation}/packages/registry/src`],
          [
            '{{ cookiecutter.__npm_package_name }}',
            './packages/{{ cookiecutter.frontend_addon_name }}/src',
          ],
          ...addonAliases,
        ],
        extensions: ['.js', '.jsx', '.ts', '.tsx', '.json'],
      },
    },
  },
};
