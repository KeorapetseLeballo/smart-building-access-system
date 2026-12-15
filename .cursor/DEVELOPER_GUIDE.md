# Developer guide: AI-native engineering flow

This guide explains how the project-kit Cursor setup works, what should happen when you start a feature, and **the first prompt you should send** to initiate the full flow.

---

## 1. What this setup does

The project uses **Cursor** with:

- **Project rules** (`.cursor/rules/*.mdc`) — Architecture, backend, frontend, validation, and AI rules; plus **RIPER-5** (research → innovate → plan → execute → review) so the AI does not write production code until there is an approved plan.
- **Agent Skills** (`.cursor/skills/*/SKILL.md`) — Orchestrator, spec generator, domain analyzer, company alignment, QA enforcer, **project doc pipeline**. Cursor uses these to decide when to apply pipeline and spec logic.
- **Subagents** (`.cursor/agents/*.md`) — Specialists you can invoke with `/name` (e.g. `/qa-enforcer validate the checkout flow`) for company alignment, domain analysis, spec generation, QA, debugging, verification, test running, **knowledge updater** (updates Domain Expert MCP knowledge from this project using Context7 and codebase analysis), and **project-doc-pipeline** (staged discovery docs from briefs and process materials).
- **MCP tools** — Four tools provided by the project-kit MCP server: **Obsidian** (company rules), **Domain Expert** (domain analysis), **Specter** (technical spec), **QA Validator** (implementation validation). The AI is instructed to call them in a fixed order during the pipeline.
- **System prompt** (`.cursor/system_prompt.md`) — Defines the five-step orchestration pipeline, enforcement (no code before spec, no skipping QA), RIPER-5 reference, and intelligence modes (enterprise, rapid, ai-heavy, prototype).

Together, this enforces: **company rules and domain context first → structured spec → implementation → QA validation**, with no production code until the spec exists and (in enterprise/rapid/ai-heavy) no “done” without QA.

**Scaffold stack:** `compose.dev.yml` (dev) and `compose.prod.yml` (prod) run postgres + Gunicorn API + nginx-served React client. Social login (Google + Microsoft OAuth) follows the digicloud-portal pattern; see root `README.md` and `mcp_tools/domain_expert_mcp/knowledge/industry_best_practices/oauth-social-login.md`.

---

## 2. Intended flow (what should happen)

### 2.1 One-time setup (before your first prompt)

1. **MCP server** — So the AI can call the four tools, add the project-kit MCP server to Cursor (e.g. `.cursor/mcp.json` or Cursor Settings → MCP). Use the full path to the Poetry venv Python as `command`. See [MCP_SETUP.md](MCP_SETUP.md).
2. **Environment** — For Obsidian MCP to return real content, set `OBSIDIAN_VAULT_PATH` in the MCP config `env` to your vault root (or to the sample vault `$(pwd)/mcp_tools/obsidian_mcp/vault` for testing).
3. **Open the project** — Open the project root in Cursor so it loads `.cursor/` (rules, skills, system prompt). Always-applied rules: **`package_managers.mdc`** (Poetry / npm) and **`code_quality.mdc`** (pre-commit after changes).

**Optional: Use project-kit as your global Cursor setup** — If you want this repo to be the single source of truth for rules, agents, and (project-kit) skills across all projects, you can link your global Cursor config (`~/.cursor`) to this folder so they stay in sync. Then you edit and version everything here; Cursor will use the same files globally.

From a terminal (adjust paths if your project-kit repo lives elsewhere):

```bash
# Remove any existing copies of rules/agents in ~/.cursor (if you previously copied them)
rm -rf ~/.cursor/rules ~/.cursor/agents
rm -rf ~/.cursor/skills/company_alignment ~/.cursor/skills/domain_analyzer \
       ~/.cursor/skills/knowledge_updater ~/.cursor/skills/orchestrator \
       ~/.cursor/skills/project_doc_pipeline ~/.cursor/skills/qa_enforcer \
       ~/.cursor/skills/spec_generator

# Link rules and agents to this repo
ln -s "$(pwd)/.cursor/rules"   ~/.cursor/rules
ln -s "$(pwd)/.cursor/agents"  ~/.cursor/agents

# Link each project-kit skill into global skills (keep your own skills, e.g. chrome-extensions, as-is)
ln -s "$(pwd)/.cursor/skills/company_alignment"   ~/.cursor/skills/company_alignment
ln -s "$(pwd)/.cursor/skills/domain_analyzer"     ~/.cursor/skills/domain_analyzer
ln -s "$(pwd)/.cursor/skills/knowledge_updater"   ~/.cursor/skills/knowledge_updater
ln -s "$(pwd)/.cursor/skills/orchestrator"        ~/.cursor/skills/orchestrator
ln -s "$(pwd)/.cursor/skills/project_doc_pipeline" ~/.cursor/skills/project_doc_pipeline
ln -s "$(pwd)/.cursor/skills/qa_enforcer"        ~/.cursor/skills/qa_enforcer
ln -s "$(pwd)/.cursor/skills/spec_generator"      ~/.cursor/skills/spec_generator
```

