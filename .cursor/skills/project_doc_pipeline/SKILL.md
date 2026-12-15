---
name: project_doc_pipeline
description: >-
  Staged documentation pipeline from reference materials to Executive Summary,
  Sprint Project Plan, User Stories/Permissions, and Excalidraw architecture.
  Asks for sprint count and timeline or infers from scope. Use with
  /project-doc-pipeline or when generating project discovery docs from briefs and BPMN.
---

# Project Documentation Pipeline

Companion skill for **`/project-doc-pipeline`**. All document requirements live in **[document-specs.md](document-specs.md)** — read it before generating any artifact.

## Invoke

```
/project-doc-pipeline @Development_Brief.pdf @process_workbook.xlsx
```

## Pipeline

```
Reference docs
  → Phase 0: Ingest, inventory & timeline (ask user or infer from scope)
  → Phase 1: {PREFIX}_Executive_Summary.md          [STOP — user approval]
  → Phase 2: {PREFIX}_Sprint_Project_Plan.md      [STOP — user approval]
  → Phase 3: Reference audit
  → Phase 4: {PREFIX}_User_Stories_Features_Permissions.md
            {PREFIX}_System_Architecture.excalidraw
```

## Timeline (Phase 0)

Before Phase 1, resolve:

| Variable | How |
|----------|-----|
| Sprint count | User input → sources → scope inference |
| Sprint duration | User input → default 1 week only if inferring |
| Team size | User input → assume 2–3 devs if inferring |

**Ask the user** if sprint count or duration is missing. **Do not default to 3 × 1 week.**
If user says infer from scope → propose timeline, wait for confirmation, then proceed.

See **Timeline & sprint configuration** in [document-specs.md](document-specs.md).

## Output files

| # | Filename | Spec section |
|---|----------|--------------|
| 1 | `{PREFIX}_Executive_Summary.md` | Document 1 |
| 2 | `{PREFIX}_Sprint_Project_Plan.md` | Document 2 |
| 3 | `{PREFIX}_User_Stories_Features_Permissions.md` | Document 3 |
| 4 | `{PREFIX}_System_Architecture.excalidraw` | Document 4 |

Default directory: `docs/`.

## Approval gates

After Phase 1 and Phase 2 the agent **must stop**. Continue only on: `approved`, `correct`, `proceed`, `looks good`, or after applying user corrections and re-confirming.

## Document specs

See [document-specs.md](document-specs.md) for exhaustive section-by-section requirements, required tables, ID conventions, and Excalidraw frame content.
