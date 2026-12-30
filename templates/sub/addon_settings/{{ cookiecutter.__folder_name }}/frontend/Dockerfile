# syntax=docker/dockerfile:1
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
    pnpm build:deps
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
    # Cache the pnpm declared by the packageManager of /app/package.json, the
    # one that runs the project, so the image never has to download it.
    CI=1 corepack install
EOT
