### Defensive settings for make:
#     https://tech.davis-hansson.com/p/make/
SHELL:=bash
.ONESHELL:
.SHELLFLAGS:=-eu -o pipefail -c
.SILENT:
.DELETE_ON_ERROR:
MAKEFLAGS+=--warn-undefined-variables
MAKEFLAGS+=--no-builtin-rules

CURRENT_DIR:=$(shell dirname $(realpath $(lastword $(MAKEFILE_LIST))))

# Recipe snippets for reuse

# We like colors
# From: https://coderwall.com/p/izxssa/colored-makefile-for-golang-projects
RED=`tput setaf 1`
GREEN=`tput setaf 2`
RESET=`tput sgr0`
YELLOW=`tput setaf 3`

GIT_FOLDER=$(CURRENT_DIR)/.git

PLONE_VERSION=6
DOCKER_IMAGE=plone/server-dev:${PLONE_VERSION}
DOCKER_IMAGE_ACCEPTANCE=plone/server-acceptance:${PLONE_VERSION}
API_PATH ?= http://127.0.0.1:55001/plone

ADDON_NAME='{{ cookiecutter.__npm_package_name }}'

.PHONY: help
help: ## Show this help
	@echo -e "$$(grep -hE '^\S+:.*##' $(MAKEFILE_LIST) | sed -e 's/:.*##\s*/:/' -e 's/^\(.\+\):\(.*\)/\\x1b[36m\1\\x1b[m:\2/' | column -c2 -t -s :)"

# Dev Helpers

.PHONY: clean
clean: ## Clean environment
	@echo "$(RED)==> Cleaning Volto core and node_modules$(RESET)"
	rm -rf core node_modules

.PHONY: install
install: ## Installs the add-on in a development environment
	@echo "$(GREEN)Install$(RESET)"
{%- if cookiecutter.volto_version >= '20' %}
	pnpm install

# Volto core overlay

CORE_REPOSITORY ?= https://github.com/plone/volto.git
CORE_BRANCH ?= volto20

.PHONY: core
core: ## Check out Volto in core/, and develop against it instead of the released packages
	@echo "$(GREEN)Check out Volto $(CORE_BRANCH) in core/$(RESET)"
	test -d core || git clone --filter=blob:none --branch $(CORE_BRANCH) $(CORE_REPOSITORY) core
	pnpm install

.PHONY: remove-core
remove-core: ## Remove the core/ checkout, and use the released packages again
	rm -rf core
	pnpm install

VERSION ?= latest

.PHONY: update-volto
update-volto: ## Update Volto to VERSION, the latest release by default
	version="$(VERSION)"; \
	if [ "$$version" = "latest" ]; then version=$$(pnpm view @plone/volto version); fi; \
	echo "$(GREEN)==> Updating Volto to $$version$(RESET)"; \
	# repoplone reads the project's Volto version from mrs.developer.json
	node -e 'const fs = require("fs"); const file = "mrs.developer.json"; const data = JSON.parse(fs.readFileSync(file, "utf8")); data.core.tag = process.argv[1]; fs.writeFileSync(file, JSON.stringify(data, null, 2) + "\n");' "$$version"
	pnpm add --config "@plone/pnpm-plugin-volto@^$$version"
	pnpm install
{%- else %}
	pnpm dlx mrs-developer missdev --no-config --fetch-https
	pnpm i
{%- if cookiecutter.volto_version < '20' %}
	make build-deps
{%- endif %}

VERSION ?= latest

.PHONY: update-volto
update-volto: ## Update Volto to VERSION, the latest release by default, and @plone/pnpm-plugin-volto with it
	version="$(VERSION)"; \
	if [ "$$version" = "latest" ]; then version=$$(pnpm view @plone/volto version); fi; \
	echo "$(GREEN)==> Updating Volto to $$version$(RESET)"; \
	node -e 'const fs = require("fs"); const file = "mrs.developer.json"; const data = JSON.parse(fs.readFileSync(file, "utf8")); data.core.tag = process.argv[1]; delete data.core.branch; fs.writeFileSync(file, JSON.stringify(data, null, 2) + "\n");' "$$version"
{%- if cookiecutter.volto_version >= '19' %} && \
	pnpm add --config "@plone/pnpm-plugin-volto@^$$version"
{%- endif %}
	make install
{%- endif %}

.PHONY: start
start: ## Starts Volto, allowing reloading of the add-on during development
	pnpm start

.PHONY: build
build: ## Build a production bundle for distribution of the project with the add-on
	pnpm build
{%- if cookiecutter.volto_version < '20' %}

core/packages/registry/dist: $(shell find core/packages/registry/src -type f)
	pnpm --filter @plone/registry build

core/packages/components/dist: $(shell find core/packages/components/src -type f)
	pnpm --filter @plone/components build

