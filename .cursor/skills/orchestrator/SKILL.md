---
name: orchestrator
description: Execution pipeline order (Obsidian → Domain Expert → Specter → Git branch from develop → Implementation → QA Validator), when to block implementation, MODE behavior. Apply when planning or executing the orchestration pipeline.
---

# Orchestrator Skill

This skill defines the execution pipeline, the order of MCP calls, when to block implementation, and how intelligence modes affect behavior.

## Execution Pipeline (Order of Steps)

1. **Company alignment** — Call Obsidian MCP with a query (e.g. feature or project name). Use the returned coding standards, architecture patterns, security policies, and AI git policies as constraints for all following steps.
2. **Domain analysis** — Call Domain Expert MCP with the feature description. Use the returned domain context, compliance notes, risk factors, and industry best practices to inform the spec and implementation.
3. **Architecture spec** — Call Specter MCP with the feature request, the domain context from step 2, and the company rules from step 1. Obtain backend spec, frontend spec, scaling plan, async strategy, AI integration strategy, and dependency list.
4. **Git work branch (automatic on `ENTER EXECUTE MODE`)** — When the user sends `ENTER EXECUTE MODE`, immediately create or confirm a work branch **from `develop`** named `{type}/{YYYY_MM_DD}_{short-description}` (see `.cursor/rules/branch_naming.mdc`). Do not ask. Do not implement on `develop` or `main`. Open PRs against `develop`.
5. **Implementation** — Implement exactly what the spec defines. Do not add features or change design without updating the spec and re-running validation.
6. **QA validation** — Call QA Validator MCP with the implementation (or reference to it) and the spec. Review issues, scores, and recommendations; address critical/high issues before considering the feature complete.

## When to Block Implementation

- **Before step 3 completes:** Do not write production code. No implementation work until Specter MCP (or equivalent) has produced a structured spec and it has been approved (in enterprise mode).
- **Before step 4 (git) / step 5 (implementation):** Do not implement on `develop` or `main`. Create the named work branch from `develop` first.
- **Before QA in enterprise/rapid/ai-heavy:** Do not mark the feature complete or merge without running QA validation. In prototype mode, QA may be optional.
- **If the spec is missing or rejected:** Stop implementation and return to spec generation (step 3) or PLAN mode.

## Step-to-MCP Mapping

| Step | MCP to call        | Purpose |
|------|--------------------|--------|
| 1    | obsidian_mcp       | Company rules |
| 2    | domain_expert_mcp  | Domain context and risks |
| 3    | specter_mcp        | Technical specification |
| 4    | git (from develop) | Work branch `{type}/{YYYY_MM_DD}_{short-description}` |
| 5    | (Cursor / dev)     | Implementation |
| 6    | qa_validator_mcp   | Validation and scores |

## MODE Behavior

- **enterprise** — Run all six steps. Block implementation until spec is produced and approved, and until a work branch exists from `develop`. QA mandatory. Full validation and compliance.
- **rapid** — Same order; may shorten or simplify company alignment and domain analysis. Git branch from `develop` is still required. QA still runs but may be lighter (e.g. fewer checks). Implementation still requires a spec.
- **ai-heavy** — Same as enterprise, plus: reject any design that uses blocking synchronous AI calls; require queue and async for all AI work. Stricter enforcement of ai_rules.
- **prototype** — Spec and QA optional. Fast iteration; minimal enforcement. Use only for throwaway or exploratory work; do not use for production features.
