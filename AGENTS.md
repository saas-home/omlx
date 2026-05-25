# oMLX — Agent Quick Reference

## Repo at a Glance

Python package (`omlx`), LLM inference server on Apple Silicon via MLX.
macOS 15+ · Apple Silicon (M1–M4) · Python 3.11+

Entry points: `omlx.cli:main` → `omlx server.py` (FastAPI)

## Dev Commands

```bash
pip install -e ".[dev]"            # install
pytest                              # all (slow + integration)
pytest -m "not slow"                # fast tests only (default per pytest.ini)
black .                             # format (line-length 88)
ruff check .                        # lint (ignores E501, B905)
mypy omlx                           # typecheck (ignore_missing_imports = true)
```

## Server

```bash
omlx serve --model-dir ~/models     # start
omlx serve --model-dir ~/models --api-key SECRET  # auth on
```

Settings persist to `~/.omlx/settings.json`; CLI flags override.

Admin web UI: `http://localhost:8000/admin` (chat: `/admin/chat`)

## macOS App Build

```bash
cd packaging
python build.py                     # full build (venvstacks + .app + DMG)
python build.py --skip-venv         # skip venvstacks, reuse envs
python build.py --dmg-only          # DMG from existing build
```

Requires `venvstacks` (`pip install venvstacks`). See `packaging/README.md`.

## Tests

- `tests/conftest.py` provides `mock_tokenizer`, `mock_model`, `mock_model_config`, `tmp_cache_dir`, `sample_request`
- Use `@pytest.mark.slow` for tests that load real models (default: excluded)
- Use `@pytest.mark.integration` for tests requiring a running server (default: excluded)
- `tests/fixtures/` — shared test data
- `tests/integration/` — integration tests
- `tests/mocks.py` — additional mock helpers
- `pytest.ini` sets `-m "not slow and not integration"` as default

## Architecture (key files)

| Area | File(s) |
|------|---------|
| Server/API | `omlx/server.py`, `omlx/api/` |
| Engine pool & lifecycle | `omlx/engine_pool.py`, `omlx/engine/` |
| Inference core | `omlx/engine_core.py`, `omlx/scheduler.py` |
| Cache stack | `omlx/cache/` (paged_cache, prefix_cache, paged_ssd_cache) |
| Memory | `omlx/process_memory_enforcer.py`, `omlx/memory_monitor.py` |
| Model discovery & settings | `omlx/model_discovery.py`, `omlx/model_settings.py` |
| CLI | `omlx/cli.py` |
| Config & settings | `omlx/config.py`, `omlx/settings.py` |
| MCP | `omlx/mcp/` |
| Admin UI | `omlx/admin/` |
| Patches (mlx-lm, transformers) | `omlx/patches/` |

## Gotchas

- **Pinned git deps**: `mlx-lm`, `mlx-vlm`, `mlx-embeddings`, `mlx-audio`, `dflash-mlx` are pinned to specific commits in `pyproject.toml`. Do not let the resolver override them.
- **No torch for VLM**: `mlx-vlm` custom processors bypass `AutoProcessor` — torch is not required for VLM inference.
- **GPU serialisation**: Metal operations go through a single `mlx-global` thread to avoid command buffer races.
- **Settings**: `~/.omlx/settings.json` persists CLI choices; `~/.omlx/logs/server.log` has structured app logs; Homebrew service log is at `$(brew --prefix)/var/log/omlx.log`.
- **Generated files**: `_build_info.py`, `_engine_commits.json`, `tailwindcss-*` are build artifacts — never commit them.
- **Model discovery**: models are auto-detected from `--model-dir` subdirectories. Two-level paths like `mlx-community/model-name/` are supported.
- **Homebrew formula**: `Formula/omlx.rb` is auto-updated by CI on release.

## Optional Extras

`pip install -e ".[grammar|mcp|modelscope|audio|paroquant]"`

## Existing Documentation

- `GEMINI.md` — detailed architecture and dev conventions
- `docs/CONTRIBUTING.md` — contribution guidelines
- `packaging/README.md` — macOS app build details
- `README.md` — user-facing overview and install
