import { defineConfig } from 'vitest/config';
import voltoVitestConfig from '@plone/volto/vitest.config.mjs';
{%- if cookiecutter.volto_version < '20' %}
import path from 'path';
{%- endif %}

export default defineConfig({
  ...voltoVitestConfig,
{%- if cookiecutter.volto_version < '20' %}
  resolve: {
    alias: {
      '@plone/volto': path.resolve(__dirname, '../../core/packages/volto/src'), // Add paths accordingly
      // 'promise-file-reader': require.resolve('promise-file-reader') // Add to identify dependency from package
    },
  },
{%- endif %}
});
