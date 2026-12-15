---
name: company_alignment
description: How to extract company rules from Obsidian MCP and enforce them in spec and implementation. Apply when fetching company rules or checking compliance.
---

# Company Alignment Skill

This skill defines how to extract company rules (e.g. from Obsidian MCP) and how to enforce them in spec and implementation.

## How to Extract Company Rules from Obsidian MCP

- Call Obsidian MCP with a query that describes the feature, project, or area (e.g. "payment flow", "auth", "project-kit standards"). The MCP returns:
  - **coding_standards** — Style, naming, testing, and code organization expectations.
  - **architecture_patterns** — Preferred layers, service boundaries, and integration patterns.
  - **security_policies** — Auth, secrets, data handling, and compliance-related security rules.
  - **ai_policies** — How AI may be used (async, queue, approval, token limits, safety).
- Treat this response as the company rules object to pass into Specter MCP and to reference during implementation.

## How to Enforce Company Rules

- **In the spec (Specter):** Pass the company rules (Obsidian MCP output) as `company_rules` into Specter MCP so the backend_spec, frontend_spec, and strategies align with coding standards, architecture patterns, security policies, and AI policies.
- **In implementation:** The user signal `ENTER EXECUTE MODE` automatically creates/confirms a work branch from `develop` (`{type}/{YYYY_MM_DD}_{short-description}`). Do not implement on `develop` or `main`. Also check that:
  - Code style and structure follow `coding_standards`.
  - Architecture matches `architecture_patterns` (service layer, boundaries, no logic in views/JSX).
  - Security measures match `security_policies` (env-based secrets, auth on endpoints, input validation).
  - Any AI usage matches `ai_policies` (async, queue, no blocking, token/safety).
- **In QA:** The QA Validator should treat company rules as part of architecture and security compliance; flag violations in the issues list with severity and a fix recommendation.

## Alignment with Obsidian MCP

- **Input:** `query` (string).
- **Output:** `coding_standards`, `architecture_patterns`, `security_policies`, `ai_policies`. Use these four fields as the canonical company rules for the pipeline.
