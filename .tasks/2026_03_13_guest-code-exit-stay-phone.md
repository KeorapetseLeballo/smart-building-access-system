# Task: Guest stay period, exit-by-code, phone, arrival WebSocket notifications

**Status:** EXECUTE complete — awaiting user SUCCESSFUL / UNSUCCESSFUL  
**Mode:** enterprise (orchestrator)  
**Branch:** `enhancement/2026_03_13_guest-stay-exit-notifications`  
**Created:** 2026-03-13

## Orchestrator progress

| Step | Status |
|------|--------|
| 1. Company alignment (Obsidian) | Done — empty vault |
| 2. Domain analysis | Done |
| 3. Specter spec | Done |
| 4. Git branch | Done (no remote develop; branch from current HEAD) |
| 5. Implementation | Done |
| 6. QA Validator | Done — scores 100; no issues |

## Task Progress

- Implemented max stay, SA phone, exit-by-code, overdue id-exit, Channels WS notifications, Vite UI.
- Tests: 22 passed (phone, invitations, security verify, notifications).
- Pre-commit config missing in repo; ruff cleaned on touched files.
- QA Validator: architecture/security/performance 100.

## Locked requirements

1. Multi-day stay via **start date + end date only**; expires after midnight of last day (`Africa/Johannesburg`); admin `max_visitor_stay_days` default **7**.
2. Guest **phone required**; **SA mobile** format.
3. In-window leave: security re-enters **same code** on Verify → confirm leave.
4. Overdue/expired: code exit **blocked**; security **id-based** exit only (Inside/Overdue).
5. On **successful entry**: create in-app notification + push via **WebSocket** to resident.
6. No AI; no new Celery requirement for this feature (sync create + `group_send`).

---

## [CHANGE PLAN]

### Rationale

Close three product gaps: (a) stay window is full single UTC day with no admin max; (b) exit ignores the guest code except via invitation id; (c) residents get no live arrival signal. Reuse existing `Invitation.valid_from`/`expires_at`, `Visitor.phone`, and `Notification` model; add policy field, exit-by-code API, Channels WebSocket, and Vite UI.

### Files to change / add

**Backend — policy & invitations**

- `services/apps/buildings/models.py` — add `AccessPolicy.max_visitor_stay_days`
- `services/apps/buildings/migrations/000X_max_visitor_stay_days.py` — migration default 7
- `services/apps/buildings/serializers.py` — expose field on read/write
- `services/apps/buildings/services.py` — `update_access_policy` allowlist
- `services/apps/access/phone.py` (**new**) — SA mobile normalize/validate
- `services/apps/access/serializers.py` — create visitor fields; CodeExitSerializer
- `services/apps/access/services.py` — `create_visitor_invitation` stay window + phone
- `services/apps/access/security_services.py` — `record_exit_by_code`; tighten `record_exit`; preview `can_exit`; notify on entry
- `services/apps/access/security_views.py` — `SecurityCodeExitView`
- `services/config/urls.py` — register exit-by-code + notification routes

**Backend — notifications & WebSocket**

- `services/apps/notifications/services.py` (**new**)
- `services/apps/notifications/serializers.py` (**new**)
- `services/apps/notifications/views.py` — replace stub
- `services/apps/notifications/consumers.py` (**new**)
- `services/apps/notifications/routing.py` (**new**)
- `services/apps/notifications/auth.py` (**new**) — JWT for WS
- `services/config/asgi.py` — ProtocolTypeRouter + AuthMiddlewareStack / JWT
- `services/config/settings.py` — `channels`, `CHANNEL_LAYERS`, `INSTALLED_APPS`
- `services/pyproject.toml` — `channels`, `channels-redis`, `daphne`
- `README.md` — note ASGI/daphne for local WS (minimal)

**Frontend**

- `client/src/pages/ResidentDashboard.tsx` — phone + start/end dates; show window/phone
- `client/src/pages/BuildingsPage.tsx` — max stay days in policy form
- `client/src/pages/SecurityVerifyPage.tsx` — confirm leave when `can_exit`
- `client/src/pages/SecurityInsidePage.tsx` — id exit only when overdue
- `client/src/pages/SecurityOverduePage.tsx` — keep id exit (already overdue)
- `client/src/pages/ResidentNotificationsPage.tsx` (**new**)
- `client/src/hooks/useNotificationSocket.ts` (**new**)
- `client/src/components/NotificationBell.tsx` (**new**)
- `client/src/components/AppShell.tsx` — optional bell slot for resident
- `client/src/App.tsx` — notifications route + nav
- `client/src/types/notifications.ts` (**new**)
- `client/src/lib/api.ts` — optional `getWsBase()` helper or env in hook
- `client/.env.example` if present — `VITE_WS_URL`

