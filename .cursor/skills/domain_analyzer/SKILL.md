---
name: domain_analyzer
description: How to gather domain context, summarize constraints, identify risk factors. Aligns with Domain Expert MCP. Apply when analyzing a feature or drafting domain sections.
---

# Domain Analyzer Skill

This skill defines how to gather domain context, summarize domain constraints, and identify risk factors. It aligns with the Domain Expert MCP input and output.

## How to Gather Domain Context

- Start from the feature description or user story. Pass it to the Domain Expert MCP as `feature_description`.
- Use the MCP response and any existing project documentation (e.g. domain docs, glossary, compliance docs) to build a concise summary of the domain: terminology, key entities, regulations or standards that apply, and main workflows.

## How to Summarize Domain Constraints

- Extract constraints from the domain context and from the MCP's `compliance_notes`: what must be true (e.g. data retention, audit trails, consent), what is forbidden (e.g. certain data flows), and what is recommended (e.g. industry standards). Document these so the architecture spec and implementation can enforce them.

## How to Identify Risk Factors

- Use the MCP's `risk_factors` and your own analysis: technical risks (e.g. performance, integration), compliance risks (e.g. GDPR, sector rules), and operational risks (e.g. dependency on external systems). List them with severity or impact so the spec can address mitigations (e.g. async, retries, validation).

## Industry Best Practices

- Use the MCP's `industry_best_practices` and domain knowledge: patterns, standards, or conventions the industry or domain expects (e.g. APIs, security, UX). Feed these into the architecture spec and company alignment so the solution is consistent with expectations.

## Alignment with Domain Expert MCP

- **Input:** `feature_description` (string).
- **Output:** `domain_context`, `compliance_notes`, `risk_factors`, `industry_best_practices`. Use these four outputs when drafting the domain section of a spec or when deciding what to pass into Specter MCP as domain context.
