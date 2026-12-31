# syntax=docker/dockerfile:1
# The version of `@plone/aurora` in the `configDependencies` of
# `pnpm-workspace.yaml`. `make build-image` and the CI pass it.
ARG AURORA_VERSION={{ cookiecutter.aurora_version }}
FROM plone/aurora-builder:${AURORA_VERSION} AS builder

# The app and its add-ons in `packages/`, without what `.dockerignore` lists,
# over the project of the builder image. The builder's pnpm store already has
# `@plone/aurora` and its dependencies: only what this app adds is downloaded.
COPY --chown=node . /app/

RUN <<EOT
    set -e
    # Keep pnpm from asking to recreate `node_modules`: there's no TTY here.
    export CI=true
    pnpm install --frozen-lockfile
    pnpm build
    # Keep only what the server needs at runtime. Installing again with
    # `--prod` over this full install only unlinks the devDependencies: their
    # files stay in `node_modules/.pnpm` and would be copied into the image.
    pnpm prune --prod
EOT

FROM plone/aurora-prod-config:${AURORA_VERSION}

LABEL maintainer="{{ cookiecutter.author }} <{{ cookiecutter.email }}>" \
      org.label-schema.name="{{ cookiecutter.project_slug }}-frontend" \
      org.label-schema.description="{{ cookiecutter.title }} frontend image." \
      org.label-schema.vendor="{{ cookiecutter.author }}"

# The image runs `node server.js ./build/server/index.js` on port 3000.
COPY --from=builder /app/ /app/
