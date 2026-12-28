SPHINXBUILD ?= sphinx-build
SOURCEDIR = .
BUILDDIR = _build

.PHONY: help html clean
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)"

html:
	@PROJECT=en $(SPHINXBUILD) -b html -c . . "$(BUILDDIR)/en"
	@PROJECT=zh $(SPHINXBUILD) -b html -c . . "$(BUILDDIR)/zh"

clean:
	@rm -rf "$(BUILDDIR)"
