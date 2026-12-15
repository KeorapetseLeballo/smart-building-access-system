---
name: spec_generator
description: How to produce a structured technical spec (Models, APIs, Services, Scaling, Caching, AI strategy). Aligns with Specter MCP. Apply when generating or reviewing specs.
---

# Spec Generator Skill

This skill defines how to produce a structured technical specification and what the spec must contain. It aligns with the Specter MCP output schema.

## Spec Output Structure

When generating or requesting a technical specification (e.g. via Specter MCP or when drafting a spec in PLAN mode), the spec must include the following elements.

### Models

- Data models and entities: names, fields, types, relationships, and constraints. For the backend: Django models or equivalent; for the frontend: TypeScript interfaces or types that mirror the API.

### APIs

- Endpoints: method, path, request/response shape, authentication/authorization, and idempotency/error behavior. Document in OpenAPI or equivalent so that backend serializers and frontend types can stay in sync.

### Services

- Service-layer functions or use cases: name, inputs, outputs, side effects (DB, queue, external API). Which services the views call and how the frontend hooks or API layer calls the backend.

### Scaling Approach

- How the feature scales horizontally (stateless design, shared cache, queue workers). What to scale first (web, workers, cache) under load. Any limits or bottlenecks to document.

### Caching Plan

- What is cached (e.g. by key pattern), TTL, invalidation strategy, and where caching lives (Redis, CDN, or application cache). When cache is optional vs required.

### AI Strategy

- If the feature uses AI: which operations are AI-based, how they are invoked (async, queue, streaming), token/usage limits, and safety or content policies. Must align with ai_rules (async, queue, no blocking in request path).

## Alignment with Specter MCP

The Specter MCP returns: `backend_spec`, `frontend_spec`, `scaling_plan`, `async_strategy`, `ai_integration_strategy`, `dependency_list`. When generating a spec, map the above structure into these outputs: backend and frontend specs should cover models, APIs, and services; scaling_plan should cover scaling and caching; async_strategy and ai_integration_strategy should cover async and AI design; dependency_list should list new or notable dependencies.
