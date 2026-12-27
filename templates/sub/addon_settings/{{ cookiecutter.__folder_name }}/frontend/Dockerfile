# syntax=docker/dockerfile:1
{%- if cookiecutter.volto_version >= '20' %}
# A light app on the released Volto packages: no core checkout, no builder image.
ARG NODE_VERSION=26
FROM node:${NODE_VERSION}-slim AS builder

RUN npm install -g pnpm@{{ cookiecutter.__version_pnpm }}
WORKDIR /app
RUN chown node:node /app
USER node

# The app and its add-ons in `packages/`, without what `.dockerignore` lists.
COPY --chown=node . /app/

RUN <<EOT
    set -e
    # Keep pnpm from asking to recreate `node_modules`: there's no TTY here.
    export CI=true
    pnpm install --frozen-lockfile
    pnpm build
    pnpm prune --prod
EOT

FROM node:${NODE_VERSION}-slim

LABEL maintainer="{{ cookiecutter.author }} <{{ cookiecutter.email }}>" \
      org.label-schema.name="{{ cookiecutter.project_slug }}-frontend" \
      org.label-schema.description="{{ cookiecutter.title }} frontend image." \
      org.label-schema.vendor="{{ cookiecutter.author }}"

COPY --from=builder --chown=node /app/ /app/
WORKDIR /app
USER node
ENV NODE_ENV=production
EXPOSE 3000
CMD ["node", "build/server.js"]
{%- else %}
ARG VOLTO_VERSION=latest
FROM plone/frontend-builder:${VOLTO_VERSION} AS builder

COPY --chown=node packages/{{cookiecutter.__frontend_addon_name}} /app/packages/{{cookiecutter.__frontend_addon_name}}
# Copy the project's own package.json as-is, not merged into the image's one.
# It matches the project's pnpm-lock.yaml, and its packageManager sets the
# pnpm version that installs and builds the project, not the image's one.
COPY --chown=node volto.config.js package.json mrs.developer.json pnpm-workspace.yaml pnpm-lock.yaml /app/

RUN --mount=type=cache,id=pnpm,target=/app/.pnpm-store,uid=1000 <<EOT
    set -e
    # Keep pnpm from asking to recreate the image's node_modules, when the
    # project uses another pnpm version: there's no TTY here.
    export CI=true
    pnpm dlx mrs-developer missdev --no-config --fetch-https
    pnpm install --frozen-lockfile
{%- if cookiecutter.volto_version < '20' %}
    pnpm build:deps
{%- endif %}
    pnpm build
    # Remove devDependencies from node_modules/.pnpm before copying to runtime
    pnpm prune --prod
EOT

FROM plone/frontend-prod-config:${VOLTO_VERSION}

LABEL maintainer="{{ cookiecutter.author }} <{{ cookiecutter.email }}>" \
      org.label-schema.name="{{ cookiecutter.project_slug }}-frontend" \
      org.label-schema.description="{{ cookiecutter.title }} frontend image." \
      org.label-schema.vendor="{{ cookiecutter.author }}"

COPY --from=builder /app/ /app/

RUN <<EOT
    set -e
    CI=1 npm i -g corepack@latest && corepack enable pnpm
    CI=1 corepack prepare pnpm@{{ cookiecutter.__version_pnpm }} --activate
EOT
{%- endif %}
