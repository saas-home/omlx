# oMLX Project Documentation

## Project Overview

oMLX is a high-performance LLM inference server specifically optimized for Apple Silicon (Mac). It provides a robust, production-ready environment for serving large language models (LLMs), vision-language models (VLMs), embeddings, and rerankers.

### Core Features
- **Continuous Batching:** High-throughput request processing via mlx-lm's `BatchGenerator`.
- **Tiered KV Cache:** A sophisticated paged cache system with two tiers:
  - **Hot Tier (RAM):** For frequently accessed blocks, managed by `PagedCacheManager`.
  - **Cold Tier (SSD):** Offloads blocks to SSD in safetensors format via `PagedSSDCacheManager` to preserve context across restarts.
- **Multi-Model Serving:** LRU-based memory management, TTL-based unloading, and model pinning via `EnginePool`.
- **API Compatibility:** Drop-in replacement for OpenAI and Anthropic APIs.
- **Native macOS Integration:** Includes a PyObjC-based menu bar app for management and monitoring.
- **Tool Calling & Structured Output:** Support for various model-specific tool calling formats and JSON schema validation.
- **MCP Support:** Integration with the Model Context Protocol for tool execution.

## Deep Dive Architecture

The system is built on a modular architecture designed for concurrency and memory efficiency:

### Server & API Layer
- **FastAPI Server (`omlx/server.py`):** The entry point for all API requests. It handles authentication, request validation, and routes requests to the appropriate engine.
- **API Adapters (`omlx/api/`):** Specialized modules for OpenAI and Anthropic compatibility, including tool calling parsers and response formatters.

### Model & Engine Management
- **EnginePool (`omlx/engine_pool.py`):** Manages the lifecycle of multiple models.
  - **LRU Eviction:** Automatically unloads least recently used models to stay within `max_model_memory`.
  - **Pinned Models:** Specific models can be "pinned" to prevent eviction.
  - **Pre-load Memory Check:** Validates if a model can fit in memory *before* attempting to load it.
- **Base Engine (`omlx/engine/base.py`):** Abstract base class defining the engine interface.
- **BatchedEngine (`omlx/engine/batched.py`):** Provides continuous batching for LLMs.
- **VLMEngine (`omlx/engine/vlm.py`):** Specialized for vision models, handling image preprocessing and vision feature caching.

### Inference & Scheduling
- **EngineCore (`omlx/engine_core.py`):** The heart of the inference engine. It runs the generation loop and manages the interaction between the scheduler and the model.
  - **MLX Executor:** GPU operations are serialized onto a single thread (`mlx-global`) to prevent Metal command buffer races.
- **Scheduler (`omlx/scheduler.py`):** Implements continuous batching logic using `mlx-lm.generate.BatchGenerator`.
  - **Admission Control:** Rejects or pauses requests based on current memory pressure.
  - **Prefill Progress:** Tracks and reports prefill percentage for long inputs.

### Memory & Cache Management
- **PagedCacheManager (`omlx/cache/paged_cache.py`):** Implements block-based paged KV cache (vLLM style).
  - **Prefix Caching:** Uses chain hashing (SHA-256) to identify and reuse cached prefixes across different requests.
  - **Copy-on-Write (COW):** Efficiently shares memory between requests until a modification is needed.
- **ProcessMemoryEnforcer (`omlx/process_memory_enforcer.py`):** Monitors total Metal memory usage and enforces system-wide limits.
  - **Watermarks:** Uses "soft" (admission pause) and "hard" (LRU eviction + in-flight abort) thresholds to maintain system stability.
- **Memory Monitor (`omlx/memory_monitor.py`):** Provides real-time stats on GPU and system memory usage.

## Key Directories

- `omlx/`: Core application logic.
  - `adapter/`: Model-specific adapters (e.g., Harmony, Qwen).
  - `api/`: API models, utilities, and tool calling logic.
  - `cache/`: Paged cache, SSD cache, and prefix caching implementations.
  - `engine/`: Specialized engines (Batched, VLM, Embedding, Audio, etc.).
  - `mcp/`: Model Context Protocol client and manager.
  - `models/`: Model wrappers and loading patches.
  - `patches/`: Runtime monkey-patches for libraries (e.g., `mlx-lm`, `transformers`).
- `packaging/`: Scripts and configuration for building the macOS app bundle.
- `tests/`: Comprehensive test suite covering units, integration, and benchmarks.
- `docs/`: Additional documentation and guides.

## Building and Running

### Prerequisites
- macOS 15.0+ (Sequoia)
- Apple Silicon (M1/M2/M3/M4)
- Python 3.11+

### Installation

```bash
# Clone and install in editable mode with all extras
git clone https://github.com/jundot/omlx.git
cd omlx
pip install -e ".[dev,mcp,grammar,audio,paroquant]"
```

### Running the Server

```bash
# Basic usage
omlx serve --model-dir ~/models

# High-concurrency configuration with SSD cache
omlx serve --model-dir ~/models \
  --max-concurrent-requests 16 \
  --paged-ssd-cache-dir ~/.omlx/cache \
  --max-model-memory 32GB
```

## Development Conventions

- **Language:** Python 3.11+ (asyncio-heavy).
- **Concurrency:** Most core logic is async. GPU operations are offloaded to a dedicated `mlx-global` thread.
- **Code Style:** Strictly follow `black` and `ruff`.
- **Type Safety:** Mandatory type hints; verified with `mypy`.
- **Testing:**
  - `pytest`: Runs the full suite.
  - `pytest -m "not slow"`: Skips long-running model loading tests.
- **Error Handling:** Use custom exceptions from `omlx.exceptions` for consistent error reporting.
- **Logging:** Uses structured logging with `omlx.logging_config`.

## Documentation References

- `README.md`: General overview and quickstart.
- `docs/CONTRIBUTING.md`: Detailed contribution guidelines.
- `docs/oQ_Quantization.md`: Documentation for quantization features.
- `packaging/README.md`: Details on the macOS app build process.