**Tests**

- `services/apps/access/test_security_verify.py` — exit-by-code, overdue rules, `can_exit`
- `services/apps/access/test_invitations_create.py` (**new**) — stay max, phone, dates
- `services/apps/access/test_phone.py` (**new**)
- `services/apps/notifications/tests.py` — create/list/read + entry creates notification
- `services/apps/notifications/test_ws.py` (**new**, optional/light) — consumer auth smoke if feasible

---

## Data structures

### `AccessPolicy` (add)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `max_visitor_stay_days` | `PositiveIntegerField` | `7` | Min 1 on write serializer |

### Stay window computation (`Africa/Johannesburg`)

- Input: `visit_start_date`, `visit_end_date` as `YYYY-MM-DD`
- `valid_from` = start of `visit_start_date` in `Africa/Johannesburg`
- `expires_at` = end of `visit_end_date` in `Africa/Johannesburg` (last representable instant before next midnight, matching existing `.999000` pattern or `next_day 00:00 - 1µs`)
- Store as timezone-aware datetimes (Django UTC in DB)
- Stay length days = `(end_date - start_date).days + 1`
- Reject if `end_date < start_date`
- Reject if stay length > `policy.max_visitor_stay_days`
- Reject if `expires_at <= now`

### SA mobile

- Accept: `0XXXXXXXXX` (10 digits), `27XXXXXXXXX`, `+27XXXXXXXXX`, optional spaces/dashes
- National mobile: 9 digits after country code, first digit in `{6,7,8}`
- Normalize stored value to `+27XXXXXXXXX` (12 chars: `+27` + 9 digits)
- Invalid → serializer / `GatePassError` 400 `"Enter a valid South African mobile number"`

### `invitation_preview` additions

```text
can_enter: bool   # existing
already_inside: bool  # existing
is_overdue: bool  # existing
can_exit: bool    # NEW: status==ENTERED and now <= expires_at
```

### Notification payload (REST + WS)

```text
{
  id, type, title, body, readAt, createdAt,
  // optional metadata for client deep-link (if added to model later: skip — keep body text-rich)
}
```

Type constant: `GUEST_ARRIVED`  
Title: `"Guest arrived"`  
Body: `"{visitor.full_name} has arrived at {building.name}."`

WS event envelope:

```text
{ "event": "notification.created", "notification": { ...serializer fields... } }
```

Channel group name: `user_{user_id}`

---

