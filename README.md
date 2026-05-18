# Neuro Grid

FastAPI service with a LangGraph tool-calling chat API.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) and Python 3.11+
- Dependencies installed from the project root: `uv sync` (include dev tools with `uv sync --all-groups`)

- **Local / prod (Ollama):** `CHAT_MODEL=ollama:...` and [Ollama](https://ollama.com/) running with that model.
- **Dev (Groq):** `dev.env` sets `CHAT_MODEL=groq:llama-3.1-8b-instant`. Put your key in **`dev.env.local`** (copy from `dev.env.local.example`) or export **`GROQ_API_KEY`**. Get a key at [console.groq.com](https://console.groq.com/).

## Configuration

Environment variables drive the app. The repo includes **full templates** in the project root:

| File | When it applies |
|------|------------------|
| `.env` | Always loaded first (if present). Shared defaults. Does **not** override variables already set in your shell. |
| `local.env` | Loaded **after** `.env` when `ENVIRONMENT=local` (overrides duplicate keys). |
| `dev.env` | Loaded **after** `.env` when `ENVIRONMENT=dev` (overrides duplicate keys). |
| `prod.env` | Loaded **after** `.env` when `ENVIRONMENT=prod` (overrides duplicate keys). |

`staging.env` is supported the same way when `ENVIRONMENT=staging` and that file exists.

For `ENVIRONMENT=local` without a `local.env` file, only `.env` applies for that tier.

Use **`{ENVIRONMENT}.env.local`** (e.g. **`dev.env.local`**, gitignored) for secrets such as **`GROQ_API_KEY`**. Load order: `.env` → `{ENVIRONMENT}.env` → `{ENVIRONMENT}.env.local`. See `src/config/settings.py`.

**Run in dev mode with Groq:**

```bash
# In .env set ENVIRONMENT=dev, or:
export ENVIRONMENT=dev
# Create dev.env.local with GROQ_API_KEY=...
uv run serve
```

## Starting the server

Always run commands from the **project root** (the directory that contains `pyproject.toml`).

**Option A — project script (uses `HOST`, `PORT`, `RELOAD` from settings)**

```bash
uv run serve
```

**Option B — Uvicorn directly**

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

**Development (auto-reload on code changes)**

```bash
RELOAD=true uv run serve
```

or:

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

By default the app listens on **all interfaces** (`0.0.0.0`) and port **8000** unless you override `HOST` / `PORT`.

**Quick checks after start**

- Health: `curl -sS http://127.0.0.1:8000/health`
- API docs: open `http://127.0.0.1:8000/docs` in a browser

## Stopping the server

- If the process is in the **foreground** in your terminal, press **Ctrl+C** once and wait until Uvicorn exits.

- If you started it in the **background** (or from another machine) and know it is bound to port 8000 on this host:

  ```bash
  lsof -i :8000
  ```

  Note the **PID** in the second column, then:

  ```bash
  kill <PID>
  ```

  Use `kill -9 <PID>` only if a normal `kill` does not stop the process.

- To match a typical Uvicorn command line on this project:

  ```bash
  pkill -f 'uvicorn main:app'
  ```

  Narrow further if you run multiple apps (for example include `--port 8000` in your own `pkill` pattern).

After stop, `curl` to `/health` should fail with “connection refused” (or similar), confirming nothing is still listening on that port.
