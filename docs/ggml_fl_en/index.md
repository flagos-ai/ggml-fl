# ggml-fl Documentation

::::{admonition} Using ggml-fl docs with AI coding assistants
:class: tip flagos-llms-tip flagos-banner-en

This documentation provides [`llms.txt`](https://llmstxt.org/), a compact index for AI coding assistants. Add the URL below to Cursor, Claude, Copilot, or another tool that accepts documentation URLs:

```{raw} html
<div class="flagos-llms-banner">
  <code class="flagos-llms-url"></code>
  <button class="flagos-copy-btn" type="button">Copy URL</button>
</div>
```
::::

```{button-ref} getting-started
:ref-type: myst
:color: primary
:class: sd-btn-lg sd-px-4 sd-py-2 sd-fw-bold

Getting Started
```

## Start here

::::{grid} 1 1 2 2
:gutter: 2
:class-container: flagos-home-grid flagos-home-grid-primary

:::{grid-item-card} Run a quick start
:link: quick-start
:link-type: doc

Build the host simulator, check device discovery and operator dispatch, then move to real hardware.
:::

:::{grid-item-card} Install and run ggml-fl
:link: install
:link-type: doc

Prepare the toolchain, build a provider plugin and load it into stock llama.cpp binaries.
:::

::::

```{toctree}
:caption: Release Notes
:maxdepth: 1
:hidden:

Release Notes <release-notes>
```

```{toctree}
:caption: Tutorial
:maxdepth: 2
:hidden:

Getting Started <getting-started>
```

```{toctree}
:caption: How-to guides
:maxdepth: 2
:hidden:

User guide <user-guide>
```

```{toctree}
:caption: Explanation
:maxdepth: 1
:hidden:

Overview <overview>
Features <features>
Architecture <architecture>
Supported hardware <supported-hardware>
Directory layout <directory-layout>
```

```{toctree}
:caption: Reference
:maxdepth: 1
:hidden:

Reports and data <reference>
```
