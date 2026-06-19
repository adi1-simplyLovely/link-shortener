# Context Bundles: Invitation Lifecycle

## TASK: [T4] Invite Creation API (POST /teams/{id}/invites)
**Description**: Implement the endpoint to create a new invitation for a team. Must generate a 32-char token and set an expiration (e.g., 24h).

### SYSTEM CONTEXT
- **File**: `progress/architecture.md` (Foundation)

### FILES TO READ
1. `apps/api/app/routers/teams.py`
   - **Reason**: Shows existing `/teams` prefix and `create_team` pattern.
   - **If omitted**: Agent might use wrong router prefix or inconsistent session handling.
2. `apps/api/app/routers/links.py`
   - **CRITICAL REFERENCE**: Shows the standard ground truth for `HTTPException` patterns and router structure.
   - **If omitted**: Agent might hallucinate custom error formats (e.g., `{"error": ...}`).
3. `apps/api/app/models.py`
   - **Reason**: Contains the `Invitation`, `Team`, and `User` SQLAlchemy models.
   - **If omitted**: Agent will hallucinate field names or miss the `User` relationship.
4. `apps/api/app/schemas.py`
   - **Reason**: Needs to define `InviteCreate` and `InviteResponse`.
   - **If omitted**: Agent will invent its own schema names or structure.

### FILES TO MODIFY
- `apps/api/app/routers/teams.py`: Add the `create_invite` endpoint.
- `apps/api/app/schemas.py`: Add `InviteCreate` and `InviteResponse`.

---

## TASK: [T5a] Mock Email Service
**Description**: Create a utility to "send" emails by logging them.

### SYSTEM CONTEXT
- **File**: `progress/architecture.md`

### FILES TO READ
1. `apps/api/app/main.py`
   - **Reason**: Shows how logging is configured (`logger = logging.getLogger(__name__)`).
2. `apps/api/app/config.py`
   - **Reason**: Contains application settings (e.g., base URL).
   - **If omitted**: Agent might hardcode environment-specific strings (e.g., `localhost:8000`).

### FILES TO MODIFY
- `apps/api/app/utils/email.py` [NEW]: Create this file.

### EXPECTED OUTPUT
- A function `send_invite_email(email: str, token: str)` that logs the full invite URL.

---

## TASK: [T6] Invite Acceptance API (POST /invites/{token}/accept)
**Description**: Public endpoint to accept an invitation. Joins the user (linked to the API Key) to the team.

### SYSTEM CONTEXT
- **File**: `progress/architecture.md`

### FILES TO READ
1. `apps/api/app/models.py`
   - **Reason**: Contains `User`, `Team`, and `Invitation` models. CRITICAL for understanding many-to-many relationships (how a user joins a team).
   - **If omitted**: Agent will likely fail to implement the team-join logic or hallucinate missing link tables.
2. `apps/api/app/routers/teams.py` (updated by T4)
   - **Reason**: Reference for the Invitation ID lookup.
   - **If omitted**: Agent might use different error codes for "Expired" (410) vs "Not Found" (404).

### FILES TO MODIFY
- `apps/api/app/routers/teams.py`: Add the acceptance logic.
