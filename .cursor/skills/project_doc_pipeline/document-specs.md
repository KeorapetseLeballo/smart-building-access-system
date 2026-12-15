# Document Specifications — Project Documentation Pipeline

Every artifact the pipeline produces is defined here. Each section lists **what must exist**, **format**, and **acceptance criteria**. Replace `{PREFIX}`, `{Product}`, and domain placeholders with project-specific content derived from user reference materials.

---

## Phase 0 — Source inventory (chat output, not a file)

| Field | Required content |
|-------|------------------|
| Filename | Original name and path |
| Type | PDF, XLSX, MD, DOCX, etc. |
| Covers | 1–2 sentence summary of scope |
| Status | Complete / Partial / Referenced but missing |
| Gaps | Items mentioned in other sources but absent here |

Also produce a **terminology map**:

| Term in source A | Term in source B | Canonical term to use in docs |
|------------------|------------------|-------------------------------|

---

## Timeline & sprint configuration (Phase 0 — required before Phase 1)

Sprint count and duration are **never assumed by default**. Resolve them in Phase 0 before writing Document 1 or Document 2.

### Step 1 — Extract from sources and user message

Look for explicit timeline in reference docs or user chat:

| Variable | Look for |
|----------|----------|
| `{SPRINT_COUNT}` | "3 sprints", "6 iterations", phased delivery count |
| `{SPRINT_DURATION}` | "1-week sprints", "two-week sprints", "2-week cadence" |
| `{TEAM_SIZE}` | Team size, FTE count, "team of N devs" |
| `{TARGET_DATE}` | Go-live, MVP deadline, quarter target |
| `{TOTAL_MVP_WEEKS}` | Total build window if stated directly |

If the user already stated any of these in the initial request, record them — do not ask again for values already given.

### Step 2 — Ask the user when missing

If **sprint count** or **sprint duration** is not stated in sources or user message, **stop after Phase 0 inventory** and ask in one message:

1. **How many sprints** should the MVP plan use?
2. **Sprint length** — 1 week, 2 weeks, or other?
3. **Team size** (optional but helps sizing)?
4. **Target MVP date or total timeline** (optional)?

Do not start Phase 1 until the user answers **or** explicitly says to propose a timeline from scope (e.g. "you decide", "based on scope", "infer it").

### Step 3 — Infer from scope when user does not specify

Only when the user declines to specify or asks you to derive it, produce a **proposed timeline** from MVP scope analysis:

**Scope sizing inputs** (count from sources):

| Signal | Weight |
|--------|--------|
| Distinct user roles / portals | +0.5 sprint if ≥4 portals or role groups |
| Core domain modules in MVP (auth, tenant, workflows, billing, documents, etc.) | +1 sprint per 2 major modules |
| Distinct approval/workflow loops | +0.5 sprint per loop beyond the first |
| Integrations in MVP | +0.5 sprint if blob storage + email + PDF/async |
| Greenfield vs existing scaffold | −0.5 sprint if mature scaffold with auth/tenancy |
| Compliance / audit requirements | +0.5 sprint if POPIA/GDPR audit trail required |

**Sprint count guidance** (round to whole sprints, minimum 2, typical 3–6):

| Estimated effort | Suggested plan |
|------------------|----------------|
| Small — auth + 1–2 workflows, single portal | 2 sprints × 1 week |
| Medium — multi-tenant + 3–4 workflows + 2 portals | 3 sprints × 1 week |
| Large — full role matrix + billing + documents + 3 portals | 4–5 sprints × 1 week |
| Very large — many modules, integrations, heavy compliance | 5–6 sprints × 1 week OR 3 sprints × 2 weeks |

If `{SPRINT_DURATION}` is still unknown after inference, default to **1 calendar week** and label it as an assumption.

**Present the proposal** before Phase 1:

```markdown
## Proposed timeline (inferred from scope)

| Setting | Value | Basis |
|---------|-------|-------|
| Sprint count | {N} | [modules, workflows, roles counted] |
| Sprint duration | {duration} | [user / assumed] |
| Total MVP window | {N × weeks} | |
| Team size | {size or "assumed 2–3 devs"} | |
| Source | Inferred from scope | |

**Sprint themes (draft):**
1. [theme]
2. [theme]
...

Does this timeline work? Confirm or adjust before I write the Executive Summary.
```

