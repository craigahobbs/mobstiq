# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE


# Download python-build
PYTHON_BUILD_DIR ?= ../python-build
define WGET
ifeq '$$(wildcard $(notdir $(1)))' ''
$$(info Downloading $(notdir $(1)))
$$(shell [ -f $(PYTHON_BUILD_DIR)/$(notdir $(1)) ] && cp $(PYTHON_BUILD_DIR)/$(notdir $(1)) . || $(call WGET_CMD, $(1)))
endif
endef
WGET_CMD = if command -v wget >/dev/null 2>&1; then wget -q -c $(1); else curl -f -Os $(1); fi
$(eval $(call WGET, https://craigahobbs.github.io/python-build/Makefile.base))
$(eval $(call WGET, https://craigahobbs.github.io/python-build/pylintrc))


# Include python-build
include Makefile.base


# Development dependencies
TESTS_REQUIRE := bare-script


# Disable pylint docstring warnings
PYLINT_ARGS := $(PYLINT_ARGS) --disable=missing-class-docstring --disable=missing-function-docstring --disable=missing-module-docstring


help:
	@echo "            [fun|picosong|run|stage|test-app]"


clean:
	rm -rf Makefile.base pylintrc


.PHONY: test-app
commit: test-app
test-app: $(DEFAULT_VENV_BUILD)
	$(DEFAULT_VENV_BIN)/bare -x -m src/mobstiq/static/*.bare src/mobstiq/static/games/*.bare src/mobstiq/static/test/test*.bare
	$(DEFAULT_VENV_BIN)/bare -s -m src/mobstiq/static/test/runTests.bare
	$(DEFAULT_VENV_BIN)/bare -d -m src/mobstiq/static/test/runTests.bare$(if $(TEST), -v vUnittestTest "'$(TEST)'")


# Update picosong, the library that plays the songs
PICOSONG_VERSION := 1.0.12
.PHONY: picosong
picosong:
	cd src/mobstiq/static && \
		rm -f picosong.tgz && \
		$(call WGET_CMD, https://registry.npmjs.org/picosong/-/picosong-$(PICOSONG_VERSION).tgz) && \
		mv picosong-$(PICOSONG_VERSION).tgz picosong.tgz


# Bots play the games to measure how much fun they are (e.g., "make fun ARGS='-g chess'")
.PHONY: fun
fun: $(DEFAULT_VENV_BUILD)
	cd src && $(call DEFAULT_VENV_BIN_EX, ../)/$(VENV_PYTHON) -m tests.fun$(if $(ARGS), $(ARGS))


# See a game's screens, part way through it (e.g., "make stage ARGS='-g chess -t 80'")
.PHONY: stage
stage: $(DEFAULT_VENV_BUILD)
	cd src && $(call DEFAULT_VENV_BIN_EX, ../)/$(VENV_PYTHON) -m tests.stage$(if $(ARGS), $(ARGS))


.PHONY: run
run: $(DEFAULT_VENV_BUILD)
	$(DEFAULT_VENV_BIN)/mobstiq$(if $(ARGS), $(ARGS))
