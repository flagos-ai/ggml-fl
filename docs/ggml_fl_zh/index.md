# ggml-fl 文档中心

::::{admonition} 使用 AI 编程助手阅读 ggml-fl 文档
:class: tip flagos-llms-tip flagos-banner-zh

本文档提供 [`llms.txt`](https://llmstxt.org/) 文件，方便 AI 工具读取。可将下面的地址添加到 Cursor、Claude、Copilot，或其他支持文档 URL 的工具中：

```{raw} html
<div class="flagos-llms-banner">
  <code class="flagos-llms-url"></code>
  <button class="flagos-copy-btn" type="button">复制链接</button>
</div>
```
::::

```{button-ref} getting-started
:ref-type: myst
:color: primary
:class: sd-btn-lg sd-px-4 sd-py-2 sd-fw-bold

入门指南
```

## 从这里开始

::::{grid} 1 1 2 2
:gutter: 2
:class-container: flagos-home-grid flagos-home-grid-primary

:::{grid-item-card} 快速开始
:link: quick-start
:link-type: doc

先构建主机模拟器，验证设备发现和算子调度，再转到真机运行。
:::

:::{grid-item-card} 安装并运行 ggml-fl
:link: install
:link-type: doc

准备工具链、构建厂商插件，并将其加载进原版 llama.cpp 程序。
:::

::::

```{toctree}
:caption: Release Notes
:maxdepth: 1
:hidden:

发布说明 <release-notes>
```

```{toctree}
:caption: Tutorial 教程
:maxdepth: 1
:hidden:

开始之前 <getting-started>
快速开始 <quick-start>
```

```{toctree}
:caption: How-to 操作指南
:maxdepth: 1
:hidden:

用户指南 <user-guide>
安装 <install>
运行时配置 <runtime-configuration>
测试 <testing>
```

```{toctree}
:caption: Explanation 原理说明
:maxdepth: 1
:hidden:

概览 <overview>
功能特性 <features>
架构 <architecture>
支持的硬件 <supported-hardware>
目录结构 <directory-layout>
```

```{toctree}
:caption: Reference 参考资料
:maxdepth: 1
:hidden:

环境要求 <requirements>
性能 <performance>
测量报告与数据 <reference>
```
