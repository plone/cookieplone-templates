// The pnpm catalog of Plone Aurora: the versions of the `@plone/*` packages,
// React, React Router and the tools that go with the version of `@plone/aurora`
// in the `configDependencies` of `pnpm-workspace.yaml`. pnpm installs config
// dependencies before it loads this file. A version in the `catalog` of
// `pnpm-workspace.yaml` wins over the one of Plone Aurora.
module.exports = require('./node_modules/.pnpm-config/@plone/aurora/pnpmfile.cjs');
