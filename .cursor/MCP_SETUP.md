# Adding project-kit MCP tools to Cursor

The project-kit MCP server exposes four tools: **project_kit_obsidian_mcp**, **project_kit_domain_expert_mcp**, **project_kit_specter_mcp**, **project_kit_qa_validator_mcp**. In Cursor they may appear with an `mcp_` prefix (e.g. `mcp_project_kit_obsidian_mcp`). The system prompt tells the AI to use these by name. If you see **"spawn python ENOENT"**, use the venv Python path (Option A and §4 below).

**Compose files:** Use `docker-compose.yml` for MCP + postgres (`:5435`). For the **full app** (API + web + postgres `:5436`), use `compose.dev.yml` — see root [README.md](../README.md).

Add the server to Cursor so the AI can call the tools during the orchestration pipeline.

## 1. Install dependencies with Poetry (once)

From the project root:

```bash
make mcp-install
# or:  poetry install
```

Requires [Poetry](https://python-poetry.org/). The MCP SDK and the local `mcp_tools` package are installed into the Poetry venv. If you use Docker (Option D below), skip to section 2; no local Poetry install is required.

## 2. Add the server to Cursor MCP config

Cursor reads MCP server definitions from an **MCP configuration file**. Common locations:

- **Project:** `.cursor/mcp.json` in this repo (create it if missing)
- **User (Cursor settings):** Cursor Settings → MCP → "Edit Config" (opens the JSON file Cursor uses for your user)

Use **one** of the options below.

### Option A: Venv Python path (recommended — avoids "spawn python ENOENT")

Cursor often runs MCP without your shell PATH, so `python` or `poetry` may not be found. Use the **full path** to the Poetry venv’s Python:

1. From the project root run: `poetry env info -p`
2. Use that path + `/bin/python` as `command` in your config.

Example (replace the `command` path with the output of `poetry env info -p` + `/bin/python`):

```json
{
  "mcpServers": {
    "project-kit": {
      "command": "/home/nazeer/.cache/pypoetry/virtualenvs/project-kit-mcp-mwmocTL0-py3.12/bin/python",
      "args": ["-m", "mcp_tools.server"],
      "cwd": "/home/nazeer/Documents/devShack/project-kit",
      "env": {
        "OBSIDIAN_VAULT_PATH": "/path/to/your/obsidian-vault"
      }
    }
  }
}
```

- Replace `command` with your venv Python path (from `poetry env info -p` + `/bin/python`).
- Replace `cwd` with your project root and `OBSIDIAN_VAULT_PATH` with your Obsidian vault path.
- After `poetry install`, the venv path is stable unless you run `poetry env remove`.

### Option B: Using `make mcp` as the command

If you prefer the Makefile (and have `make` in your PATH):

```json
{
  "mcpServers": {
    "project-kit": {
      "command": "make",
      "args": ["mcp"],
      "cwd": "/home/nazeer/Documents/devShack/project-kit",
      "env": {
        "OBSIDIAN_VAULT_PATH": "/path/to/your/obsidian-vault"
      }
    }
  }
}
```

This runs `poetry run python -m mcp_tools.server` under the hood.

### Option C: Using `poetry` (only if Poetry is on Cursor’s PATH)

If your system has `poetry` on the PATH when Cursor starts the process:

```json
{
  "mcpServers": {
    "project-kit": {
      "command": "poetry",
      "args": ["run", "python", "-m", "mcp_tools.server"],
      "cwd": "/home/nazeer/Documents/devShack/project-kit",
      "env": {
        "OBSIDIAN_VAULT_PATH": "/path/to/your/obsidian-vault"
      }
    }
  }
}
```

If you see **"spawn python ENOENT"** or the server never starts, use Option A (venv Python path) instead.

### Option D: Docker (recommended — no local Poetry)

Use `command` and `args` so Cursor spawns the container and talks stdio. Use **`-f`** with the **absolute path** to `docker-compose.yml` so the config is found even if Cursor does not set `cwd`. Replace the path with your project root.

```json
{
  "mcpServers": {
    "project-kit": {
      "command": "docker",
      "args": [
        "compose",
        "-f",
        "/home/nazeer/Documents/devShack/project-kit/docker-compose.yml",
        "run",
        "--rm",
        "-T",
        "mcp"
      ]
    }
  }
}
```

**Environment variables:** Set `OBSIDIAN_VAULT_PATH` (and others) in a **`.env`** file in the project root, or in the `environment` section of the `mcp` service in `docker-compose.yml`. To use a host Obsidian vault, add a volume (e.g. `- /path/to/vault:/vault`) and set `OBSIDIAN_VAULT_PATH=/vault` in the container env.

## 3. Environment variables (optional)

| Variable | Used by | Description |
|----------|---------|-------------|
| `OBSIDIAN_VAULT_PATH` | obsidian_mcp | Path to your Obsidian vault (other repo). Required for real company rules. |
| `DOMAIN_EXPERT_KNOWLEDGE_PATH` | domain_expert_mcp | Override for knowledge directory (default: `mcp_tools/domain_expert_mcp/knowledge/`). |
| `SPECTER_TEMPLATES_PATH` | specter_mcp | Override for templates directory (default: `mcp_tools/specter_mcp/templates/`). |
| `QA_VALIDATOR_IMPLEMENTATION_ROOT` | qa_validator_mcp | Default implementation path when not passed as argument. |

Add any of these to the `"env"` object in the server config above.

## 4. Troubleshooting: "spawn python ENOENT" or "No server info found"

Cursor runs the MCP server in an environment where `python` or `poetry` may not be on PATH, so the process fails to start.

**Fix:** Use the **full path** to the Poetry venv’s Python as `command` (Option A above). From the project root:

```bash
poetry env info -p
```

Then set `"command"` in your MCP config to that path with `/bin/python` appended (e.g. `"/home/nazeer/.cache/pypoetry/virtualenvs/project-kit-mcp-XXXXX-py3.12/bin/python"`). Use that exact path in `.cursor/mcp.json` (or your user MCP config). Restart Cursor after changing the config.

**Docker (Option D):** Use `-f /absolute/path/to/project-kit/docker-compose.yml` in `args` so Docker finds the config regardless of `cwd`. If you still see "no configuration file provided: not found", ensure the path in `args` is correct and that `docker` is on Cursor’s PATH.

## 5. Restart Cursor

After saving the MCP config, restart Cursor (or reload the window) so it picks up the new server. The tools **project_kit_obsidian_mcp**, **project_kit_domain_expert_mcp**, **project_kit_specter_mcp**, and **project_kit_qa_validator_mcp** should then be available to the AI. **If the AI in another window says it doesn’t see project-kit tools:** Open the same project folder (this repo) in that window so it uses the same `.cursor/mcp.json`. Cursor applies MCP config per workspace; each window must have this project as the workspace (or use a user-level MCP config that includes project-kit) so the server starts and the tools are available to that chat.

## 6. Test from the command line (optional)

To confirm the server starts and responds:

**With Poetry (local):**

```bash
poetry install   # once
make mcp         # or:  poetry run python -m mcp_tools.server
```

**With Docker:**

```bash
docker compose build mcp   # once
docker compose run --rm -T mcp
```

Cursor starts the same command when it needs the tools (via the `command` and `args` in your MCP config).