.PHONY: build-deps
build-deps: core/packages/registry/dist core/packages/components/dist ## Build dependencies
{%- endif %}

.PHONY: i18n
i18n: ## Sync i18n
	pnpm --filter $(ADDON_NAME) i18n

.PHONY: ci-i18n
ci-i18n: ## Check if i18n is not synced
	pnpm --filter $(ADDON_NAME) i18n && git diff -G'^[^\"POT]' --exit-code

.PHONY: format
format: ## Format codebase
	pnpm prettier:fix
	pnpm lint:fix
	pnpm stylelint:fix

.PHONY: lint
lint: ## Lint, or catch and remove problems, in code base
	pnpm lint
	pnpm prettier
	pnpm stylelint --allow-empty-input

.PHONY: release
release: ## Release the add-on on npmjs.org
	pnpm release

.PHONY: release-dry-run
release-dry-run: ## Dry-run the release of the add-on on npmjs.org
	pnpm release

.PHONY: test
test: ## Run unit tests
	pnpm test

.PHONY: ci-test
ci-test: ## Run unit tests in CI
	# Unit Tests need the i18n to be built
{%- if cookiecutter.volto_version >= '20' %}
	pnpm i18n
{%- else %}
	VOLTOCONFIG=$(CURRENT_DIR)/volto.config.js pnpm --filter @plone/volto i18n
{%- endif %}
{%- if cookiecutter.__test_framework == 'jest' %}
	CI=1 RAZZLE_JEST_CONFIG=$(CURRENT_DIR)/jest-addon.config.js pnpm run --filter @plone/volto test --passWithNoTests
{%- else %}
	CI=1 pnpm run test
{%- endif %}

.PHONY: backend-docker-start
backend-docker-start:	## Starts a Docker-based backend for development
	@echo "$(GREEN)==> Start Docker-based Plone Backend$(RESET)"
	docker run -it --rm --name=backend -p 8080:8080 -e SITE=Plone $(DOCKER_IMAGE)

## Storybook
.PHONY: storybook-start
storybook-start: ## Start Storybook server on port 6006
	@echo "$(GREEN)==> Start Storybook$(RESET)"
	pnpm run storybook

.PHONY: storybook-build
storybook-build: ## Build Storybook
	@echo "$(GREEN)==> Build Storybook$(RESET)"
	mkdir -p $(CURRENT_DIR)/.storybook-build
	pnpm run storybook-build -o $(CURRENT_DIR)/.storybook-build

## Acceptance
.PHONY: acceptance-frontend-dev-start
acceptance-frontend-dev-start: ## Start acceptance frontend in development mode
	RAZZLE_API_PATH=http://127.0.0.1:55001/plone pnpm start

.PHONY: acceptance-frontend-prod-start
acceptance-frontend-prod-start: ## Start acceptance frontend in production mode
	RAZZLE_API_PATH=$(API_PATH) pnpm build && pnpm start:prod

.PHONY: acceptance-backend-start
acceptance-backend-start: ## Start backend acceptance server
	docker run -it --rm -p 55001:55001 $(DOCKER_IMAGE_ACCEPTANCE)

.PHONY: ci-acceptance-backend-start
ci-acceptance-backend-start: ## Start backend acceptance server in headless mode for CI
	docker run -i --rm -p 55001:55001 $(DOCKER_IMAGE_ACCEPTANCE)
{%- if cookiecutter.volto_version >= '20' %}

.PHONY: acceptance-install
acceptance-install: ## Install the browser that Playwright uses for the acceptance tests
	pnpm exec playwright install --with-deps chromium

.PHONY: acceptance-test
acceptance-test: ## Start Playwright in interactive mode
	API_PATH="$(API_PATH)" pnpm exec playwright test --ui

.PHONY: ci-acceptance-test
ci-acceptance-test: ## Run the Playwright tests in headless mode for CI
	pnpm exec playwright install $${CI:+--with-deps} chromium
	API_PATH="$(API_PATH)" pnpm exec playwright test
{%- else %}

.PHONY: acceptance-test
acceptance-test: ## Start Cypress in interactive mode
	pnpm --filter @plone/volto exec cypress open --config-file $(CURRENT_DIR)/cypress.config.js --config specPattern=$(CURRENT_DIR)'/cypress/tests/**/*.{js,jsx,ts,tsx}'

.PHONY: ci-acceptance-test
ci-acceptance-test: ## Run cypress tests in headless mode for CI
	pnpm --filter @plone/volto exec cypress run --config-file $(CURRENT_DIR)/cypress.config.js --config specPattern=$(CURRENT_DIR)'/cypress/tests/**/*.{js,jsx,ts,tsx}' --env API_PATH="$(API_PATH)"
{%- endif %}