Run these from the **project-kit repo root**. Your global `mcp.json` is unchanged; only rules, agents, and these skills are linked. After that, any change in this repo (including after `git pull`) is reflected in your global Cursor setup.

After that, the AI will have access to the tools and the pipeline instructions.

### 2.2 When you send the first prompt (feature request)

The AI is instructed to:

1. **Start in RESEARCH mode** (RIPER-5). It will begin its reply with `[MODE: RESEARCH]` and will not suggest or implement code yet.
2. **Run the orchestration pipeline in order:**
   - **Step 1 — Company alignment:** Call `project_kit_obsidian_mcp` with a query (e.g. feature or project name). Use the returned coding standards, architecture patterns, security policies, and AI policies as constraints.
   - **Step 2 — Domain analysis:** Call `project_kit_domain_expert_mcp` with the feature description. Use the returned domain context, compliance notes, risk factors, and industry best practices.
   - **Step 3 — Architecture spec:** Call `project_kit_specter_mcp` with the feature request, the domain context from step 2, and the company rules from step 1. Obtain backend spec, frontend spec, scaling plan, async strategy, AI integration strategy, and dependency list.
3. **Still no production code.** In enterprise (and by default), the AI must not write production code until step 3 has produced a **structured spec** and you have approved it.
4. **Then:** Move to INNOVATE (if needed) and **PLAN** mode. The AI will produce an exhaustive plan (file paths, function names, data structures, checklist) and wait for your approval tell the AI to create the task.md.
5. **You approve** — e.g. reply “ENTER EXECUTE MODE” or “Approved, proceed with execution.”
6. **EXECUTE mode** — The AI implements exactly what was in the plan and updates Task Progress, asking you to confirm SUCCESSFUL or UNSUCCESSFUL after steps.
7. **Step 5 — QA validation:** Before considering the feature complete, the AI calls `project_kit_qa_validator_mcp` with the implementation and the spec, then addresses critical/high issues. In REVIEW mode it verifies the implementation against the plan and prepares the commit.

So the **first prompt** is the trigger: it should describe the feature clearly. The AI will then run steps 1–3 (MCPs), then move through RESEARCH → INNOVATE → PLAN and wait for your approval before any implementation.

---

## 3. The first prompt to send (copy-paste and adapt)

Use this as the **first message** in a new chat to start the full flow. Replace the bracketed parts with your actual feature.

```
I want to build this feature: [one or two sentences describing the feature].

Follow the project orchestration pipeline: run company alignment (Obsidian MCP), then domain analysis (Domain Expert MCP), then produce a full architecture spec with Specter MCP. Stay in RESEARCH first and do not write production code until we have an approved spec. Then move to PLAN and give me an exhaustive plan with file paths and a checklist; I will say "ENTER EXECUTE MODE" when I approve. After implementation, run QA validation (QA Validator MCP) and address critical/high issues before we consider it done.
```

### Example (concrete)

```
I want to build this feature: Users can export their transactions as CSV with an audit trail (who requested, when, what scope). The export should run in the background and the user gets a link when it’s ready.

Follow the project orchestration pipeline: run company alignment (Obsidian MCP), then domain analysis (Domain Expert MCP), then produce a full architecture spec with Specter MCP. Stay in RESEARCH first and do not write production code until we have an approved spec. Then move to PLAN and give me an exhaustive plan with file paths and a checklist; I will say "ENTER EXECUTE MODE" when I approve. After implementation, run QA validation (QA Validator MCP) and address critical/high issues before we consider it done.
```

### What you should see next

1. **First reply:** `[MODE: RESEARCH]` and the AI calling (or attempting to call) the three MCPs in order and summarizing company rules, domain context, and a draft spec (backend/frontend, scaling, async, AI strategy, dependencies). No code yet.
2. **If MCP is not connected:** The AI will tell you to enable the project-kit MCP server and point you to MCP_SETUP.md.
3. **Then:** The AI may ask clarifying questions or move to INNOVATE/PLAN and present a detailed plan and checklist.
4. **You:** Review the spec and plan; reply **“ENTER EXECUTE MODE”** (or equivalent) when you approve.
5. **After that:** The AI will implement step by step, update Task Progress, and ask for SUCCESSFUL/UNSUCCESSFUL. At the end it will run QA validation and fix critical/high issues, then move to REVIEW.

