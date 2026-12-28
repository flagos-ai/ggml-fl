"""Shared Sphinx configuration for the English and Chinese ggml-fl manuals."""

from __future__ import annotations

import os
import sys

try:
    from sphinx_multiproject.utils import get_project
except ImportError:
    from multiproject.utils import get_project

extensions = [
    "multiproject",
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.extlinks",
    "sphinx.ext.intersphinx",
    "sphinxext.opengraph",
    "sphinx_llm.txt",
]

multiproject_projects = {
    "ggml_fl_en": {
        "path": "ggml_fl_en",
        "use_config_file": False,
        "config": {
            "project": "ggml-fl Documentation",
            "html_title": "ggml-fl Documentation",
            "language": "en",
        },
    },
    "ggml_fl_zh": {
        "path": "ggml_fl_zh",
        "use_config_file": False,
        "config": {
            "project": "ggml-fl 文档",
            "html_title": "ggml-fl 文档",
            "language": "zh_CN",
        },
    },
}

docset = get_project(multiproject_projects)

# sphinx-llm starts a second Sphinx process from the already-scoped source dir.
if "-b" in sys.argv:
    builder_index = sys.argv.index("-b")
    if builder_index + 1 < len(sys.argv) and sys.argv[builder_index + 1] == "llms-markdown":
        for project_config in multiproject_projects.values():
            project_config["path"] = "."

project = "ggml-fl Documentation" if docset == "ggml_fl_en" else "ggml-fl 文档"
release = "v0.1.0"
version = release
copyright = "2026, FlagOS Community"
author = "FlagOS Community"

llms_txt_description = (
    "ggml-fl is an out-of-tree ggml backend for unmodified llama.cpp. "
    "It provides FlagOS hardware providers, host-testable dispatch, installation, "
    "runtime configuration, testing and performance documentation."
)
llms_txt_build_parallel = False
llms_txt_suffix_mode = "replace"
llms_txt_suppress_unknown_node_warnings = ["PassthroughTextElement", "admonition"]

master_doc = "index"
source_suffix = {".md": "markdown", ".rst": "restructuredtext"}
exclude_patterns = ["_build", "build", "_includes", "shared", "release-notes-v010.md"]
autosectionlabel_prefix_document = True
myst_enable_extensions = [
    "dollarmath",
    "amsmath",
    "deflist",
    "fieldlist",
    "html_admonition",
    "html_image",
    "colon_fence",
    "smartquotes",
    "replacements",
    "strikethrough",
    "substitution",
    "tasklist",
    "attrs_inline",
    "attrs_block",
]
myst_heading_anchors = 2

language = "zh_CN" if os.environ.get("PROJECT", "ggml_fl_en") == "ggml_fl_zh" else "en"
locale_dirs = [f"{docset}/locale/"]
gettext_compact = False

intersphinx_cache_limit = 14
intersphinx_timeout = 3
intersphinx_mapping = {
    "python": ("https://docs.python.org/3.10/", None),
    "sphinx": ("https://www.sphinx-doc.org/en/master/", None),
}

html_theme = "sphinx_book_theme"
html_static_path = ["_static"]
html_css_files = ["css/custom.css"]
html_js_files = ["js/custom.js"]
html_title = "ggml-fl Documentation" if docset == "en" else "ggml-fl 文档"
html_theme_options = {
    "home_page_in_toc": True,
    "navbar_persistent": [],
    "repository_url": "https://github.com/flagos-ai/ggml-fl",
    "use_download_button": False,
    "use_edit_page_button": True,
    "use_repository_button": True,
}

templates_path = ["_templates"]
htmlhelp_basename = "ggml_fldoc"

ogp_site_name = html_title
ogp_use_first_image = True
ogp_enable_meta_description = True
ogp_description_length = 300

extlinks = {
    "issue": ("https://github.com/flagos-ai/ggml-fl/issues/%s", "#%s"),
}
suppress_warnings = ["epub.unknown_project_files"]
linkcheck_retries = 2
linkcheck_timeout = 5
linkcheck_workers = 10
linkcheck_ignore = [r"http://127\.0\.0\.1", r"http://localhost", r"https://github\.com.+?#L\d+"]
