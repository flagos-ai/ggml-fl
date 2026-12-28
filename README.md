<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
  <a href="https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0"><img src="https://img.shields.io/badge/llama.cpp-v1.2.0-4B5563" alt="llama.cpp v1.2.0"></a>
  <a href="#supported-hardware-and-models"><img src="https://img.shields.io/badge/providers-SpacemiT%20K3%20%7C%20Iluvatar%20BI--V150-0E7490" alt="Providers: SpacemiT K3 | Iluvatar BI-V150"></a>
  <a href="https://github.com/flagos-ai"><img src="https://img.shields.io/badge/ecosystem-FlagOS-1F2937" alt="FlagOS Ecosystem"></a>
</p>

<h1 align="center">ggml-fl</h1>

<p align="center"><b>English</b> · <a href="README_cn.md">简体中文</a></p>

<p align="center"><b>Hardware acceleration for llama.cpp in the FlagOS ecosystem</b></p>

ggml-fl is an out-of-tree backend for ggml, built on top of [FlagOS](https://flagos.io), a unified open-source AI system software stack. For how to build and run it, see the [ggml-fl Overview](https://docs.flagos.io/projects/ggml-fl-en/en/latest/overview.html) in the user manual.

With ggml-fl, you keep `llama.cpp`'s own inference tools on hardware the FlagOS ecosystem supports: load a GGUF model, generate text locally with `llama-completion`, or serve requests through `llama-server`.

ggml, the tensor library underneath `llama.cpp`, defines a unified backend interface so one application can use the compute of different hardware. ggml-fl implements that interface and is loaded at runtime. Hardware developers can adapt and optimize kernels independently, without modifying upstream `llama.cpp` source.

> **Current version** · This project pins llama.cpp **v1.2.0** (`b13368`).
>
> **ggml-fl v0.1.0 acceptance** · Cloud SpacemiT K3 passed hardware acceptance with llama.cpp `b13186`. The Iluvatar CoreX provider for BI-V150 remains a work in progress (WIP); this round used a mock CoreX driver on the host, and the BI-V150 measurements below come from earlier hardware tests.

- [Architecture](#architecture) · [Features](#features)
- [Supported hardware and models](#supported-hardware-and-models) · [Getting Started](#getting-started)
- [Performance](#performance) · [Documentation](#documentation)
- [Community](#community) · [License](#license)

---

# Architecture

![ggml-fl architecture: stock llama.cpp, the shared L0 core, the C11 dlopen ABI boundary and isolated vendor plugins](docs/assets/architecture-light.svg)

ggml-fl is an out-of-tree backend that builds against unmodified llama.cpp. Set `GGML_BACKEND_PATH` to `libggml-fl.so` to load the backend from a stock llama.cpp executable. By default, the backend looks for provider plugins in the same directory.

| Component | Responsibility |
| --- | --- |
| Shared runtime core (L0) | Registers devices, manages buffers, caches execution plans and collects diagnostics. |
| Hardware adapter | Reports operator support to ggml and translates each graph split into execution steps for the device. |
| Provider plugin | The backend loads each plugin with `dlopen` and calls it through a versioned C11 interface. Only the corresponding `libflagos-provider-<vendor>.so` links the vendor SDK, keeping the shared backend independent of vendor libraries. |

**SpacemiT K3** runs RVV 1.0 and IME2 kernels on A100 AI cores through SPERT. By default, the plugin (ABI v4) submits each graph split in one launch.

**Iluvatar BI-V150** uses CoreX to run kernels compiled ahead of time with [FlagTree](https://github.com/flagos-ai/FlagTree), with support for autotuning and CoreX graph capture. Kernel sources include [FlagGems](https://github.com/flagos-ai/FlagGems), optional FlagGems-vllm kernels and local Triton implementations.

The architectural contract is the **plugin boundary**: `libggml-fl.so` links zero vendor SDKs. Hardware runtimes, drivers and AOT kernel bundles live strictly behind C11 `dlopen` plugin ABIs, so new FlagOS hardware targets can be added without modifying `llama.cpp` or coupling the shared core to vendor toolchains. The [core architecture guide](https://github.com/flagos-ai/ggml-fl/blob/main/ggml-fl/core/README.md) explains how the runtime handles device memory, tensor views, synchronization and resource cleanup.

# Features

ggml-fl provides the capabilities below; each is covered in detail on the manual's [Features](https://docs.flagos.io/projects/ggml-fl-en/en/latest/features.html) page.

- **Drop-in backend for stock llama.cpp**
- **Plugin boundary with zero vendor SDKs in the core**
- **Native and FlagGems AOT execution**
- **Extensible provider model**
- **Host-testable without hardware**
- **Reproducible acceptance harnesses**
- **Works together with FlagMega on SpacemiT K3**
- **Two providers, two maturity levels**

# Supported hardware and models

## Hardware providers

| Provider | Device name | Execution stack | `MUL_MAT` weight types | Model classes tested across revisions |
| --- | --- | --- | --- | --- |
| **SpacemiT K3** (A100 AI cores) | `FlagOS:SpacemiT:0` | `spine-runtime` (`libspert`) + RVV 1.0 / IME2 (INT8/INT4/INT5 + FP16 dense `Q4_0`/`Q4_1`/`Q4_K` + lossless `BF16` and 3-D `q4_k_native_32x256` + compact `Q6_K` LM-head, ABI v4) | `Q4_0`, `Q4_1`, `Q4_K`, `Q5_0`, `Q5_K`, `Q8_0`, `Q6_K`, `BF16`, `F32` (plus 3-D expert `MUL_MAT_ID` for MoE) | Dense `Q4_0` / `Q4_K_M` (Llama / Qwen3), Hybrid GDN (Qwen3.5), MoE (`Qwen3.6-35B-A3B`), QSA + Hybrid GDN + MoE (`Qwen4-35B-A3B` `Q4_0` / `Q4_K_M`; MTP replay functional at `splits = 1`) |
| **Iluvatar BI-V150** (`ivcore11`, WIP) | `FlagOS:Iluvatar:0` | CoreX Driver API (`libcuda.so` only) + FlagGems (`_iluvatar`), `FlagGems-vllm` and `tools/kernels/` AOT `.cubin` (`triton.compile` + CoreX SME + autotune) + CoreX graph capture | `F32`, `F16`, `BF16` (`linear_kernel` with CoreX SME, `mv_ws` small-M GEMV, `mv_kernel`, `bmm_kernel`), plus `Q4_0` (W4A16 decode and 2-step dequant+linear prefill) and `Q8_0` (W8A16) via load-time lossless repacking (and 3-D expert `MUL_MAT_ID` for MoE) | Dense FP16 (`Qwen3-0.6B/4B-F16`), Dense `Q4_0`/`Q8_0` (`Qwen3-0.6B/4B-Q4_0`, `Qwen3-0.6B-Q8_0`), MoE `Q4_0` (`OLMoE-1B-7B-Q4_0`), Hybrid GDN (`Qwen3.5-0.8B-Q8_0`) |

**ggml-fl v0.1.0 hardware acceptance covered cloud SpacemiT K3 only.** The release includes the Iluvatar CoreX provider for BI-V150 as a work in progress (WIP). CoreX integration was checked with a mock driver on the host; BI-V150 hardware was outside this round. All BI-V150 measurements come from earlier hardware tests.

## Supported models

ggml-fl loads standard GGUF files through `llama.cpp`; which architectures run on a provider follows from its operator coverage — anything the provider does not implement falls back to `ggml-cpu`. The table lists the model families exercised in hardware testing.

| Model | Architecture | Quantization | Providers covered | Status |
| --- | --- | --- | --- | --- |
| Qwen3-0.6B / 4B | Dense (Llama / Qwen3) | `Q4_0`, `Q4_K_M`, `Q8_0`, `F16` | SpacemiT K3, Iluvatar BI-V150 | Measured on both providers |
| Qwen3.5 | Hybrid GDN | `Q4_0`, `Q4_K_M` | SpacemiT K3 | Measured |
| Qwen3.5-0.8B | Hybrid GDN | `Q8_0` | Iluvatar BI-V150 | Measured |
| Qwen3.6-35B-A3B | MoE | `Q4_0`, `UD-Q4_K_M` | SpacemiT K3 | Measured with 2 short requests per quant (`d0`) |
| Qwen4-35B-A3B | QSA + hybrid GDN + MoE | `Q4_0`, `Q4_K_M` | SpacemiT K3 | Measured; MTP replay functional at `splits = 1` |
| OLMoE-1B-7B | MoE | `Q4_0` | Iluvatar BI-V150 | Measured |

Dense, hybrid GDN and MoE graphs are all covered; models outside this list run wherever the operators they need are implemented, with the remaining operators executing on `ggml-cpu`. Weight types, SpacemiT K3 load-time weight conversion and operator coverage are on the manual's [Supported hardware, models and operators](https://docs.flagos.io/projects/ggml-fl-en/en/latest/supported-hardware.html) page.

# Getting Started

ggml-fl builds out of tree against an unmodified `llama.cpp` checkout and installs as a ggml backend plus one plugin per hardware provider. Start with the requirements for your target. You can try the simulated host test build without accelerator hardware or build directly for real hardware.

## Requirements

`ggml-fl` builds a single dynamically loaded ggml backend (`libggml-fl.so`) plus per-vendor hardware provider plugins against unmodified upstream `llama.cpp`. Stock `llama.cpp` binaries load it at runtime through `GGML_BACKEND_PATH`, so no fork of the runtime or the model loader is needed.

| Requirement | Notes |
| --- | --- |
| Unmodified `llama.cpp` | Pinned to release tag `v1.2.0` (`b13368`) and checked out as the `llama.cpp/` git submodule. Reuse an existing local checkout at `v1.2.0` with `-DFLAGOS_LLAMA_CPP_DIR=/path/to/llama.cpp` instead of the submodule. |
| CMake | 3.18 or later (`cmake_minimum_required(VERSION 3.18)`). |
| Ninja | Used as the generator for the hardware builds (`-G Ninja`). |
| Python | 3.8 or later, for the provider acceptance harnesses. |
| Host | Linux or macOS. |
| Host test devices | Both providers ship host test devices — a multi-tile K3 simulator and a below-plugin `PROT_NONE` mock CoreX driver that catches any accidental host dereference of device memory — so core, loader and op-dispatch tests run without accelerator hardware. |

**SpacemiT K3**

| Requirement | Notes |
| --- | --- |
| GCC | GCC >= 15 with SpacemiT IME2 instructions (`-march=rv64gcv_zfh_zvfh_zba_zicbop_xsmtvdotii`). |
| spine-runtime | [SpacemiT spine-runtime 0.7.2](https://github.com/spacemit-com/spine-runtime/releases/tag/0.7.2) (`libspert`) for ggml-fl v0.1.0. Earlier tests also used `0.6.3`. |
| `FLAGOS_SPACEMIT_SPERT_DIR` | Set to the SDK installation prefix. The build example assumes you extracted the Linux riscv64 SDK under `$HOME`; for a system installation, set it to the prefix, such as `/usr/local`. See [SDK download and verification](TESTING.md#2-environment-setup). |
| Mutually exclusive option | Do not combine `GGML_FLAGOS_SPACEMIT=ON` with `GGML_CPU_RISCV64_SPACEMIT=ON` in the same build: both claim K3 TCM resources. |

**Iluvatar BI-V150 (WIP)**

| Requirement | Notes |
| --- | --- |
| Iluvatar CoreX SDK | Default `/usr/local/corex`, tested against `4.5.0`. Override with `-DFLAGOS_ILUVATAR_COREX_DIR=/path/to/corex`. |
| Link scope | The plugin links only `libcuda.so` (zero `libcublas`, zero `libcudart`). |
| Kernel build environment | A Python environment on the CoreX host with [FlagTree](https://github.com/flagos-ai/FlagTree), [FlagGems](https://github.com/flagos-ai/FlagGems) (`_iluvatar` backend; optionally `FlagGems-vllm` for `GATED_DELTA_NET` and MoE routing) and PyTorch, used to compile and autotune the offline AOT `.cubin` kernel bundle via `triton.compile`. |
| Pinned runtime | Matching the [FlagOS `iluvatar-corex4.5.0` runtime](https://flagos-ai.github.io/release-info/runtime/iluvatar-corex4.5.0/): `torch==2.10.0+corex.4.5.0`, `flag_gems==5.4.0`, `flagtree==0.7.1a1+iluvatar3.6` / `triton==3.6.0`, or upstream `FlagGems` `master`. |

For either the simulator or a hardware build, clone the repository with its submodules. Run the remaining commands from the repository root.

```bash
git clone --recurse-submodules https://github.com/flagos-ai/ggml-fl.git
cd ggml-fl
```

## Validate device discovery and operator dispatch on the simulator

This walkthrough uses the simulated host test build, so no accelerator hardware is needed. The K3 simulator and mock CoreX driver let you check device discovery and operator dispatch on Linux or macOS; use real hardware for performance measurements.

```bash
cmake -S . -B build-host -DCMAKE_BUILD_TYPE=Release \
  -DGGML_FLAGOS_SPACEMIT=ON  -DFLAGOS_SPACEMIT_HOST_TEST_DEVICE=ON \
  -DGGML_FLAGOS_ILUVATAR=ON  -DFLAGOS_ILUVATAR_HOST_TEST_DEVICE=ON
cmake --build build-host -j --target \
  ggml-fl flagos-checks test-backend-ops llama-bench
```

> On macOS, add `-DGGML_METAL=OFF -DGGML_BLAS=OFF` to test the simulated FlagOS devices in isolation. To reuse an existing local `llama.cpp` checkout at `v1.2.0` instead of the submodule, pass `-DFLAGOS_LLAMA_CPP_DIR=/path/to/llama.cpp`.

Run the core, provider and SpacemiT executor checks (host and mock SPERT) via CTest:

```bash
(cd build-host && ctest -L flagos --no-tests=error --output-on-failure)
```

Load `libggml-fl.so` into stock `llama.cpp` via `GGML_BACKEND_PATH` (the backend locates sibling `libflagos-provider-*.{so,dylib}` plugins automatically beside itself):

```bash
GGML_BACKEND_PATH="$PWD/build-host/bin/libggml-fl.so" \
  ./build-host/bin/llama-bench --list-devices

GGML_BACKEND_PATH="$PWD/build-host/bin/libggml-fl.so" \
  ./build-host/bin/test-backend-ops test -b FlagOS:SpacemiT:0 -o ADD
```

`llama-bench --list-devices` must show the FlagOS device, and `test-backend-ops` must report the selected backend, exit code 0 and a positive case count with every case passing. A support listing or zero executed cases cannot count as a pass.

## Build and run on real hardware

Once device discovery and operator dispatch are verified on the simulator, build for your target as described in [Installation](#installation) — SpacemiT K3 or Iluvatar BI-V150. You can skip the simulator if you have hardware.

## Installation

`ggml-fl` is an out-of-tree superbuild: it integrates the unmodified `llama.cpp/` submodule (pinned to release tag `v1.2.0`, `b13368`) and the `ggml-fl/` sources, and produces `libggml-fl.so` together with the enabled `libflagos-provider-*.{so,dylib}` plugins. Choose the instructions for your device. You can run directly from the build directory.

### SpacemiT K3

**1. Build:** the hardware build enables only the SpacemiT provider and points `FLAGOS_SPACEMIT_SPERT_DIR` at the spine-runtime 0.7.2 SDK directory. The example assumes you extracted the Linux riscv64 SDK under `$HOME`; for a system installation, change `FLAGOS_SPACEMIT_SPERT_DIR` to the prefix, such as `/usr/local`.

```bash
cmake -S . -B build-spacemit -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DGGML_FLAGOS_SPACEMIT=ON -DGGML_FLAGOS_ILUVATAR=OFF \
  -DFLAGOS_SPACEMIT_SPERT_DIR="$HOME/spine-runtime.riscv64.0.7.2"
cmake --build build-spacemit --target \
  ggml-fl flagos-provider-spacemit \
  flagos-checks \
  test-backend-ops llama-bench llama-completion llama-perplexity llama-server
```

Do not combine `GGML_FLAGOS_SPACEMIT=ON` with `GGML_CPU_RISCV64_SPACEMIT=ON` in the same build: both claim K3 TCM resources.

**2. Run:**

```bash
GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/llama-bench --list-devices

GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/test-backend-ops test -b FlagOS:SpacemiT:0

GGML_BACKEND_PATH="$PWD/build-spacemit/bin/libggml-fl.so" \
  ./build-spacemit/bin/llama-completion -m /path/to/model.gguf -ngl 999 -p "Hello" -n 64
```

### Iluvatar BI-V150

The Iluvatar CoreX provider for BI-V150 is a work in progress (WIP): this round used a mock CoreX driver on the host. You can build the provider independently. Prepare a compatible AOT kernel bundle before running inference on BI-V150.

**1. Build:** build `ggml-fl` with the Iluvatar provider enabled:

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

**2. Compile and autotune the FlagGems (`_iluvatar`) AOT kernel bundle:**

```bash
# In a container with the pinned FlagOS CoreX 4.5.0 runtime, activate the environment:
unset PYTHONPATH && source /opt/flagos-venv/bin/activate && export PYTHONPATH=/opt/flagtree

python ggml-fl/providers/iluvatar/tools/compile_kernels.py \
  --flaggems-ext-src "/path/to/FlagGems-vllm" \
  --autotune-mode multi-config --autotune-top-k 3 \
  --out-dir "$HOME/flagos-iluvatar-kernels" --verify
```

Pass `--flaggems-src /path/to/FlagGems` to compile from a local FlagGems source checkout instead of the installed package; omit `--flaggems-ext-src` when the extension kernels (`GATED_DELTA_NET` and MoE `moe_align_block_size`) are not needed; use `--autotune-mode offline` for a smaller single-config bundle instead of `--autotune-mode multi-config --autotune-top-k 3` (which emits Top-K `.cubin` per shape bucket for runtime selection through `cuEvent` with `GGML_FLAGOS_AUTOTUNE=on`); pass `--no-runtime-dim-shim` to disable the experimental runtime-dim AST adapter; or pass `--filter-id <prefix1,prefix2> --update-bundle` to rebuild selected kernel families in an existing bundle. This writes `$HOME/flagos-iluvatar-kernels/iluvatar/ivcore11/manifest.json` (`schema_version: 2`) and the SHA-256 verified `.cubin` artifacts, and `--verify` compares the compiled kernels against PyTorch reference outputs on the GPU. The measured `multi-config top-k=3` bundle (built on `flag_gems==5.3.5` + `FlagGems-vllm` + `providers/iluvatar/tools/kernels/`) contains `2,812` kernels; current FlagOS `iluvatar-corex4.5.0` containers ship `flag_gems==5.4.0`.

**3. Run:** point `GGML_FLAGOS_KERNEL_DIR` at the compiled bundle root (or place the bundle under `<prefix>/share/ggml/flagos/iluvatar/ivcore11/`, where the installed plugin discovers `manifest.json` relative to itself):

```bash
export GGML_BACKEND_PATH="$PWD/build-iluvatar/bin/libggml-fl.so"
export GGML_FLAGOS_KERNEL_DIR="$HOME/flagos-iluvatar-kernels"

./build-iluvatar/bin/llama-bench --list-devices
./build-iluvatar/bin/test-backend-ops test -b FlagOS:Iluvatar:0
./build-iluvatar/bin/llama-completion -m /path/to/model.gguf -ngl 999 -p "Hello" -n 64
```

### Optional installation to a prefix

You can run directly from the build directory. To install the backend, enabled plugins and public headers after building, choose the matching build directory below.

```bash
build=build-spacemit  # BI-V150: build=build-iluvatar
prefix="$HOME/.local/ggml-fl"
cmake --install "$build/ggml-fl" --prefix "$prefix"
```

The default installation places the backend and plugins together in `bin/`. Use the matching build’s tools to check the installed backend.

```bash
export GGML_BACKEND_PATH="$prefix/bin/libggml-fl.so"
"$build/bin/llama-bench" --list-devices
```

For Iluvatar, keep `GGML_FLAGOS_KERNEL_DIR` set or copy the contents of the bundle’s `iluvatar/ivcore11/` directory to `$prefix/share/ggml/flagos/iluvatar/ivcore11/` so the installed plugin can find `manifest.json`.

To also install the llama.cpp tools, enable tool installation and build all targets in the same configured directory.

```bash
cmake -S . -B "$build" -DLLAMA_TOOLS_INSTALL=ON -DLLAMA_TESTS_INSTALL=OFF
cmake --build "$build"
cmake --install "$build" --prefix "$prefix"
```

Core and provider switches are listed in the manual's [Runtime configuration](https://docs.flagos.io/projects/ggml-fl-en/en/latest/runtime-configuration.html); acceptance harnesses and pass criteria are in [TESTING.md](TESTING.md).

# Performance

ggml-fl v0.1.0 hardware acceptance covered cloud SpacemiT K3 only. The Iluvatar CoreX provider for BI-V150 is a work in progress (WIP): CoreX integration was checked with a mock driver on the host, and all BI-V150 measurements come from earlier hardware tests.

## ggml-fl v0.1.0 on cloud SpacemiT K3

Measured 2026-12-22 with ggml-fl `5e89a45`, SPERT 0.7.2 and llama.cpp `b13186`. The quick suite passed 59/59 checks and the separate model checks passed 60/60 across four models. Both 4B runs checked cache behavior and four-slot functionality, leaving concurrent performance unmeasured; the original model acceptance runs skipped cache and server checks for both 35B variants. The single-slot measurements below were separate.

**Throughput gain over stock llama.cpp on the same board's CPU.** `llama-bench` used eight threads, Flash Attention and an empty context with three repetitions and microbatch 128. PP128 processes 128 prompt tokens; TG32 generates 32 tokens in a separate test. Both sides used `-lm none` for 4B and lazy mmap for 35B.

| GGUF model | PP128 vs CPU | TG32 vs CPU |
| --- | ---: | ---: |
| `Qwen3-4B-Q4_0` | +1,133.83% | +119.62% |
| `Qwen3-4B-Q4_K_M` | +1,174.34% | +114.65% |
| `Qwen3.6-35B-A3B-UD-Q4_K_M` | +674.46% | +119.13% |
| `Qwen_Qwen3.6-35B-A3B-Q4_0` | +599.50% | +143.02% |

**4B throughput gains over CPU by starting depth.** Each variant passed 6/6 checks in a separate depth run. Each side used microbatch 512 with one sample per cell. Depth `d` counts tokens already in context. Generation slowed on both sides at greater depth, more sharply on CPU.

| 4B quantization | TG32 d0 | TG32 d1024 | TG32 d4096 | PP512 d4096 |
| --- | ---: | ---: | ---: | ---: |
| Q4_0 | +113.78% | +123.48% | +438.45% | +693.87% |
| Q4_K_M | +115.89% | +116.63% | +411.46% | +749.61% |

**Throughput vs FlagOS `afcde02`.** Nine depth-zero `llama-bench` comparisons covered four variants with lazy mmap. On 4B, `Q4_0` PP512 rose 8.41% and `Q4_K_M` PP128 rose 17.29%. TG32 was effectively flat (+0.27% and −0.08%, respectively). On 35B, PP128 rose 26.07% for `UD-Q4_K_M` and 11.23% for `Q4_0`.

**Process time.** In a separate 35B `Q4_0` probe, time outside the timed PP128 sample averaged 49.7 s on `afcde02` and 57.9 s on `5e89a45`. The cause remains open.

**4B `Q4_K_M` quality.** In the four-chunk acceptance run, forced and automatic Flash Attention each triggered a PPL warning (+2.82% vs CPU). Mean batch KLD was 0.040083. Both metrics met the +5% and 0.05 limits. Fast mode skipped single-token KLD. A separate eight-chunk check covered microbatches of 512 and 1. At 512, PPL on `5e89a45` was +1.62% relative to the CPU's final PPL (10.4350) and +3.53% relative to the KL tool's reconstructed reference (10.242750); the acceptance script uses the CPU's final PPL as its denominator.

**Single-slot HTTP serving, absolute results.** Both 4B variants completed the full prompt grid. The first two metrics use 512 fresh tokens, with server prompt time for throughput and client time to first data for TTFT. Decode adds four fresh tokens to each cached depth and generates 128 tokens. Each cell reports the median of three runs.

| 4B quantization | Server PP512 (tokens/s) | Client TTFT (ms) | Client decode d0 / d1024 / d4096 (tokens/s) |
| --- | ---: | ---: | ---: |
| Q4_0 | 281.64 | 1819.43 | 11.68 / 10.01 / 7.91 |
| Q4_K_M | 242.78 | 2110.51 | 10.03 / 8.77 / 7.12 |

With 4096 cached tokens and 110 new tokens, both variants exceeded the tool's 1 s target for first data (medians of 1304.34 and 1422.77 ms). Each 35B variant handled just two short requests at d0 with four fresh tokens and 32 generated tokens; 35B prompt lengths were not swept and concurrent throughput was not measured. Five supplemental functional checks are separate from model acceptance.

## Iluvatar BI-V150 serving

Historical `llama-server` measurements (2026-12) on BI-V150 hardware at `FlagOS:Iluvatar:0` with 2,812 AOT kernels. The host mock checks integration only. These measurements used BI-V150 hardware (`ivcore11`, CoreX 4.5.0, `llama.cpp` `b13186`, `flag_gems==5.3.5`, zero `libcublas`, `-ngl 999 -fa on -ub 1024 --cache-ram 0 --no-cache-prompt --override-kv qwen3.context_length=int:40960`, `g = 1024`, `24/24` cold-start runs PASS, `37/37` layers offloaded, `graph splits = [2]`).

| Model | `c` | `TTFT p50 (p=1k / 4k / 32k)` | `TPOT p50 (p=1k / 4k / 32k)` | `Per-Req (p=1k / 32k)` | `Total Out (p=1k / 32k)` | Peak VRAM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen3-4B-Q4_0-pure` | `1` | `323.0 / 845.6 / 13,947.2 ms` | `12.78 / 14.49 / 31.58 ms` | **78.23 / 31.67 t/s** | **76.34 / 22.13 t/s** | `7,474 MiB` |
| `Qwen3-4B-Q4_0-pure` | `2` | `512.7 / 1,614.2 / 13,316.8 ms` | `19.42 / 22.85 / 55.29 ms` | **51.49 / 14.64 t/s** | **100.43 / 24.44 t/s** | `12,262 MiB` |
| `Qwen3-4B-f16` | `1` | `180.8 / 885.1 / 12,176.2 ms` | `20.77 / 22.48 / 39.63 ms` | **48.14 / 25.24 t/s** | **47.77 / 19.42 t/s** | `12,972 MiB` |
| `Qwen3-4B-f16` | `2` | `701.3 / 1,046.5 / 12,479.5 ms` | `24.87 / 28.39 / 60.78 ms` | **40.20 / 13.77 t/s** | **78.30 / 23.41 t/s** | `17,760 MiB` |

Three earlier model acceptance runs on BI-V150 hardware passed 96/96 checks across seven configurations. The cold-start serving runs above were counted separately.

Full results, reproduction commands and earlier K3 serving and acceptance runs are in the manual's [Performance](https://docs.flagos.io/projects/ggml-fl-en/en/latest/performance.html) page and in the repository reports: [K3 benchmarks](docs/spacemit-k3-benchmarks.md), [BI-V150 benchmarks](docs/iluvatar-biv150-benchmarks.md), [K3 model results](docs/spacemit-qwen4-results.md).

# Documentation

The full user manual — getting started, overview, user guide, release notes and reference — is published at <https://docs.flagos.io/projects/ggml-fl-en/en/latest/>.

The manual’s Markdown sources are in [`docs/ggml_fl_en/`](docs/ggml_fl_en/) (English) and [`docs/ggml_fl_zh/`](docs/ggml_fl_zh/) (Chinese).

---

# Community

- **Issues:** <https://github.com/flagos-ai/ggml-fl/issues> — bug reports, new provider proposals, and build/test questions. Include the CMake configure command, target hardware, and full `GGML_FLAGOS_TRACE_LAUNCH=1` or test log when reporting a failure.
- **Contributing:** [`CONTRIBUTING.md`](CONTRIBUTING.md) — build/test workflow, ABI and link-hygiene invariants, bumping `llama.cpp`, and adding a new provider.
- **FlagOS Ecosystem:** [FlagOS on GitHub](https://github.com/flagos-ai) · [FlagTree](https://github.com/flagos-ai/FlagTree) · [FlagGems](https://github.com/flagos-ai/FlagGems) · [FlagMega](https://github.com/flagos-ai/FlagMega)

# License

Apache License 2.0. See [`LICENSE`](LICENSE).

Ported SpacemiT / ggml kernel routines under `ggml-fl/providers/spacemit/plugin/` from upstream llama.cpp / `spacemit-com/llama.cpp` follow upstream [llama.cpp](https://github.com/ggml-org/llama.cpp)'s MIT License (see [`licenses/LICENSE-llama.cpp`](licenses/LICENSE-llama.cpp)).