### Prompt to update Domain Expert knowledge

**Prerequisite:** Add **Context7** and **Desktop Commander** to your MCP config (e.g. `.cursor/mcp.json` or Cursor Settings → MCP) so the knowledge-updater can fetch library docs and read/analyze the project. Without both, the update will be incomplete or fail.

When you want to refresh the Domain Expert MCP knowledge from **this project** (so domain analysis reflects the current stack, models, and patterns), send this prompt. **Advise the AI what you're trying to build** — include a short description of the feature or domain focus (e.g. "export and audit", "payments", "user onboarding") so the knowledge-updater can prioritize and tailor the notes. The AI will use the **knowledge-updater** agent: it uses Context7 to fetch library docs and Desktop Commander (or equivalent) to scrape the codebase, then writes or updates markdown under `mcp_tools/domain_expert_mcp/knowledge/` (domain_context, compliance_notes, risk_factors, industry_best_practices).

```
Update the Domain Expert MCP knowledge from this project. I'm building: [one or two sentences — e.g. "Users can export transactions as CSV with audit trail" or "Payments and billing with org-scoped access"]. Use the knowledge-updater: discover the project stack, fetch relevant docs with Context7, analyze the codebase, and add or update notes in mcp_tools/domain_expert_mcp/knowledge/. Report which files you added or updated and example feature descriptions that would now match.
```

