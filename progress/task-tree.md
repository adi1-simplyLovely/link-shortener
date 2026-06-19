# Task Tree: Team Collaboration Feature

## 🗺️ Strategy Summary
- **Planning Strategy**: Hybrid (Top-down plan, Progressive execution)
- **Task Granularity**: Medium-Grained (8-12 tasks, 50-150 LOC each)
- **Critical Path**: T1 -> T2 -> T4 -> T6
- **Riskiest Task**: T6 (Invite Acceptance) due to public exposure and multiple logic failure modes.

---

## 🤝 Interface Contracts

### Contract: [C1] Team & Invitation Schema
- **Upstream (T1, T2)** produces:
    - `teams` table: `id` (INT), `name` (STR), `created_at` (DT)
    - `invitations` table: `id` (INT), `team_id` (FK), `email` (STR), `token` (STR), `role` (STR: member/admin), `invited_by` (STR: api_key), `expires_at` (DT)
- **Downstream (T3, T4, T6)** expects:
    - Team creation returns the full `Team` object.
    - Invite creation requires `team_id`, `email`, and `role`.
    - Invite acceptance looks up by `token` and joins user to `team_id`.

---

## 🌳 The Tasks

### [T1] [x] Initialize Alembic & Define Team Model
- **Input**: `config.py`, `database.py`, `models.py`
- **Output**: `alembic/` config, `models.py` update, `versions/init_teams.py`
- **Acceptance**: `alembic current` shows the first migration. Team table exists in DB. [VERIFIED]
- **Dependencies**: None

### [T2] [x] Define Invitation Model & Relationships
- **Input**: `models.py` (from T1)
- **Output**: `models.py` update, `versions/add_invitations.py`
- **Acceptance**: Invitation table exists with FK to teams. Includes `role` and `invited_by`. [VERIFIED]
- **Dependencies**: T1

### [T3] [x] Team Creation API (POST /teams)
- **Input**: `routers/links.py` (pattern), `dependencies.py` (auth)
- **Output**: `routers/teams.py`, `main.py` update
- **Acceptance**: `POST /teams` returns 201 and creates a team record. Verified via integration test. [VERIFIED]
- **Dependencies**: T1

### [T4] Invite Creation API (POST /teams/{id}/invites)
- **Input**: `routers/teams.py` (from T3), `models.py` (from T2)
- **Output**: `routers/teams.py` update
- **Acceptance**: Returns a 32-char token and expires_at. Record exists with `role` and `invited_by`.
- **Dependencies**: T2, T3

### [T5a] Create Mock Email Service
- **Input**: None (New utility)
- **Output**: `app/utils/email.py`
- **Acceptance**: Function `send_mock_email` logs the link to console/log file.
- **Dependencies**: None

### [T5b] Implement Background Email Sending
- **Input**: `routers/teams.py` (from T4), `app/utils/email.py` (from T5a)
- **Output**: `routers/teams.py` update (BackgroundTasks)
- **Acceptance**: Creating an invite triggers a log entry with the invite URL.
- **Dependencies**: T4, T5a

### [T6] Invite Acceptance API (POST /invites/{token}/accept)
- **Input**: `models.py`, `routers/teams.py`
- **Output**: New public endpoint in `routers/teams.py` or `routers/invites.py`
- **Acceptance**: Valid token joins user to team; Expired token returns 410.
- **Dependencies**: T4

### [T7] Team Permission Middleware
- **Input**: `dependencies.py`
- **Output**: `dependencies.py` update (`get_current_team_admin`)
- **Acceptance**: `POST /invites` returns 403 if user is not the team owner.
- **Dependencies**: T3

### [T8] Team Activity/Audit Log
- **Input**: `models.py`
- **Output**: `Activity` model and triggers in team/invite endpoints.
- **Acceptance**: Querying the Activity table shows "Team Created" and "User Joined" events.
- **Dependencies**: T3, T6
