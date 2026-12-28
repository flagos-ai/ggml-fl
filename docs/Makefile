SPHINXBUILD ?= sphinx-build
SOURCEDIR = .
BUILDDIR = _build

.PHONY: help html clean
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)"

html:
	@PROJECT=ggml_fl_en $(SPHINXBUILD) -b html -c . . "$(BUILDDIR)/en"
	@PROJECT=ggml_fl_zh $(SPHINXBUILD) -b html -c . . "$(BUILDDIR)/zh"

clean:
	@rm -rf "$(BUILDDIR)"
