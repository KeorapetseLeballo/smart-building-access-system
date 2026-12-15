# .cursor layout

**New here?** See **[DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md)** for what this setup does, the intended flow, and **the first prompt to send** to start the full pipeline (company alignment → domain analysis → spec → plan → execute → QA).

---

Per [Cursor Rules docs](https://cursor.com/docs/context/rules):

- **Location:** Project rules live in `.cursor/rules/` as markdown files.
- **Formats:** Cursor supports **`.md`** and **`.mdc`**. Use **`.mdc`** with YAML frontmatter to set `description`, `globs`, and `alwaysApply` so rules show in the rule picker and apply correctly.
- **Structure:** You can keep rule files at the top level or **organize them in subfolders** (e.g. `frontend/components.md`).
- **Applying rules:** Control via the type dropdown: Always Apply, Apply Intelligently, Apply to Specific Files, or Apply Manually (@-mention).

## This project’s structure

Domain rules live in **`.cursor/rules/`** as `.mdc` files. **Agent Skills** live in **`.cursor/skills/<name>/SKILL.md`** per [Cursor Agent Skills docs](https://cursor.com/docs/context/skills). **Subagents** live in **`.cursor/agents/`** as `.md` files per [Cursor Subagents docs](https://cursor.com/docs/context/subagents); invoke with `/name` (e.g. `/verifier confirm auth flow`) or by name in the prompt.

```
.cursor/
├── README.md
├── MCP_SETUP.md
├── mcp.json.example
├── system_prompt.md
├── tools.json
├── rules/                              # Project rules (Cursor loads these)
│   ├── ai_rules.mdc
│   ├── architecture_rules.mdc
│   ├── backend_rules.mdc
│   ├── frontend_rules.mdc
│   ├── package_managers.mdc             # Always apply — Poetry (backend/MCP), npm/pnpm (client)
│   ├── code_quality.mdc                 # Always apply — pre-commit after changes
│   ├── validation_rules.mdc
│   ├── riper5_protocol.mdc
│   └── rules.md                         # Full RIPER-5 (referenced by riper5_protocol.mdc)
├── skills/                             # Agent Skills (one folder per skill, each with SKILL.md)
│   ├── orchestrator/SKILL.md
│   ├── spec_generator/SKILL.md
│   ├── domain_analyzer/SKILL.md
│   ├── company_alignment/SKILL.md
│   ├── knowledge_updater/SKILL.md
│   └── qa_enforcer/SKILL.md
└── agents/                             # Subagents (delegate with /name or by name in prompt)
    ├── company-alignment.md
    ├── domain-analyzer.md
    ├── spec-generator.md
    ├── qa-enforcer.md
    ├── knowledge-updater.md
    ├── debugger.md
    ├── verifier.md
    └── test-runner.md
```

## Rule file format (from Cursor docs)

```markdown
---
description: "Brief description (shown in rule picker)"
globs: "**/*.ts"        # optional; for Apply to Specific Files
alwaysApply: false      # true = Apply to every chat
---

# Rule title
Rule content...
```

## Summary

- **Rules:** The domain rules are **`.cursor/rules/*.mdc`**. **`package_managers.mdc`** and **`code_quality.mdc`** are always applied (Poetry/npm + pre-commit after changes). Edit the `.mdc` files directly; they are the single source of truth.
- **Skills:** **`.cursor/skills/<name>/SKILL.md`** (orchestrator, spec_generator, domain_analyzer, company_alignment, qa_enforcer). Each skill is a folder with `SKILL.md` containing `name` and `description` in frontmatter. Cursor discovers these automatically; they appear in **Agent Decides**.
- **Subagents:** **`.cursor/agents/*.md`** (company-alignment, domain-analyzer, spec-generator, qa-enforcer, debugger, verifier, test-runner). Each file has YAML frontmatter (`name`, `description`, optional `model`, `readonly`, `is_background`). Invoke with **`/name`** (e.g. `/qa-enforcer validate the checkout flow`) or by saying e.g. "Use the verifier subagent to confirm the auth flow." Agent can delegate to them for isolated context and parallel work.
- **System prompt:** `system_prompt.md`.
- **MCP:** See `MCP_SETUP.md` and `mcp.json.example`. MCP uses `docker-compose.yml` (postgres `:5435`); full app uses `compose.dev.yml` / `compose.prod.yml` (see root `README.md`).
- **Scaffold patterns:** Django REST + React, org API, Google/Microsoft OAuth (digicloud-portal pattern), nginx reverse proxy in dev/prod compose.