Shorter alternatives (still include what you're building in the same message): **"/knowledge-updater** — we're building export and audit for transactions**" or **"Update domain knowledge from this repo. Focus: payments and compliance."**

---

## 3.1 Project documentation pipeline (discovery docs)

Use this **before implementation** when you have reference materials (development brief, BPMN workbook, stakeholder PDFs, process spreadsheets) and need a linked documentation pack for kickoff and sprint planning.

Invoke the **`/project-doc-pipeline`** subagent (or ask the AI to use **project-doc-pipeline**). Full section-by-section requirements live in `.cursor/skills/project_doc_pipeline/document-specs.md` — the agent does not depend on example files in the repo.

### What it produces

| Phase | Output | Gate |
|-------|--------|------|
| 0 | Source inventory + **timeline resolution** | Ask user or infer from scope |
| 1 | `{PREFIX}_Executive_Summary.md` | **Stop — user approval** |
| 2 | `{PREFIX}_Sprint_Project_Plan.md` | **Stop — user approval** |
| 3 | Reference audit (errors, naming, clarity, gaps) | Report in chat |
| 4 | `{PREFIX}_User_Stories_Features_Permissions.md` + `{PREFIX}_System_Architecture.excalidraw` | Final deliverables |

Default output folder: `docs/`. `{PREFIX}` is derived from the product name (e.g. `EGN`).

### Timeline behavior

Sprint count and duration are **not assumed** (no default “3 × 1 week”):

1. The agent checks your message and reference docs for sprint count, sprint length, team size, and target date.
2. If sprint count **or** duration is missing, it **asks you** before writing the Executive Summary.
3. If you say to infer from scope (e.g. “based on scope”, “you decide”), it sizes MVP from modules, workflows, roles, and integrations, presents a **proposed timeline**, and waits for confirmation.

Every generated doc includes a **Timeline assumptions** block (sprints × duration = total window, team, source).

### First prompt (copy-paste and adapt)

```
/project-doc-pipeline @path/to/Development_Brief.pdf @path/to/process_workbook.xlsx

Product name: [Full product name]
Output prefix: [PREFIX] (optional — otherwise infer from product name)

Generate the full documentation pipeline. Ask me about sprint count and timeline if not clear from the materials.
```

### Example (minimal)

```
/project-doc-pipeline @docs/EGN Platform Development Brief (2).pdf @docs/BPMN_EOR_updated.xlsx

Product: Employ Global Now (EGN). Use docs/ as output folder.
```

### What you should see

1. **Phase 0** — Source inventory, terminology map, and either questions about sprints/timeline or a proposed timeline from scope.
2. **Phase 1** — Executive Summary written to disk; agent stops for your review.
3. **You** — Reply `approved`, `correct`, or send corrections.
4. **Phase 2** — Sprint Project Plan (N sprints per agreed timeline); agent stops again.
5. **Phase 3** — Audit of your original reference docs (mistakes, mistranslations, clarity, gaps).
6. **Phase 4** — User stories / permissions doc and Excalidraw architecture diagram.

After Phase 4, use the sprint plan and user stories as input to the **feature orchestration pipeline** (§ 2.2): company alignment → domain analysis → Specter spec → PLAN → EXECUTE → QA.

### Relationship to the main pipeline

| Stage | Tool / flow |
|-------|-------------|
| Discovery & planning docs | `/project-doc-pipeline` |
| Technical spec per sprint | Orchestrator + Specter MCP (§ 2.2) |
| Implementation | RIPER-5 EXECUTE after approved PLAN |
| Validation | QA Validator MCP |

The doc pipeline produces **what** to build and **when**; the orchestration pipeline produces **how** to implement each sprint.

---

## 4. Mode transitions (RIPER-5)

You control the mode with explicit phrases. Use these when you want to steer the flow:

| You say | Effect |
|--------|--------|
| (First prompt as above) | AI starts in RESEARCH, runs pipeline steps 1–3, no code. |
| “ENTER INNOVATE MODE” | AI discusses options and alternatives. |
| “ENTER PLAN MODE” | AI produces exhaustive plan and checklist. |
| “ENTER EXECUTE MODE” or “Approved, proceed” | AI implements the plan only; no deviation without returning to PLAN. |
| “ENTER REVIEW MODE” | AI compares implementation to plan and prepares commit. |
| “Status: SUCCESSFUL” / “UNSUCCESSFUL” | After each implementation step; if UNSUCCESSFUL, AI returns to PLAN. |

The AI is instructed to begin every message with the current mode in brackets (e.g. `[MODE: RESEARCH]`).

---

## 5. Intelligence modes (optional)

Behavior can be tuned by mode (e.g. via config or by telling the AI in the prompt):

- **enterprise** (default) — Full pipeline, all validations, no code before spec, QA mandatory.
- **rapid** — Same order; lighter company/domain and QA; still requires a spec before implementation.
- **ai-heavy** — Like enterprise, plus: all AI work must be async/queue; reject blocking AI in the API path.
- **prototype** — Spec and QA optional; for throwaway or exploratory work only.

You can add to your first prompt, for example: “Use enterprise mode” or “We’re in rapid mode for this feature.”

---

## 6. Quick reference

| Goal | Action |
|------|--------|
| Start a new feature with full pipeline | Send the “first prompt” above (feature + pipeline + RESEARCH + PLAN + EXECUTE + QA). |
| Generate discovery docs from briefs/BPMN | `/project-doc-pipeline @brief.pdf @workbook.xlsx` — see **§ 3.1**. |
| Run only company rules | “Run company alignment: call Obsidian MCP with query [X].” |
| Run only domain analysis | “Call Domain Expert MCP with feature description: [X].” |
| Get a spec without implementing | Ask for pipeline steps 1–3 only; then “Give me a PLAN only, no EXECUTE.” |
| Validate existing code | “Run QA Validator MCP on path [Y] with spec [Z].” |
| Use a specialist | “Use the /qa-enforcer subagent to validate the checkout flow.” or “/verifier confirm the auth flow.” |
| Update domain knowledge from this project | "/knowledge-updater" or "Update domain knowledge from this repo" — uses Context7 and codebase scrape to refresh mcp_tools/domain_expert_mcp/knowledge/. |
| Use this repo as your global Cursor rules/agents/skills | From project-kit root, run the symlink commands in **§ 2.1** (Optional: Use project-kit as your global Cursor setup). |

---

## 7. Where things live

- **This guide:** `.cursor/DEVELOPER_GUIDE.md`
- **Cursor layout (rules, skills, agents):** `.cursor/README.md`
- **Project doc pipeline spec:** `.cursor/skills/project_doc_pipeline/document-specs.md`
- **Project doc pipeline subagent:** `.cursor/agents/project-doc-pipeline.md`
- **MCP setup and env:** `.cursor/MCP_SETUP.md`
- **RIPER-5 full protocol:** `.cursor/rules/rules.md`
- **System prompt (pipeline and enforcement):** `.cursor/system_prompt.md`
- **Testing the MCP tools (CLI):** `mcp_tools/TESTING.md`

Using the first prompt in **§ 3** starts the implementation pipeline: RESEARCH → MCP steps 1–3 → PLAN → your approval → EXECUTE → QA → REVIEW.

Using **`/project-doc-pipeline`** (§ 3.1) starts the discovery-doc pipeline: inventory & timeline → Executive Summary → Sprint Plan → reference audit → user stories & architecture diagram.