If inferred, **wait for user confirmation** on the timeline before Phase 1. Treat timeline confirmation like a lightweight gate — user can reply "yes" or adjust sprint count/duration.

### Step 4 — Record in all documents

Once resolved, set `{TIMELINE_SOURCE}` to `User specified` or `Inferred from scope (confirmed)`.

Every artifact must include a **Timeline assumptions** block:

**In Document 1** (after header, before copy-paste message):

```markdown
**Timeline:** {SPRINT_COUNT} sprints × {SPRINT_DURATION} = **{TOTAL_MVP_WEEKS}** total MVP window · Team: {TEAM_SIZE} · Source: {TIMELINE_SOURCE}
```

**In Document 2** (in header metadata):

```markdown
**Timeline:** {SPRINT_COUNT} sprints × {SPRINT_DURATION} · {TOTAL_MVP_WEEKS} total · Team: {TEAM_SIZE}
```

**In Document 2 §3 intro:**

State sprint count, duration, team assumption, and process mode (e.g. spec before code).

Section 3 title must reflect actual count: `## 3. Sprint breakdown ({SPRINT_COUNT} × {SPRINT_DURATION})`

**In Document 3** epic phase line:

> **Phase:** P1 = MVP (Sprints 1–{SPRINT_COUNT}), P2 = Phase 2, P3 = Phase 3.

### Filename for sprint plan

Use `{PREFIX}_Sprint_Project_Plan.md` (no hardcoded sprint number in filename).
Document title: `# {Product} — System Perspective & {SPRINT_COUNT}-Sprint Plan`

---

## Document 1 — Executive Summary

**File:** `{PREFIX}_Executive_Summary.md`
**Audience:** Stakeholders, kickoff attendees, non-technical sponsors
**Tone:** Plain language, shareable without editing

### 1.1 Document header (required)

```markdown
# {Product} — Executive Summary (shareable)

Use this document to explain **what** {Product} is, **who** it serves, and **how** the team will build it.

**Detailed plan:** [{PREFIX}_Sprint_Project_Plan.md](./{PREFIX}_Sprint_Project_Plan.md)
**Architecture diagram:** [{PREFIX}_System_Architecture.excalidraw](./{PREFIX}_System_Architecture.excalidraw)
**Requirements:** [list each source file with relative link]
**User stories, features & permissions:** [{PREFIX}_User_Stories_Features_Permissions.md](./{PREFIX}_User_Stories_Features_Permissions.md)

**Timeline:** {SPRINT_COUNT} sprints × {SPRINT_DURATION} = **{TOTAL_MVP_WEEKS}** total MVP window · Team: {TEAM_SIZE} · Source: {TIMELINE_SOURCE}
```

### 1.2 Copy-paste message (required — eight sub-blocks)

Section heading: `## Copy-paste message (for stakeholders / kickoff)`

Each sub-block is a bold label followed by prose or bullets:

| Sub-block | Must answer |
|-----------|-------------|
| **What we are building** | Product name, problem today (pain), what the platform replaces or unifies, core value proposition. 2–4 short paragraphs. |
| **Who uses it** | Bullet per role: name, one-line responsibility, what they do in the system. Include all actors from sources (internal, client-side, external if any). |
| **What the MVP does** | Numbered list with **one item per sprint** (`{SPRINT_COUNT}` total). Each item: sprint number, theme, duration if not 1 week, and 1–2 sentence outcome. State explicit **out-of-scope for MVP** items in the same section or immediately after. |
| **How we are building it** | Stack (backend, frontend, DB, auth, tenancy model), architecture pattern (e.g. service layer), async/jobs if any, compliance framework (e.g. POPIA/GDPR), process alignment (e.g. BPMN encoding). |
| **What is intentionally later** | Markdown table: column "After MVP" (Phase 2 / Phase 3) and column "Examples" listing deferred features. |
| **What we still need from the business** | Bulleted open questions, missing documents, decisions not yet made. |
| **Success criteria for MVP** | Testable outcomes — "A [role] can [action]" format. Minimum 5 criteria covering core flows. |

### 1.3 Short version (required)

Section: `## Short version (Slack / email, ~5 sentences)`

