---
name: knowledge_updater
description: Updates mcp_tools/domain_expert_mcp/knowledge/ with details of the current project. Uses Context7 to fetch library docs and analyzes the codebase to write or update domain_context, compliance_notes, risk_factors, and industry_best_practices. Use when the user asks to update domain knowledge, sync knowledge with the project, or refresh the Domain Expert MCP knowledge from this repo.
---

# Knowledge Updater

Updates the Domain Expert MCP knowledge directory with content derived from the **current project** (stack, models, APIs, docs) and from **Context7** (up-to-date library documentation). When invoked, follow the steps below and write or update markdown files under `mcp_tools/domain_expert_mcp/knowledge/`.

## Target paths

- **Knowledge root:** `mcp_tools/domain_expert_mcp/knowledge/`
- **Subfolders (exact names):** `domain_context/`, `compliance_notes/`, `risk_factors/`, `industry_best_practices/`
- **Format:** One or more `.md` files per folder. Use **kebab-case filenames** and include **keywords** in titles and body so Domain Expert MCP’s keyword matching will surface them (e.g. "export", "transactions", "audit", "API", "security"). See [Domain Expert README](../../../mcp_tools/domain_expert_mcp/README.md) for what each folder is for.

## Step 1: Discover project stack

- **Backend:** Read `pyproject.toml`, `requirements.txt`, or `setup.py`; look for Django, DRF, Celery, Redis, PostgreSQL, etc. List `services/`, `api/`, or app directories (e.g. `api/`, `evaluators/`).
- **Frontend:** Read `package.json` or `client/package.json`; look for React, Vue, TypeScript, Vite, Next.js. List `client/src/` or `src/` (api, components, hooks, types).
- **Docs:** Read project `README.md`, `docs/`, or `.cursor/DEVELOPER_GUIDE.md` for domain terms, architecture, and constraints.

Use `list_dir`, `read_file`, and `codebase_search` (or equivalent) to gather this. Do not guess; base content on the actual repo.

## Step 2: Fetch library and best-practice docs (Context7)

- Use **Context7 MCP**: `resolve-library-id` then `query-docs` for each major library in the stack.
- **Resolve** library IDs for: Django, Django REST framework, React (or the frontend framework in use), and any other key deps (e.g. Celery). Use queries that describe the current project (e.g. "Django REST API project").
- **Query** for documentation that will fill the four buckets:
  - **domain_context:** "Data models, entities, and API design patterns"
  - **compliance_notes:** "Security, authentication, and data handling best practices"
  - **risk_factors:** "Performance, scaling, and async task handling"
  - **industry_best_practices:** "REST API design, validation, and error handling"
- Prefer 1–3 queries per library; keep queries specific so results are usable. Incorporate returned snippets into the content you write (cite or paraphrase; do not paste raw HTML).

## Step 3: Scrape and analyze the codebase

- **Models and entities:** Search for model definitions (e.g. Django `class *Model`, ORM entities). Extract entity names and key relationships; use them in `domain_context` notes.
- **APIs and services:** Search for URL routes, views, and service layers (e.g. `api/urls.py`, `views.py`, `services.py`). Summarize main resources and patterns (REST, auth, org-scoping) for `domain_context` and `industry_best_practices`.
- **Config and security:** Look for settings or config that touch secrets, CORS, auth (e.g. `config/settings.py`, `SECRET_KEY`, `ALLOWED_HOSTS`, `SOCIAL_AUTH_*`, `FRONTEND_URL`). Use to inform `compliance_notes` and `risk_factors` (e.g. "secrets from env", "no hardcoded keys", OAuth redirect URIs).
- **Compose and deploy:** Read `compose.dev.yml`, `compose.prod.yml`, and root `README.md` for ports, env vars, and nginx `/api` proxy patterns.
- **Existing domain docs:** If the repo has `docs/`, `.cursor/`, or a glossary, read and fold that terminology into the new notes.

"Scrape" here means: `list_dir`, `read_file`, `grep`, and semantic/codebase search over the project. Do not call external URLs to scrape; use only project files and Context7.

## Step 4: Write or update knowledge files

- **domain_context:** Add or update `.md` files that describe this project’s entities, workflows, and terminology. Include keywords that will match feature descriptions (e.g. transactions, export, audit, users, API).
- **compliance_notes:** Add or update notes on what must be true, forbidden, and recommended (data retention, audit logs, secrets, auth). Align with what the codebase and Context7 indicate.
- **risk_factors:** Add or update notes on technical and operational risks (large exports, N+1, rate limits, external APIs) and mitigations (Celery, streaming, caching).
- **industry_best_practices:** Add or update notes on API design, validation, security, and UX for long operations; use Context7 snippets and project patterns.

**Rules:**

- Do **not** delete existing files unless the user explicitly asks. Add new files or update existing ones.
- Keep each note **concise** (bullet lists, short paragraphs). Content should be **generic** enough that Domain Expert MCP can reuse it when `feature_description` keywords match.
- If a folder has a `README.md` explaining the folder, leave it or update it briefly; do not overwrite with unrelated content.
- File names: kebab-case, descriptive (e.g. `transactions-and-export.md`, `audit-and-export.md`, `api-and-ux.md`).

## Step 5: Report what was done

After writing or updating files, report:

- Which files were **added** or **updated** (path and one-line summary).
- Which **libraries** were queried via Context7 and which **project paths** were analyzed.
- One or two **example feature descriptions** that would now match the new/updated notes (e.g. "User can export transactions as CSV" → matches "export", "transactions").

## When to run

- User says "update domain knowledge", "sync knowledge with the project", "refresh Domain Expert knowledge", or "populate knowledge from this repo".
- After major stack or domain changes (new framework, new entities, new compliance requirements).
- When Domain Expert MCP returns empty or generic content and the project has specific domain docs or code that should be reflected.

## MCPs required

- **Context7** — For `resolve-library-id` and `query-docs` (fetch library documentation).
- **No dependency on project_kit_obsidian_mcp or project_kit_domain_expert_mcp** for the update itself; this skill **writes into** the knowledge directory that Domain Expert MCP **reads from**.
