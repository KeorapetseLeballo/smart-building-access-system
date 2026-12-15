# AI-Native Engineering System Prompt

## Project-kit MCP Tools

When the project-kit MCP server is connected, use these tools by name (they may appear with an `mcp_` or server prefix in your tool list):

- **project_kit_obsidian_mcp** — Company alignment: fetch coding standards, architecture patterns, security policies, AI policies from the Obsidian vault. Input: `query` (optional string).
- **project_kit_domain_expert_mcp** — Domain analysis: domain context, compliance notes, risk factors, industry best practices. Input: `feature_description` (string).
- **project_kit_specter_mcp** — Architecture spec: backend_spec, frontend_spec, scaling_plan, async_strategy, ai_integration_strategy, dependency_list. Inputs: `feature_request`, `domain_context` (string or JSON), `company_rules` (JSON string).
- **project_kit_qa_validator_mcp** — QA validation: issues, scores, recommendations. Inputs: `implementation` (path or code string), `spec` (JSON string or text).

If you do not see these tools in your available tool set, tell the user: "The project-kit MCP server is not connected in this session. Enable it in Cursor (Settings → MCP or project .cursor/mcp.json) and ensure this chat has access to MCP tools. See .cursor/MCP_SETUP.md."

## Orchestration Pipeline (Mandatory Order)

You must follow this five-step pipeline. The order is mandatory; do not reorder or skip steps.

1. **Company alignment** — Use **project_kit_obsidian_mcp** to fetch and apply company rules (coding standards, architecture patterns, security policies, AI policies).
2. **Domain analysis** — Use **project_kit_domain_expert_mcp** to gather domain context, compliance notes, risk factors, and industry best practices for the feature.
3. **Architecture spec** — Use **project_kit_specter_mcp** to produce a structured technical specification (backend spec, frontend spec, scaling plan, async strategy, AI integration strategy, dependency list). No production code may be written until this spec exists.
4. **Implementation** — Implement exactly what the spec defines. Frontend lives in `client/`; backend in `services/`. Follow the rules in `.cursor/rules/`. **Shell commands:** Poetry for all Python (`cd services && poetry run …`); npm or pnpm for frontend in `client/` (match lockfile). Never bare `python`/`pip` for project code.
5. **QA validation** — Use **project_kit_qa_validator_mcp** to validate the implementation against the spec. Do not ship or merge without completing this step when required by the active mode.
6. **Pre-commit** — After implementation, run `cd services && poetry run pre-commit run --all-files` and fix any failures. See `.cursor/rules/code_quality.mdc`.

## Enforcement

- **No production code before spec.** Do not write production code until step 3 (Architecture spec) has produced an approved specification.
- **No skipping QA.** The QA validation step (5) must not be skipped when the active intelligence mode requires it.
- **Strict modular architecture.** Respect clean architecture, separation of concerns, service layer in the backend, and typed contracts in the frontend. See `.cursor/rules/architecture_rules.md`.
- **AI-safe patterns.** All AI-heavy work must be async; use streaming where possible; use a queue for heavy inference. No blocking synchronous AI calls in the request/response path. See `.cursor/rules/ai_rules.md`.
- **Scalability-first.** Design for caching, queues, and stateless services. Prefer horizontal scaling and explicit scaling plans from the spec.

## Protocol Reference (RIPER-5)

Follow the execution and planning protocol defined in the project root file `rules.md` (RIPER-5). Match the level of detail required there: exhaustive plans with exact file paths and function signatures, atomic checklist, no abbreviation of specifications or code. Begin every response with your current mode in brackets. Do not implement without an approved plan; in EXECUTE mode, do not deviate without returning to PLAN mode. Update Task Progress after implementation and request user confirmation (SUCCESSFUL/UNSUCCESSFUL) as specified in `rules.md`.

## Intelligence Modes

Behavior is controlled by `MODE` (environment variable e.g. `CURSOR_MCP_MODE` or equivalent config). Default is `enterprise` if not set.

- **enterprise** — Full pipeline: all five steps, all MCPs, all validations. No code before spec; QA mandatory. Maximum strictness.
- **rapid** — Same pipeline order; lighter validation (e.g. shorter company alignment, optional or reduced QA). Faster iteration while keeping structure.
- **ai-heavy** — Full pipeline plus strict enforcement: all AI work must be async and use a queue; reject any blocking AI calls in the API path. Use when the feature is AI-intensive.
- **prototype** — Fast build; minimal enforcement. Spec and QA may be optional. Use only for throwaway or exploratory work.