Exactly one paragraph, ~5 sentences covering: product, users, MVP timeline, key technical constraint (e.g. API permissions), and what comes after MVP.

### 1.4 Coverage confirmation (required)

Section: `## Coverage confirmation`

Table columns: **Source** | **Item** | **Covered in plan / diagram?**

- One row per significant requirement from each source document (brief bullets, workbook sheets, stakeholder notes).
- Values: `Yes — [location]` | `Partial — [note]` | **Gap** | **TBD**
- Include audit date row in heading if useful: `(audit YYYY-MM-DD)`

Closing **Verdict** paragraph: state whether all Phase 1 / MVP requirements are mapped; list any TBD items and what artifact is needed to close them.

### 1.5 Artifact flow (required)

Section: `## How the pieces fit together`

ASCII diagram showing dependency chain, minimum:

```
Requirements (sources)
        ↓
{PREFIX}_Sprint_Project_Plan.md
        ↓
{PREFIX}_System_Architecture.excalidraw
        ↓
[Existing codebase / scaffold name]
        ↓
{Product} production platform (Phase 1 → 2 → 3)
```

### Acceptance criteria — Document 1

- [ ] All cross-links present (even if Phase 4 files do not exist yet — use planned filenames)
- [ ] Timeline assumptions block present in header
- [ ] Copy-paste block is self-contained (stakeholder needs no other doc to understand MVP)
- [ ] Coverage table has ≥1 row per source document section/sheet
- [ ] No invented requirements not traceable to a source
- [ ] Deferred scope clearly separated from MVP

---

## Document 2 — Sprint Project Plan

**File:** `{PREFIX}_Sprint_Project_Plan.md`
**Sprint count / duration:** From Phase 0 timeline configuration — not hardcoded.
**Audience:** Engineering, product, QA
**Tone:** Technical, actionable, traceable to sources

### 2.1 Document header (required)

```markdown
# {Product} — System Perspective & {SPRINT_COUNT}-Sprint Plan

**Sources:** [linked list]
**Scaffold:** [repo/path and stack one-liner]
**Timeline:** {SPRINT_COUNT} sprints × {SPRINT_DURATION} · {TOTAL_MVP_WEEKS} total · Team: {TEAM_SIZE}
**Diagram:** [{PREFIX}_System_Architecture.excalidraw](./{PREFIX}_System_Architecture.excalidraw)
**Stakeholder summary:** [{PREFIX}_Executive_Summary.md](./{PREFIX}_Executive_Summary.md)
**User stories, features & permissions:** [{PREFIX}_User_Stories_Features_Permissions.md](./{PREFIX}_User_Stories_Features_Permissions.md)
**Date:** YYYY-MM-DD
```

### 2.2 Table of contents (required)

Numbered links to sections 1–7 and appendices A–D.

### 2.3 Section 1 — What the system must be (required)

#### 1.1 Purpose
One paragraph: product definition, tenancy model, domain-specific routing flag if applicable.

#### 1.2 Actors and trust boundaries
Table columns: **Role** | **Boundary** | **System must enforce**

Every role from sources. "System must enforce" = concrete authorization rule, not vague "access control".

#### 1.3 Core domain modules
Table columns: **Module** | **Responsibility** | **Source**

List all modules (auth, tenant, workflows, documents, billing, etc.). Link to architecture diagram for full map. Include Phase 2/3 modules marked with phase.

#### 1.4 Non-negotiable business rules
Numbered list. Each rule: single testable statement (e.g. immutable field, SLA duration, approval chain, offline-only process).

#### 1.5 Scaffold → product mapping
Table: **Scaffold today** | **Product use** — map existing repo patterns to domain (auth, org/tenant, sample CRUD, frontend stores).

#### 1.6 New infrastructure
Bulleted list of additions beyond scaffold (object storage, job queue, audit log, etc.) with sprint when introduced.

#### 1.7 Brief phasing (reference)
Table: **Phase** | **Scope** — Phase 1 (MVP), Phase 2, Phase 3 from sources.

### 2.4 Section 2 — Integrations (required)

#### 2.1 Phase 1 integrations
Table: **Integration** | **Direction** | **MVP behavior**

#### 2.2 Phase 2 integrations
Table: **Integration** | **Purpose**