## APIs

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/v1/invitations/` | Resident | Create visitor invite (updated body) |
| PATCH/PUT | `/api/v1/buildings/<id>/access-policy/` | Admin (existing) | Include `maxVisitorStayDays` |
| POST | `/api/v1/security/codes/lookup/` | Security | Preview; include `can_exit` |
| POST | `/api/v1/security/codes/entry/` | Security | Entry; side-effect notification + WS |
| POST | `/api/v1/security/codes/exit/` | Security | Exit by code (in-window only) |
| POST | `/api/v1/security/invitations/<id>/exit/` | Security | Id exit **only if overdue** |
| GET | `/api/v1/notifications/` | Authenticated user | List own notifications (`?unread=1` optional) |
| POST | `/api/v1/notifications/<id>/read/` | Authenticated | Mark one read |
| POST | `/api/v1/notifications/read-all/` | Authenticated | Mark all read |
| WS | `/ws/notifications/?token=<jwt_access>` | JWT query | Live pushes |

### Create visitor request body (camelCase via existing middleware)

```text
buildingId: string
visitorFullName: string
visitorPhone: string  # required
visitStartDate: string  # YYYY-MM-DD
visitEndDate: string    # YYYY-MM-DD
description?: string
```

Remove reliance on `visitDate` for visitor creates (breaking for old clients; Vite is the primary client).

### Exit-by-code request

```text
{ "code": "123456" }  # RegexField ^\d{4,10}$
```

### Errors (GatePassError patterns)

| Case | Status | Message |
|------|--------|---------|
| Invalid/unknown code (exit) | 401 | `Invalid or expired access code` (uniform) |
| ENTERED but overdue (code exit) | 400 | `Visit window has expired; use security overdue exit` |
| Not ENTERED (code exit) | 400 | `Visitor is not currently inside` |
| Id exit while not overdue | 400 | `Use the access code on Verify to confirm leave` |
| Id exit wrong status | 400 | `Visitor is not currently inside` |
| Stay too long | 400 | `Stay cannot exceed {N} days for this building` |
| End before start | 400 | `End date must be on or after start date` |
| Bad phone | 400 | `Enter a valid South African mobile number` |

---

## Service / function signatures

### `apps.access.phone`

- `normalize_sa_mobile(value: str) -> str` — raises `GatePassError` if invalid

### `apps.access.services.create_visitor_invitation`

- Signature unchanged: `(resident_id: str, data: dict) -> tuple[Invitation, str]`
- Read `visit_start_date`, `visit_end_date`, required `visitor_phone`
- Apply Johannesburg day bounds + max stay check against `policy.max_visitor_stay_days`
- Persist normalized phone on `Visitor`

### `apps.access.security_services`

- `invitation_preview(..., can_exit: bool | None = None)` — compute `can_exit` if not passed
- `record_exit_by_code(security_user, code: str, *, client_ip: str | None = None) -> Invitation`
  - Rate limit like entry
  - Find credential (same as entry path with `select_for_update`)
  - Building assignment check
  - Require `status == ENTERED`
  - If `now > expires_at` → overdue error (no code exit)
  - Create `AccessEvent` EXIT; set `COMPLETED`; audit `ACCESS_EXIT` with metadata `via: "code"`
- `record_exit(security_user, invitation_id, notes=None) -> Invitation`
  - After ENTERED check: if `now <= expires_at` → reject (must use code)
  - If overdue: allow as today; metadata `via: "security_override"`
- `record_entry(...)` — after successful entry + commit path: call `notify_guest_arrived(invitation)`
  - Notification failure must not roll back entry: call **after** successful DB state, wrap push in try/except log (or create notification inside transaction, push after `transaction.on_commit`)

### `apps.notifications.services`

- `create_notification(*, user_id: str, type: str, title: str, body: str) -> Notification`
- `list_notifications(user_id: str, *, unread_only: bool = False) -> QuerySet`
- `mark_read(user_id: str, notification_id: str) -> Notification`
- `mark_all_read(user_id: str) -> int`
- `notify_guest_arrived(invitation: Invitation) -> Notification` — create + `push_notification_ws`
- `push_notification_ws(user_id: str, notification: Notification) -> None` — `async_to_sync(channel_layer.group_send)(...)`

### Views

- `SecurityCodeExitView.post` — `CodeExitSerializer` → `record_exit_by_code` → preview response 200
- `NotificationListView.get`
- `NotificationMarkReadView.post`
- `NotificationMarkAllReadView.post`
- Permissions: authenticated; users only see own rows (`IsAuthenticated`)

### WebSocket

- `NotificationConsumer(AsyncJsonWebsocketConsumer)`
  - `connect`: validate JWT from query `token`; reject if invalid/expired; `group_add(user_{id})`; accept
  - `disconnect`: group_discard
  - `notification_message` handler: send JSON to client
- Auth: decode SimpleJWT access token; load user; inactive → close
- ASGI: `ProtocolTypeRouter` with `http` → Django ASGI; `websocket` → JWT middleware + URLRouter

### Dependencies

```text
poetry add channels channels-redis daphne
```

Settings:

```text
INSTALLED_APPS += ["channels", "daphne"]  # daphne before django if required by Channels docs
ASGI_APPLICATION = "config.asgi.application"
CHANNEL_LAYERS = {
  "default": {
    "BACKEND": "channels_redis.core.RedisChannelLayer",
    "CONFIG": {"hosts": [REDIS_URL parsed or redis://127.0.0.1:6379/0]},
  }
}
```

Local run: prefer Daphne/ASGI so WS works (`poetry run daphne -b 127.0.0.1 -p 8000 config.asgi:application`). Document in README. Redis already assumed for Celery/cache.

---

## Frontend specifications

### `ResidentDashboard`

- Fields: visitor name; **required** phone (placeholder e.g. `082 123 4567`); `visitStartDate`; `visitEndDate` (both `type="date"`)
- Client-side: end >= start; optional soft check against metrics if `maxVisitorStayDays` exposed on metrics buildings — expose `maxVisitorStayDays` on each building in `get_resident_metrics` for UX
- POST body uses new fields
- List rows: show phone if present; show start–end / expires

### `BuildingsPage`

- Policy form field: Max visitor stay (days), default from policy
- Save sends `maxVisitorStayDays`

### `SecurityVerifyPage`

- Extend Preview type with `canExit: boolean`
- When `preview.canEnter` → keep Confirm entry (unchanged)
- When `preview.canExit` → show **Confirm leave** button calling `POST /security/codes/exit/` with `{ code }` (JSON); success message `"Exit recorded."`; clear preview/code
- When `alreadyInside && !canExit` (overdue) → message: code cannot be used to leave; use Overdue/Inside list
- Remove copy that says only “Record exit from the Inside list” for non-overdue

### `SecurityInsidePage`

- Show **Record exit** button **only if** `row.isOverdue`
- Else show muted hint: “Confirm leave on Verify with guest code”

### `SecurityOverduePage`

- Keep id-based Record exit (all rows overdue)

### Notifications UI

- Nav: `{ to: "/resident/notifications", label: "Notifications" }`
- `ResidentNotificationsPage`: list from GET; mark read on click; mark all read
- `NotificationBell` in `AppShell` header when `user.role === "RESIDENT"`: unread count; toast/banner on WS `notification.created`
- `useNotificationSocket`: connect to `VITE_WS_URL ?? derive from VITE_API_URL` (`ws://127.0.0.1:8000/ws/notifications/?token=...`); reconnect with backoff; cleanup on logout

---

## Error handling strategy

- All business rules in services; views thin
- Uniform invalid-code responses for wrong building / bad code on exit-by-code (no oracle)
- Notification WS push failures logged; entry still succeeds (`transaction.on_commit`)
- Phone/PII: never log raw phone or plaintext codes
- Serializer validation for format; service re-validates stay against policy (source of truth)

---

## Testing approach

1. **Phone unit tests** — valid/invalid SA numbers; normalization
2. **Invitation create** — multi-day OK; exceed max days 400; missing phone 400; end before start 400; expires at end of last SA day
3. **Exit by code** — enter then exit with same code → COMPLETED + EXIT event; second exit fails
4. **Exit by code overdue** — ENTERED + past expires_at → 400; id exit succeeds
5. **Id exit in-window** → 400 must use code
6. **Entry creates notification** for resident; list endpoint returns it
7. **Lookup preview** — ENTERED in-window → `can_exit` true; overdue → `can_exit` false
8. Pre-commit: `cd services && poetry run pre-commit run --all-files`

---

## Out of scope

- Push email/SMS
- Delivery-pass multi-day changes
- Next.js `src/` app updates (Vite `client/` is primary)
- Encrypting phone at rest
- Celery fan-out for notifications

---

## IMPLEMENTATION CHECKLIST

1. Create/confirm work branch `enhancement/2026_03_13_guest-stay-exit-notifications` from `develop` (EXECUTE only).
2. Add Poetry deps: `channels`, `channels-redis`, `daphne` in `services/`.
3. Configure `settings.py`: Channels app, `ASGI_APPLICATION`, `CHANNEL_LAYERS` on Redis.
4. Rewrite `config/asgi.py` with HTTP + WebSocket routing.
5. Add `AccessPolicy.max_visitor_stay_days` (default 7) + migration.
6. Update buildings serializers/services + `BuildingsPage` policy field.
7. Add `apps/access/phone.py` with `normalize_sa_mobile`.
8. Update `CreateVisitorInvitationSerializer`: required `visitor_phone`; `visit_start_date`/`visit_end_date`; drop visitor `visit_date`.
9. Update `create_visitor_invitation` for Johannesburg window + max stay + normalized phone.
10. Expose `max_visitor_stay_days` on resident metrics buildings payload.
11. Extend `invitation_preview` with `can_exit`.
12. Implement `record_exit_by_code`; wire `SecurityCodeExitView` + URL `/api/v1/security/codes/exit/`.
13. Restrict `record_exit` (id) to overdue-only; update audit metadata.
14. Implement notifications services (create/list/mark read/mark all + guest arrived + WS push).
15. Implement notification REST views/serializers/urls.
16. Implement JWT WebSocket consumer + routing + auth helper.
17. Call `notify_guest_arrived` from `record_entry` via `transaction.on_commit`.
18. Update `ResidentDashboard` form (phone, start/end dates) and list display.
19. Update `SecurityVerifyPage` for Confirm leave / overdue messaging using `canExit`.
20. Update `SecurityInsidePage` to show id exit only when overdue.
21. Add resident Notifications page, bell, socket hook, App routes/nav.
22. Add/adjust backend tests (phone, create, exit-by-code, overdue rules, notifications).
23. Run `poetry run pytest` for affected tests; fix failures.
24. Run `cd services && poetry run pre-commit run --all-files`; fix until green.
25. Call QA Validator MCP with implementation path + spec; address critical/high issues.
26. Update Task Progress; ask user SUCCESSFUL / UNSUCCESSFUL per EXECUTE protocol.

---

## Approval

Plan ready. Approve with **`ENTER EXECUTE MODE`** (optional description: `enhancement guest-stay-exit-notifications`).
