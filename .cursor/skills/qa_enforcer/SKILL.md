---
name: qa_enforcer
description: Mandatory QA validation step, issue format (Issue, Severity, Recommendation, Fix), when to block merge. Aligns with QA Validator MCP. Apply when completing a feature or reviewing QA output.
---

# QA Enforcer Skill

This skill defines the mandatory final validation step and the structured format for reporting issues. It aligns with the QA Validator MCP.

## Mandatory Final Validation Step

- After implementation (pipeline step 4), run the QA validation step (step 5) before considering the feature complete or merge-ready. Call QA Validator MCP with the implementation (code, artifact, or reference) and the spec used to implement it. In enterprise, rapid, and ai-heavy modes, do not skip this step. In prototype mode, QA may be optional.

## Structured Issue Reporting Format

Each issue returned by the QA Validator (or equivalent) should be structured so that remediation is clear:

- **Issue** — Short description of what is wrong (e.g. "Secret hardcoded in config", "N+1 query in list endpoint").
- **Severity** — Critical / High / Medium / Low (or equivalent). Critical and High issues must be addressed before marking the feature complete unless explicitly accepted by the user.
- **Recommendation** — What should be done in principle (e.g. "Move secret to environment variable", "Use prefetch_related for related objects").
- **Fix** — Concrete fix or location (e.g. file and function, or a short code-level suggestion).

Use this format when generating or consuming QA output so that the implementation can be updated systematically.

## When to Block Merge/Ship

- Block merge or ship if any **Critical** or **High** severity issue is open and not explicitly accepted. In enterprise mode, also consider **Medium** issues; resolve or document exceptions. Low issues may be tracked as tech debt. The exact policy can be set by mode or project (e.g. prototype may allow shipping with known High issues if documented).

## Alignment with QA Validator MCP

- **Input:** `implementation` (full implementation or reference), `spec` (the spec the implementation was based on).
- **Output:** `issues` (array of objects with issue, severity, recommendation, fix), `architecture_compliance_score`, `security_score`, `performance_score`, `recommendations`. Use issues for the structured format above; use scores and recommendations to prioritize and to decide whether to block or allow ship.