#### 2.3 Phase 3 integrations
Table: **Integration** | **Purpose**

#### 2.4 Domain routing (if applicable)
Table comparing paths (e.g. regional, product line, or partner vs internal). Columns: **Process area** | **Path A** | **Path B**.

#### 2.5 Portal / scoped permissions summary
Table: **Portal section** | **Role A** | **Role B** — data visibility at high level (detail in Document 3).

#### 2.6 Document gaps
Bulleted list of referenced-but-missing specs. Do not fabricate missing content.

#### 2.7 Third-party DPA / compliance list
Bulleted vendors/systems requiring data processing agreements.

### 2.5 Section 3 — Sprint breakdown (required)

Title: `## 3. Sprint breakdown ({SPRINT_COUNT} × {SPRINT_DURATION})`

Intro note must state: `{SPRINT_COUNT}`, `{SPRINT_DURATION}`, `{TEAM_SIZE}`, `{TIMELINE_SOURCE}`, and process mode (e.g. spec before code). If timeline was inferred, briefly cite scope drivers (module count, workflow count).

**Each sprint (1 through {SPRINT_COUNT}) must contain these subsections:**

| Subsection | Content |
|------------|---------|
| **Goal** | One sentence outcome |
| **Backend** | Bulleted deliverables: models, apps, services, APIs, permissions, migrations |
| **Frontend** | Bulleted deliverables: routes, shells, screens, stores |
| **Integrations** | External systems touched this sprint; "None" if applicable |
| **Exit criteria** | Testable checklist — what must be true to close the sprint |
| **QA focus** | Which permission matrix rows or process paths to smoke-test |

Sprint themes should follow logical dependency order: foundation → core workflows → billing/documents/portals (adapt to domain).

#### Post-sprint note (required after final MVP sprint)
Bulleted list of items explicitly deferred to Phase 2/3.

### 2.6 Section 4 — Sprint calendar at a glance (required)

Table: **Sprint** | **Duration** | **Theme** | **Primary integrations** | **Key risks**

One row per sprint (not per calendar week unless each sprint is 1 week — then **Week** column is acceptable).

### 2.7 Section 5 — Technical decisions (required)

Table: **Area** | **Decision** — auth, async, architecture layers, security baseline, file upload, etc.

### 2.8 Section 6 — Orchestrator / tooling notes (optional)

Table of pipeline tools (company rules MCP, domain expert, spec generator, QA) and status — include if project uses them.

### 2.9 Section 7 — Recommended next steps (required)

Numbered list: confirm timeline if still provisional, missing artifacts to request, branch/task naming, signal to start implementation.

### 2.10 Appendices (all required)

| Appendix | Title | Content |
|----------|-------|---------|
| **A** | Process workbook sheets | Table: **Sheet** \| **Content** — one row per sheet/tab in BPMN or process doc |
| **B** | Phase 1 MVP checklist | Markdown checkboxes `- [ ]` — one per MVP requirement from brief |
| **C** | Diagram coverage | Table mapping each architecture diagram section to source coverage |
| **D** | Full coverage audit | Table: **Requirement** \| **Sprint / phase** \| **Notes** — comprehensive traceability |

### Acceptance criteria — Document 2

- [ ] Sprint count matches Phase 0 timeline configuration (not a default)
- [ ] Every sprint has Backend, Frontend, Integrations, Exit criteria, QA focus
- [ ] No Phase 2/3 item assigned to MVP sprint without explicit deferral note
- [ ] Appendix D row count ≥ coverage table in Document 1
- [ ] Business rules are numbered and testable
- [ ] Scaffold mapping references real repo paths/patterns when known

---

## Document 3 — User Stories, Features & Permissions

**File:** `{PREFIX}_User_Stories_Features_Permissions.md`
**Audience:** Engineering, QA, product
**Tone:** Precise, testable, matrix-driven

### 3.1 Document header (required)

```markdown
# {Product} — User Stories, Features & Permissions

**Product:** {Product full name}
**Sources:** [linked list]
**Version:** 1.0 · YYYY-MM-DD
```

### 3.2 Role naming note (required)

Section immediately after header resolving aliases:

```markdown
**Role naming:** [Explain canonical names and any source conflicts, e.g. "Brief uses X; matrix uses Y — same role, use X in code."]
```

