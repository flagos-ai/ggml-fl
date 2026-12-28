<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
  <a href="https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0"><img src="https://img.shields.io/badge/llama.cpp-v1.2.0-4B5563" alt="llama.cpp v1.2.0"></a>
  <a href="#当前支持范围"><img src="https://img.shields.io/badge/providers-SpacemiT%20K3%20%7C%20Iluvatar%20BI--V150-0E7490" alt="Providers: SpacemiT K3 | Iluvatar BI-V150"></a>
  <a href="https://github.com/flagos-ai"><img src="https://img.shields.io/badge/ecosystem-FlagOS-1F2937" alt="FlagOS Ecosystem"></a>
</p>

<h1 align="center">ggml-fl</h1>

<p align="center"><a href="README.md">English</a> · <b>简体中文</b></p>

<p align="center"><b>面向 FlagOS 生态的 llama.cpp 硬件加速后端</b></p>

ggml-fl 是 ggml 的树外（out-of-tree）后端，构建在 [FlagOS](https://flagos.io) 这一统一的开源 AI 系统软件栈之上。构建与运行方式见用户手册的 [ggml-fl 概览](https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/overview.html)。

借助 ggml-fl，用户可以在 FlagOS 生态支持的硬件上沿用 llama.cpp 的推理工具，加载 GGUF 模型，用 `llama-completion` 在本地生成文本，或通过 `llama-server` 提供推理服务。

llama.cpp 的底层张量计算库 ggml 提供了统一的后端接口，让同一个应用能够利用不同硬件的计算能力。ggml-fl 实现这一接口，在运行时动态加载。硬件开发者可以独立适配和优化算子内核，无需修改 llama.cpp 上游源码。

> **当前版本**　项目固定使用 llama.cpp **v1.2.0**（`b13368`）。
>
> **ggml-fl v0.1.0 验收范围**　云端 SpacemiT K3 已通过真机验收，验收时使用的是 llama.cpp `b13186`。面向 BI-V150 的 Iluvatar CoreX 厂商插件仍在开发中（WIP）；本轮仅使用主机模拟驱动验证 CoreX 集成，下文的 BI-V150 真机数据来自此前测试。

- [架构](#架构) · [特性](#特性)
- [支持的硬件与模型](#当前支持范围) · [快速入门](#快速入门)
- [性能](#性能) · [文档](#文档)
- [社区](#社区) · [许可证](#许可证)

---

# 架构

![ggml-fl 系统架构：原版 llama.cpp、共享 L0 核心、纯 C11 dlopen 插件边界与隔离厂商插件](docs/assets/architecture-cn-light.svg)

ggml-fl 是一个树外后端，可在 llama.cpp 源码树之外独立构建。将 `GGML_BACKEND_PATH` 指向 `libggml-fl.so` 后，原版 llama.cpp 工具即可加载后端。后端默认在同一目录查找厂商插件。

| 组件 | 职责 |
| --- | --- |
| 共享运行时核心（L0） | 注册设备、管理缓冲区、缓存执行计划并收集诊断信息。 |
| 硬件适配层 | 向 ggml 声明设备支持的算子，将各子图转换为设备执行步骤。 |
| 硬件厂商 | 后端通过 `dlopen` 加载插件，并通过带版本号的 C11 接口调用插件。只有对应的 `libflagos-provider-<vendor>.so` 链接厂商 SDK，共享后端无需链接厂商 SDK。 |

**进迭时空 SpacemiT K3** 通过 SPERT 在 A100 AI 核上执行 RVV 1.0 和 IME2 内核。默认情况下，插件（ABI v4）将每个子图的任务一次性提交给设备。

**天数智芯 Iluvatar BI-V150** 通过 CoreX 执行由 [FlagTree](https://github.com/flagos-ai/FlagTree) 离线编译的内核，支持自动调优和 CoreX 图捕获。内核来自 [FlagGems](https://github.com/flagos-ai/FlagGems)、可选的 FlagGems-vllm 和项目内的 Triton 实现。

架构上的关键约定是**插件边界**：`libggml-fl.so` 不链接任何厂商 SDK。硬件运行时、驱动与 AOT 算子包全部位于 C11 `dlopen` 插件 ABI 之后，因此新增 FlagOS 硬件目标无需修改 `llama.cpp`，共享核心也不会与厂商工具链耦合。

有关设备内存管理、张量视图、同步和资源释放的实现细节，请参阅[核心架构说明](https://github.com/flagos-ai/ggml-fl/blob/main/ggml-fl/core/README.md)。

# 特性

ggml-fl 提供以下能力，逐条细节见用户手册的[特性](https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/features.html)页。

- **原版 `llama.cpp` 即插即用**
- **核心零厂商 SDK 依赖的插件边界**
- **原生指令与 FlagGems AOT 双路线**
- **可扩展的厂商插件模型**
- **无硬件即可在主机侧完整测试**
- **可复现的真机验收套件**
- **在 SpacemiT K3 上可与 FlagMega 一起使用**
- **两个厂商，两种成熟度**

# 当前支持范围

## 硬件厂商

| 厂商 | 设备名 | 执行栈 | `MUL_MAT` 权重类型 | 历次测试覆盖的模型家族 |
| --- | --- | --- | --- | --- |
| **SpacemiT K3**（A100 AI 核） | `FlagOS:SpacemiT:0` | `spine-runtime`（`libspert`）+ RVV 1.0 / IME2（INT8/INT4/INT5 + FP16 稠密 `Q4_0`/`Q4_1`/`Q4_K` + 无损 `BF16` 与 3-D `q4_k_native_32x256` + 紧凑 `Q6_K` LM-head，ABI v4） | `Q4_0`、`Q4_1`、`Q4_K`、`Q5_0`、`Q5_K`、`Q8_0`、`Q6_K`、`BF16`、`F32`（含 MoE 3-D 专家 `MUL_MAT_ID`） | 稠密 `Q4_0` / `Q4_K_M`（Llama / Qwen3）、混合 GDN（Qwen3.5）、MoE（`Qwen3.6-35B-A3B`）、QSA + 混合 GDN + MoE（`Qwen4-35B-A3B` `Q4_0` / `Q4_K_M`；MTP replay 已在 `splits = 1` 下完成功能验证） |
| **Iluvatar BI-V150**（`ivcore11`，开发中） | `FlagOS:Iluvatar:0` | CoreX Driver API（仅 `libcuda.so`）+ FlagGems（`_iluvatar`）、`FlagGems-vllm` 与 `tools/kernels/` AOT `.cubin`（`triton.compile` + CoreX SME + Autotune）+ CoreX Graph 捕获 | `F32`、`F16`、`BF16`（启用 CoreX SME 的 `linear_kernel`、`mv_ws` 小 `M` GEMV、`mv_kernel`、`bmm_kernel`），以及基于加载期无损重排的 `Q4_0`（W4A16 decode 与两步反量化+GEMM prefill）与 `Q8_0`（W8A16）（含 MoE 3-D 专家 `MUL_MAT_ID`） | 稠密 FP16（`Qwen3-0.6B/4B-F16`）、稠密 `Q4_0`/`Q8_0`（`Qwen3-0.6B/4B-Q4_0`、`Qwen3-0.6B-Q8_0`）、MoE `Q4_0`（`OLMoE-1B-7B-Q4_0`）、混合 GDN（`Qwen3.5-0.8B-Q8_0`） |

> **ggml-fl v0.1.0 真机验收仅覆盖云端 SpacemiT K3。** 本版保留面向 BI-V150 的 Iluvatar CoreX 插件，仍在开发中（WIP）。
> 本轮仅用主机模拟驱动验证 CoreX 集成，未在 BI-V150 真机上测试。本页的 BI-V150 数据来自历史实测。

## 支持的模型

ggml-fl 通过 `llama.cpp` 加载标准 GGUF 文件；某个架构能否在厂商插件上运行，取决于该厂商的算子覆盖——未实现的算子会回退到 `ggml-cpu`。下表列出真机测试实际跑过的模型家族。

| 模型 | 结构 | 量化 | 覆盖厂商 | 状态 |
| --- | --- | --- | --- | --- |
| Qwen3-0.6B / 4B | 稠密（Llama / Qwen3） | `Q4_0`、`Q4_K_M`、`Q8_0`、`F16` | SpacemiT K3、Iluvatar BI-V150 | 两个厂商均已实测 |
| Qwen3.5 | 混合 GDN | `Q4_0`、`Q4_K_M` | SpacemiT K3 | 已实测 |
| Qwen3.5-0.8B | 混合 GDN | `Q8_0` | Iluvatar BI-V150 | 已实测 |
| Qwen3.6-35B-A3B | MoE | `Q4_0`、`UD-Q4_K_M` | SpacemiT K3 | 每种量化 2 次短请求（`d0`）实测 |
| Qwen4-35B-A3B | QSA + 混合 GDN + MoE | `Q4_0`、`Q4_K_M` | SpacemiT K3 | 已实测；MTP replay 在 `splits = 1` 下功能可用 |
| OLMoE-1B-7B | MoE | `Q4_0` | Iluvatar BI-V150 | 已实测 |

稠密、混合 GDN 与 MoE 三类计算图均已覆盖；不在表内的模型只要所需算子在厂商插件上已实现即可运行，其余算子由 `ggml-cpu` 执行。

权重类型、SpacemiT K3 加载期权重转换与算子覆盖见用户手册的[支持的硬件、模型与算子](https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/supported-hardware.html)页。

# 快速入门

ggml-fl 在未修改的 `llama.cpp` 源码树之外构建，安装后得到一个 ggml 后端，以及每个硬件厂商各一个插件。先确认目标平台的依赖要求。可在没有加速硬件的情况下运行主机模拟测试版本，也可直接为真机构建。

## 依赖要求

`ggml-fl` 基于未修改的上游 `llama.cpp`（固定在发布标签 `v1.2.0`，即 `b13368`）树外构建：核心 `libggml-fl.so` 不链接任何厂商 SDK，各硬件运行时、驱动与 AOT 算子包都隔离在纯 C11 `dlopen` 插件之后。因此通用工具链要求很低，厂商相关的部分只在对应厂商插件上生效。

| 要求 | 说明 |
| --- | --- |
| `llama.cpp` 子模块 | 未修改的上游 `llama.cpp` git 子模块，固定于发布标签 `v1.2.0`（`b13368`）。原版可执行程序（`llama-bench`、`llama-completion`、`llama-perplexity`、`llama-server`、`test-backend-ops`）无需打任何补丁。 |
| CMake | 3.18 及以上。 |
| Ninja | SpacemiT K3 与 Iluvatar BI-V150 的真机构建使用 `-G Ninja`。 |
| Python | 3.8 及以上。验收脚本（`spacemit_check.py`、`spacemit_ttft.py`、`iluvatar_check.py`）仅依赖 Python 标准库。 |
| 主机操作系统 | 任意 Linux 或 macOS 主机。 |
| 主机测试设备 | 两个厂商插件均内置主机测试设备 —— 多 tile K3 模拟器与插件下层 `PROT_NONE` mock CoreX 驱动（可即时捕获对设备内存的非法主机解引用）。无硬件时即可构建并运行核心、加载器与算子调度测试。 |

**进迭时空 SpacemiT K3**

SpacemiT K3（`riscv64`）通过 `spine-runtime` 在 A100 AI 核上执行 RVV 1.0 + IME2 算子。

| 要求 | 说明 |
| --- | --- |
| 工具链 | 支持 SpacemiT IME2 指令集的 GCC >= 15（`-march=rv64gcv_zfh_zvfh_zba_zicbop_xsmtvdotii`）。 |
| 运行时 | ggml-fl v0.1.0 使用 [SpacemiT spine-runtime 0.7.2](https://github.com/spacemit-com/spine-runtime/releases/tag/0.7.2)（`libspert`），历史测试也使用过 `0.6.3`。 |
| `FLAGOS_SPACEMIT_SPERT_DIR` | 指向 SDK 安装目录。示例假设已将 Linux riscv64 SDK 解压到 `$HOME`；如已在系统中安装，请将 `FLAGOS_SPACEMIT_SPERT_DIR` 改为安装目录（如 `/usr/local`）。详见 [SDK 下载与校验](https://github.com/flagos-ai/ggml-fl/blob/main/TESTING_cn.md#2-环境准备)。 |
| 互斥选项 | 请勿在同一次构建中同时开启 `GGML_FLAGOS_SPACEMIT=ON` 与 `GGML_CPU_RISCV64_SPACEMIT=ON`（两者均会占用 K3 的 TCM 资源）。 |

**天数智芯 Iluvatar BI-V150（WIP）**

Iluvatar BI-V150（`ivcore11`）的 CoreX 厂商插件仍在开发中（WIP）：本轮仅用主机模拟驱动验证 CoreX 集成，未在 BI-V150 真机上测试。

| 要求 | 说明 |
| --- | --- |
| CoreX SDK | 天数智芯 Iluvatar CoreX SDK（默认路径 `/usr/local/corex`，已验证版本 `4.5.0`；可通过 `-DFLAGOS_ILUVATAR_COREX_DIR=/path/to/corex` 指定）。 |
| 链接范围 | 插件仅直接链接 `libcuda.so`（零 `libcublas`、零 `libcudart`）。 |
| 算子编译环境 | CoreX 主机上的 Python 环境需安装 [FlagTree](https://github.com/flagos-ai/FlagTree)、[FlagGems](https://github.com/flagos-ai/FlagGems)（`_iluvatar` 后端；如需 `GATED_DELTA_NET` 与 MoE 路由可另配 `FlagGems-vllm`）与 PyTorch，用于通过 `triton.compile` 离线编译并自动调优 AOT `.cubin` 算子包。 |
| 固定版本运行时 | 对应 [FlagOS `iluvatar-corex4.5.0` 运行时](https://flagos-ai.github.io/release-info/runtime/iluvatar-corex4.5.0/)：`torch==2.10.0+corex.4.5.0`、`flag_gems==5.4.0`、`flagtree==0.7.1a1+iluvatar3.6` / `triton==3.6.0`，或上游 `FlagGems` `master`。 |

首次使用时，在运行模拟器或真机命令前克隆仓库并初始化子模块。后续命令均在仓库根目录执行。

```bash
git clone --recurse-submodules https://github.com/flagos-ai/ggml-fl.git
cd ggml-fl
```

## 在模拟器上验证设备发现和算子调度

本节用主机测试构建模拟运行，无需加速卡。K3 模拟器和 CoreX 模拟驱动可在 Linux 或 macOS 上验证设备发现与算子调度；性能测试请在真机上进行。

```bash
cmake -S . -B build-host -DCMAKE_BUILD_TYPE=Release \
  -DGGML_FLAGOS_SPACEMIT=ON  -DFLAGOS_SPACEMIT_HOST_TEST_DEVICE=ON \
  -DGGML_FLAGOS_ILUVATAR=ON  -DFLAGOS_ILUVATAR_HOST_TEST_DEVICE=ON
cmake --build build-host -j --target \
  ggml-fl flagos-checks test-backend-ops llama-bench
```

> 在 macOS 上，可追加 `-DGGML_METAL=OFF -DGGML_BLAS=OFF` 以单独隔离测试模拟的 FlagOS 设备。如需复用本地已有的 `v1.2.0` 版本 `llama.cpp` 目录而非子模块，请传入 `-DFLAGOS_LLAMA_CPP_DIR=/path/to/llama.cpp`。

通过 CTest 运行核心、厂商插件及 SpacemiT 执行器测试（主机与模拟 SPERT）：

```bash
(cd build-host && ctest -L flagos --no-tests=error --output-on-failure)
```

通过 `GGML_BACKEND_PATH` 将 `libggml-fl.so` 加载进原版 `llama.cpp`（后端会自动在同目录下查找 `libflagos-provider-*.{so,dylib}` 插件）：

```bash
GGML_BACKEND_PATH="$PWD/build-host/bin/libggml-fl.so" \
  ./build-host/bin/llama-bench --list-devices

GGML_BACKEND_PATH="$PWD/build-host/bin/libggml-fl.so" \
  ./build-host/bin/test-backend-ops test -b FlagOS:SpacemiT:0 -o ADD
```

`llama-bench --list-devices` 必须列出 FlagOS 设备；`test-backend-ops` 必须报告所选后端、退出码为 0 且用例数为正并全部通过。仅列出支持能力或执行用例数为零均不算通过。

## 真机构建运行

在模拟器上完成设备发现与算子调度验证后，再按[安装](#安装)构建目标平台（SpacemiT K3 或 Iluvatar BI-V150）。已有真机时，可跳过模拟器测试。

## 安装

`ggml-fl` 以树外（out-of-tree）方式构建：先克隆仓库并拉取未修改的 `llama.cpp` 子模块（固定在发布标签 `v1.2.0`，即 `b13368`），再用 CMake 打开所需厂商的开关。请按目标设备选择下方步骤。无需真机时可使用上方的模拟器示例。

### SpacemiT K3

**1. 编译：** 真机构建只打开 SpacemiT 厂商插件，并指向 `spine-runtime` 0.7.2 的 SDK 目录。示例假设已将 Linux riscv64 SDK 解压到 `$HOME`；如已在系统中安装，请将 `FLAGOS_SPACEMIT_SPERT_DIR` 改为安装目录（如 `/usr/local`）。

```bash
cmake -S . -B build-spacemit -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DGGML_FLAGOS_SPACEMIT=ON -DGGML_FLAGOS_ILUVATAR=OFF \
  -DFLAGOS_SPACEMIT_SPERT_DIR="$HOME/spine-runtime.riscv64.0.7.2"
cmake --build build-spacemit --target \
  ggml-fl flagos-provider-spacemit \
  flagos-checks \
  test-backend-ops llama-bench llama-completion llama-perplexity llama-server
```

请勿在同一次构建中同时开启 `GGML_FLAGOS_SPACEMIT=ON` 与 `GGML_CPU_RISCV64_SPACEMIT=ON`（两者均会占用 K3 的 TCM 资源）。

**2. 运行：**

```bash
GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/llama-bench --list-devices

GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/test-backend-ops test -b FlagOS:SpacemiT:0

GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/llama-completion -m /path/to/model.gguf -ngl 999 -p "Hello" -n 64
```

### Iluvatar BI-V150

Iluvatar 的 CoreX 厂商插件仍在开发中（WIP）：本轮仅用主机模拟驱动验证 CoreX 集成。后端可独立编译。真机推理前需准备兼容的 AOT 算子包。

**1. 编译：** 编译启用 Iluvatar 厂商插件的 `ggml-fl`：

```bash
cmake -S . -B build-iluvatar -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DGGML_CUDA=OFF -DGGML_NATIVE=OFF \
  -DGGML_FLAGOS_SPACEMIT=OFF -DGGML_FLAGOS_ILUVATAR=ON
cmake --build build-iluvatar --target \
  ggml-fl flagos-provider-iluvatar \
  flagos-check-provider flagos-check-target \
  flagos-check-registry flagos-check-core flagos-check-iluvatar \
  test-backend-ops llama-bench llama-completion llama-perplexity llama-server
```

**2. 编译并自动调优 FlagGems (`_iluvatar`) AOT 算子包：**

```bash
# 在预装 FlagOS CoreX 4.5.0 固定版本运行时的容器中激活环境：
unset PYTHONPATH && source /opt/flagos-venv/bin/activate && export PYTHONPATH=/opt/flagtree

python ggml-fl/providers/iluvatar/tools/compile_kernels.py \
  --flaggems-ext-src "/path/to/FlagGems-vllm" \
  --autotune-mode multi-config --autotune-top-k 3 \
  --out-dir "$HOME/flagos-iluvatar-kernels" --verify
```

如需从本地 FlagGems 源码树编译而非已安装包，可追加 `--flaggems-src /path/to/FlagGems`；如不需要扩展仓库中的 `GATED_DELTA_NET` 与 MoE `moe_align_block_size` 算子，可省略 `--flaggems-ext-src`；如需生成更轻量的单配置离线包，可将 `--autotune-mode multi-config --autotune-top-k 3`（为每个形状桶产出 Top-K `.cubin` 供运行时 `GGML_FLAGOS_AUTOTUNE=on` 通过 `cuEvent` 择优）改为 `--autotune-mode offline`；可传入 `--no-runtime-dim-shim` 关闭实验性动态维度 AST 适配层；若需在已有算子包上增量重编指定算子族，可传入 `--filter-id <前缀1,前缀2> --update-bundle`。该命令会生成 `$HOME/flagos-iluvatar-kernels/iluvatar/ivcore11/manifest.json`（`schema_version: 2`）及带 SHA-256 校验的 `.cubin` 产物，并通过 `--verify` 在真机 GPU 上比对 PyTorch 参考结果。按 `multi-config top-k=3` 实测的算子包（基于 `flag_gems==5.3.5` + `FlagGems-vllm` + `providers/iluvatar/tools/kernels/` 构建）包含 `2,812` 个 kernel；当前 FlagOS `iluvatar-corex4.5.0` 容器自带 `flag_gems==5.4.0`。

**3. 运行：**

通过 `GGML_FLAGOS_KERNEL_DIR` 指定编译好的算子包根目录（或将算子包放置在 `<prefix>/share/ggml/flagos/iluvatar/ivcore11/` 下，安装后的插件会自动相对路径发现 `manifest.json`）：

```bash
export GGML_BACKEND_PATH="$PWD/build-iluvatar/bin/libggml-fl.so"
export GGML_FLAGOS_KERNEL_DIR="$HOME/flagos-iluvatar-kernels"

./build-iluvatar/bin/llama-bench --list-devices
./build-iluvatar/bin/test-backend-ops test -b FlagOS:Iluvatar:0
./build-iluvatar/bin/llama-completion -m /path/to/model.gguf -ngl 999 -p "Hello" -n 64
```

### 可选：安装到指定前缀

可直接从构建目录运行。如需安装后端、已启用的插件和公开头文件，请先完成对应平台的编译，再选择下方的构建目录。

```bash
build=build-spacemit  # BI-V150: build=build-iluvatar
prefix="$HOME/.local/ggml-fl"
cmake --install "$build/ggml-fl" --prefix "$prefix"
```

默认情况下，后端和插件一同安装到 `bin/`。使用对应构建目录中的工具检查已安装的后端。

```bash
export GGML_BACKEND_PATH="$prefix/bin/libggml-fl.so"
"$build/bin/llama-bench" --list-devices
```

使用 Iluvatar 时，请保留 `GGML_FLAGOS_KERNEL_DIR` 设置，或将算子包中 `iluvatar/ivcore11/` 目录下的文件复制到 `$prefix/share/ggml/flagos/iluvatar/ivcore11/`，供已安装的插件查找 `manifest.json`。

如需同时安装 llama.cpp 工具，请在同一个已配置的构建目录中启用工具安装并编译全部目标。

```bash
cmake -S . -B "$build" -DLLAMA_TOOLS_INSTALL=ON -DLLAMA_TESTS_INSTALL=OFF
cmake --build "$build"
cmake --install "$build" --prefix "$prefix"
```

核心与厂商开关见用户手册的[运行时配置](https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/runtime-configuration.html)；验收脚本与通过标准见 [TESTING_cn.md](TESTING_cn.md)。

# 性能

> **ggml-fl v0.1.0 真机验收仅覆盖云端 SpacemiT K3。** 本版保留面向 BI-V150 的 Iluvatar CoreX 插件，仍在开发中（WIP）。本轮仅用主机模拟驱动验证 CoreX 集成，未在 BI-V150 真机上测试；BI-V150 数据来自历史实测。

## ggml-fl v0.1.0 云端 SpacemiT K3

云端 K3 实测（2026-12-22）搭配 ggml-fl `5e89a45`、SPERT 0.7.2 和 `llama.cpp b13186`，快速套件通过 59/59 项检查。四个模型的选定检查另计，共通过 60/60 项。两种 4B 量化均检查了缓存和四槽位功能，未测并发性能。最初的模型验收对两种 35B 量化均跳过缓存和服务检查。下列单槽位服务实测另计。

**相对同板原版 CPU 的吞吐提升。** `llama-bench` 使用 8 个线程，开启 Flash Attention，初始上下文为空，每项重复 3 次，微批量为 128。PP128 处理 128 个提示 token，TG32 单独测量生成 32 个 token 的速度。两端在 4B 上都使用 `-lm none`，在 35B 上都使用按需映射加载。

| GGUF 模型 | PP128 相对 CPU | TG32 相对 CPU |
| --- | ---: | ---: |
| `Qwen3-4B-Q4_0` | +1,133.83% | +119.62% |
| `Qwen3-4B-Q4_K_M` | +1,174.34% | +114.65% |
| `Qwen3.6-35B-A3B-UD-Q4_K_M` | +674.46% | +119.13% |
| `Qwen_Qwen3.6-35B-A3B-Q4_0` | +599.50% | +143.02% |

**4B 在不同起始深度下相对 CPU 的吞吐提升。** 单独运行 `spacemit_check.py --depth`，两种量化各通过 6/6 项检查。微批量为 512，每端每项仅测 1 次。深度 d 以 token 计。深度增加时两端生成均变慢，CPU 降幅更大。

| 4B 量化 | TG32 d0 | TG32 d1024 | TG32 d4096 | PP512 d4096 |
| --- | ---: | ---: | ---: | ---: |
| Q4_0 | +113.78% | +123.48% | +438.45% | +693.87% |
| Q4_K_M | +115.89% | +116.63% | +411.46% | +749.61% |

**相对 FlagOS `afcde02` 的吞吐。** 九次深度 0 的 `llama-bench` 对比覆盖四种量化（均用按需映射加载）。4B 上 `Q4_0` 的 PP512 提升 8.41%，`Q4_K_M` 的 PP128 提升 17.29%；TG32 基本持平（分别为 +0.27% 和 −0.08%）。35B 上 `UD-Q4_K_M` 的 PP128 提升 26.07%，`Q4_0` 提升 11.23%。

**进程耗时。** 另一次 35B `Q4_0` 探测中，PP128 计时采样之外的耗时在 `afcde02` 上平均 49.7 s，在 `5e89a45` 上平均 57.9 s。原因尚未定位。

**4B `Q4_K_M` 精度。** 四分块验收中，强制开启和自动选择 Flash Attention 各触发一次 PPL 告警（相对 CPU 均为 +2.82%）。批量平均 KLD 为 0.040083。两项均在 +5% 和 0.05 的限值内。快速模式跳过单 token KLD。另一次八分块检查覆盖微批量 512 与 1：微批量 512 时，`5e89a45` 的 PPL 相对 CPU 最终 PPL（10.4350）为 +1.62%，相对 KL 工具重建的参考值（10.242750）为 +3.53%；验收脚本以 CPU 最终 PPL 为分母。

**单槽位 HTTP 服务 · 绝对值。** 两种 4B 量化均完成全量提示网格。表中为 3 次测量的中位数。输入 512 个新 token 时，按服务端提示耗时折算吞吐，客户端记录首条数据延迟（TTFT）。解码时在各缓存深度上新增 4 个 token，生成 128 个 token。

| 4B 量化 | 服务端 PP512（token/s） | 客户端 TTFT（ms） | 客户端解码 d0 / d1024 / d4096（token/s） |
| --- | ---: | ---: | ---: |
| Q4_0 | 281.64 | 1819.43 | 11.68 / 10.01 / 7.91 |
| Q4_K_M | 242.78 | 2110.51 | 10.03 / 8.77 / 7.12 |

缓存 4096 个 token、新增 110 个 token 时，Q4_0 和 Q4_K_M 的首条数据延迟中位数分别为 1304.34 和 1422.77 ms，均超过工具的 1 秒参考目标。每种 35B 量化仅测 2 次短请求（d0，新增 4 个 token，生成 32 个），未做提示长度扫描，也未测并发吞吐。另有五项功能检查，均不计入模型验收。

## Iluvatar BI-V150 服务

主机模拟只验证集成。以下数据在 Iluvatar BI-V150 真机（`ivcore11`，CoreX 4.5.0，`llama.cpp` `b13186`，`flag_gems==5.3.5`，零 `libcublas`，`-ngl 999 -fa on -ub 1024 --cache-ram 0 --no-cache-prompt --override-kv qwen3.context_length=int:40960`，`g = 1024`，`24/24` 冷启动全部通过，`37/37` 层全卸载，`graph splits = [2]`）上实测。

| 模型 | 并发 `c` | `TTFT p50 (p=1k / 4k / 32k)` | `TPOT p50 (p=1k / 4k / 32k)` | `单请求速率 (p=1k / 32k)` | `总输出吞吐 (p=1k / 32k)` | 峰值显存 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen3-4B-Q4_0-pure` | `1` | `323.0 / 845.6 / 13,947.2 ms` | `12.78 / 14.49 / 31.58 ms` | **78.23 / 31.67 t/s** | **76.34 / 22.13 t/s** | `7,474 MiB` |
| `Qwen3-4B-Q4_0-pure` | `2` | `512.7 / 1,614.2 / 13,316.8 ms` | `19.42 / 22.85 / 55.29 ms` | **51.49 / 14.64 t/s** | **100.43 / 24.44 t/s** | `12,262 MiB` |
| `Qwen3-4B-f16` | `1` | `180.8 / 885.1 / 12,176.2 ms` | `20.77 / 22.48 / 39.63 ms` | **48.14 / 25.24 t/s** | **47.77 / 19.42 t/s** | `12,972 MiB` |
| `Qwen3-4B-f16` | `2` | `701.3 / 1,046.5 / 12,479.5 ms` | `24.87 / 28.39 / 60.78 ms` | **40.20 / 13.77 t/s** | **78.30 / 23.41 t/s** | `17,760 MiB` |

此前在 BI-V150 真机上对七种模型配置做了三轮模型验收，共通过 96/96 项检查。上表的冷启动服务测试单独统计。

完整结果、复现命令与此前 K3 服务与验收实测见用户手册的[性能](https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/performance.html)页，以及仓库报告：[K3 基准](docs/spacemit-k3-benchmarks.md)、[BI-V150 基准](docs/iluvatar-biv150-benchmarks.md)、[K3 模型实测](docs/spacemit-qwen4-results.md)。

# 文档

完整用户手册——快速入门、概览、用户指南、发布说明与参考资料——发布在 <https://docs.flagos.io/projects/ggml-fl-zh/zh-cn/latest/>。

用户手册的 Markdown 源文件位于 [`docs/ggml_fl_zh/`](docs/ggml_fl_zh/)（中文）和 [`docs/ggml_fl_en/`](docs/ggml_fl_en/)（英文）。

---

# 社区

- **问题反馈：** <https://github.com/flagos-ai/ggml-fl/issues> —— 缺陷报告、新插件提案、构建与测试问题。报告失败时请附上 CMake 配置命令、目标硬件，以及完整的 `GGML_FLAGOS_TRACE_LAUNCH=1` 或测试日志。
- **参与贡献：** [`CONTRIBUTING.md`](CONTRIBUTING.md) —— 构建/测试流程、ABI 与链接卫生约束、升级 `llama.cpp`，以及新增插件的方法。
- **FlagOS 生态：** [GitHub 上的 FlagOS](https://github.com/flagos-ai) · [FlagTree](https://github.com/flagos-ai/FlagTree) · [FlagGems](https://github.com/flagos-ai/FlagGems) · [FlagMega](https://github.com/flagos-ai/FlagMega)

# 许可证

Apache License 2.0，见 [`LICENSE`](LICENSE)。

`ggml-fl/providers/spacemit/plugin/` 下从上游 llama.cpp / `spacemit-com/llama.cpp` 移植的 SpacemiT / ggml 内核例程遵循上游 [llama.cpp](https://github.com/ggml-org/llama.cpp) 的 MIT 许可证（见 [`licenses/LICENSE-llama.cpp`](licenses/LICENSE-llama.cpp)）。