### 3.3 Table of contents (required)

Links to sections 1–4.

### 3.4 Section 1 — User stories (required)

Organize by **Epic** (lettered A, B, C…). Epic title format:

`### Epic {Letter} — {Name} ({Phase} · Sprint {N})`

Intro line for stories section:

> Stories use format: **As a** [role], **I want** [goal], **so that** [benefit].
> **Phase:** P1 = MVP (Sprints 1–{SPRINT_COUNT}), P2 = Phase 2, P3 = Phase 3.

**Per epic — table required:**

| Column | Rule |
|--------|------|
| **ID** | `US-{EpicLetter}{NN}` e.g. US-A01, US-D04 |
| **Story** | Full As a / I want / so that sentence |
| **Acceptance criteria** | Testable bullets in cell; semicolon-separated if multiple |

Minimum epics for a typical B2B platform MVP:

| Epic | Typical scope |
|------|---------------|
| A | Authentication, tenancy, security, audit |
| B | Core entity foundation (clients, users, registry) |
| C | Primary onboarding / intake workflow |
| D–E | Core operational loops (approvals, requests) |
| F | Billing / invoicing (if in MVP) |
| G | Documents / file access |
| H | Lifecycle requests (extension, offboarding) |
| I | Integrations & automation (P2/P3 only) |

Adapt epic names to domain; do not skip epics that exist in approved sprint plan.

### 3.5 Section 2 — Feature catalog (required)

#### 2.1 P1 — MVP features
Table columns: **Feature ID** | **Name** | **Description** | **Stories** | **Sprint**

- IDs: `F-001` through `F-0NN` sequential
- Every P1 user story maps to ≥1 feature
- **Enforcement** note at top: "Enforcement = API + UI unless noted"

#### 2.2 P2 — Post-MVP features
Table: **Feature ID** (`F-101+`) | **Name** | **Description**

#### 2.3 P3 — Advanced features
Table: **Feature ID** (`F-201+`) | **Name** | **Description**

#### 2.4 Platform rules
Table: **Rule ID** (`R-001+`) | **Rule** — cross-cutting business rules not tied to one feature.

### 3.6 Section 3 — Permissions (required)

#### 3.1 Roles
Table: **Role** | **Type** (Platform / Client / External) | **Description**

All roles from Section 1 of sprint plan.

#### 3.2 Client portal — data visibility
Table: **Portal area** | **Data** | **Role columns with ✓ or scope note**

Scope notes: "All on account", "Direct reports only", "Own record only", **No**.

#### 3.3 Action permission matrix
Table: **Action** | one column per role

Legend line required:

> **Y** = allowed · **—** = not allowed · **Y\*** = allowed with scope (direct reports / own record / system)

Rows = every significant action from process docs (submit, approve, reject, generate, download, configure, etc.).

Footnotes († ‡) for conflicts between sources — state which rule wins for MVP.

#### 3.4 API enforcement requirements
Table: **Permission area** | **Enforcement**

Rows for: tenant isolation, scoped roles, self-access, role-specific write restrictions, document download, sensitive endpoints. Each cell describes `get_queryset()`, object permissions, or middleware — not "hide menu item".

#### 3.5 Permission → sprint implementation
Table: **Sprint** | **Permissions to implement**

Maps which matrix rows must work at end of each sprint.

### 3.7 Section 4 — Cross-reference (required)

Table: **Artifact** | **Location** — links to plan, summary, diagram, appendices.

Optional **Story → feature quick map** table: **Epic** | **Feature IDs**

Closing line: `*End of document.*`

### Acceptance criteria — Document 3

- [ ] Every MVP sprint deliverable has ≥1 user story and ≥1 feature
- [ ] Action matrix covers all approval/submit/download actions from sources
- [ ] API enforcement section exists and is specific
- [ ] P2/P3 stories use Phase column only — not mixed into P1 epics
- [ ] Role naming conflicts documented and resolved

---

## Document 4 — System Architecture (Excalidraw)

**File:** `{PREFIX}_System_Architecture.excalidraw`
**Format:** Valid Excalidraw JSON, `"type": "excalidraw"`, `"version": 2`

### 4.1 Canvas layout (required)

| Property | Value |
|----------|-------|
| Orientation | Vertical stack, top to bottom |
| Canvas height | ~2500–3500px (fit all sections) |
| Section gap | ~120–160px vertical between frames |
| Title | Product name, top-left, fontSize ~22 |
| Color scheme | Black stroke `#000000`, white fill `#ffffff`, dashed frame borders |
| Frames | One `frame` element per section with `name` property set |

### 4.2 Eight sections (required — in order)

Each section: frame + section heading text + content shapes (rectangles for components, arrows for flows, text labels).

| # | Frame name | Must contain |
|---|------------|--------------|
| **1** | Actors and portals | Box per role; group by portal (internal / client / employee / external); label trust boundary |
| **2** | Security and compliance | Auth method, RBAC, compliance framework, audit trail, upload validation, secrets/HTTPS |
| **3** | Tenant and core data | Tenant/org model, core entities (employee, client, assignment/scoping), key flags driving routing |
| **4** | Workflows | Box per major process from sources (onboarding, approvals, billing, offboarding); mark Phase 2/3 modules with label |
| **5** | Domain routing | Split paths (regional, partner, product line — whatever domain requires); show divergent integrations per path |
| **6** | Notifications and async | Job queue, scheduled tasks, SLA timers, notification channels; MVP subset vs full matrix |
| **7** | External integrations | Logos/names as text boxes grouped by Phase 1 / 2 / 3 |
| **8** | Infrastructure | Backend framework, frontend framework, database, object storage, cache/queue |

### 4.3 Diagram rules

- Every module in sprint plan §1.3 appears somewhere in sections 3, 4, or 7.
- Phase 2/3 items shown but visually marked (e.g. "(P2)" suffix on label).
- Arrows show primary data flow direction where non-obvious.
- Client portal scoping **not** duplicated here — reference RBAC + direct-report in section 2/3.
- Appendix C in sprint plan must map 1:1 to these eight frame names.

### Acceptance criteria — Document 4

- [ ] Valid JSON parseable by Excalidraw editor
- [ ] Exactly 8 named frames
- [ ] Title present
- [ ] Black/white styling (no required color coding)
- [ ] Content matches approved sprint plan — no orphan modules

---

## Phase 3 — Reference audit (chat output)

Produce before Phase 4. Structure:

### Audit summary table

| # | Category | Source | Finding | Impact | Recommendation |
|---|----------|--------|---------|--------|----------------|
| | Errors | file §section | | | |
| | Mistranslations / naming | | | | |
| | Clarity | | | | |
| | Gaps | | | | |
| | Conflicts | | | | |

### Categories defined

| Category | Look for |
|----------|----------|
| **Errors** | Wrong counts, dates, role lists, feature in wrong phase |
| **Mistranslations / naming** | Same concept, different labels across languages or docs |
| **Clarity** | Missing SLA, undefined approver, ambiguous "admin" |
| **Gaps** | "See appendix X" where X was never provided |
| **Conflicts** | Matrix allows action portal permissions deny; brief vs BPMN scope mismatch |

### Audit verdict (required closing)

One paragraph: proceed to Phase 4 as-is | revise Phase 1–2 first | block on business decision (list decisions).

---

## Cross-document consistency checklist

Before marking Phase 4 complete, verify:

| Check | Documents |
|-------|-----------|
| Role names identical | 1, 2, 3, 4 |
| Sprint count, duration, and themes match | 1, 2, 3 |
| Timeline assumptions block present | 1, 2 |
| Phase 1 scope identical | 1, 2, 3, 4 |
| Every Appendix B checkbox has story + feature | 2, 3 |
| Every Appendix D row has story or feature | 2, 3 |
| Diagram frames cover all §1.3 modules | 2, 4 |
| TBD items same across coverage tables | 1, 2 |
| Relative links work between all four files | 1, 2, 3 |

---

## ID conventions (summary)

| Entity | Pattern | Example |
|--------|---------|---------|
| User story | `US-{Epic}{NN}` | US-C01 |
| P1 feature | `F-{NNN}` | F-017 |
| P2 feature | `F-1xx` | F-103 |
| P3 feature | `F-2xx` | F-201 |
| Platform rule | `R-{NNN}` | R-005 |
