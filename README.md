# SAFE-ALERT — Baclayon BDRRM Information System

**Barangay Disaster Risk Reduction and Management Information System with Household Vulnerability Classification for Disaster Evacuation Prioritization**

A mobile-responsive, web-based BDRRM system for **Cambanac** (upland, ~621 residents, 5 evacuation centers) and **Poblacion** (coastal, ~2,106 residents, 7 evacuation centers), Municipality of Baclayon, Bohol, Philippines. Centralizes household vulnerability, evacuation center state, emergency contacts, and BDRRM announcements, and automates **CART (Classification and Regression Tree)** evacuation prioritization (High / Medium / Low).

> **Scope limits per thesis:** No predictive analytics, no real-time weather, no live GIS, no AI forecasting, no national DB integration. SMS is outbound-only via a third-party gateway (mockable). All data is **synthetic/anonymized** — no real resident PII — per RA 10173 (Data Privacy Act) and ERB approval.

---

## Tech Stack

| Layer | Tech |
|---|---|
| **Frontend** | Vue 3 (Composition API) + Vue Router + Pinia + Tailwind CSS 3, Vite 5, Axios, mobile-responsive |
| **Backend** | Django 5.2 + Django REST Framework + Token Auth, role-scoped permission classes |
| **Database** | PostgreSQL (native UUID PKs, BOOLEAN, CHECK via `choices`) — falls back to SQLite for sandbox/dev |
| **ML** | `scikit-learn` `DecisionTreeClassifier(criterion='gini', max_depth=6)` as CART; rule-based fallback |
| **Architecture** | Decoupled SPA: Vue frontend → Django REST API |

---

## Quick Start (Sandbox / Local)

### 1) Backend

```bash
# from repo root
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt   # or ./requirements.txt

# ENV (optional): dev uses SQLite by default, no DB setup needed
# For PostgreSQL, create DB and set env:
# createdb safeme
# export USE_POSTGRES=true POSTGRES_DB=safeme POSTGRES_USER=postgres POSTGRES_PASSWORD=postgres POSTGRES_HOST=localhost POSTGRES_PORT=5432

cd backend
python manage.py migrate
python manage.py seed                 # synthetic data for both barangays (idempotent; use --clear to wipe)
python manage.py createsuperuser      # optional (seed already creates admin/admin123)
python manage.py runserver 0.0.0.0:8000
```

API health: `http://localhost:8000/api/health/` → `{"status":"ok"}`

### 2) Frontend

```bash
cd frontend
npm install
npm run dev      # → http://localhost:5173  (proxies /api to :8000)
# production build:
npm run build    # → frontend/dist
```

In the Arena/E2B sandbox the frontend is proxied as `https://5173-<id>.e2b.app` and the API as `https://8000-<id>.e2b.app`. Vite is already configured with `allowedHosts:true` and `proxy:/api→127.0.0.1:8000`.

### 3) Run CART Unit Tests

```bash
cd backend
python manage.py test households --verbosity=2
# or direct:
python -m households.cart_service   # prints tree + sample classifications
```

Expected: 11 tests pass. Tree uses Gini, `max_depth=6`.

---

## Demo Accounts

All demo accounts use password **`safeme123`** (superuser `admin` → `admin123`).

| Username | Role | Barangay | Notes |
|---|---|---|---|
| `secretary_cambanac` | Barangay Secretary (Admin) | Cambanac | Full CRUD + user mgmt + staging SMS |
| `chair_cambanac` | BDRRMC Chairperson | Cambanac | Approve/deny SMS, oversight |
| `kagawad_cambanac` | Barangay Kagawad/Tanod | Cambanac | Field validation, center occupancy |
| `bhw_cambanac_p1` | Barangay Health Worker | Cambanac, Purok 1 | **Health indicators only** (`has_*`) in assigned purok |
| `bhw_cambanac_p2` | BHW | Cambanac, Purok 2 | likewise |
| `resident_cambanac` | Resident | Cambanac | **Self-scoped** read-only, linked to 1 household |
| `secretary_poblacion` | Secretary | Poblacion | same as above, Poblacion scope |
| `chair_poblacion` | Chair | Poblacion | approve SMS |
| `kagawad_poblacion` | Kagawad/Tanod | Poblacion | field ops |
| `bhw_poblacion_p1` | BHW | Poblacion, Purok 1 |  |
| `bhw_poblacion_p3` | BHW | Poblacion, Purok 3 |  |
| `resident_poblacion` | Resident | Poblacion | own HH only |
| `mdrrmo_officer` | MDRRMO Officer | — (municipal) | **Read-only across both barangays**, compliance reports |
| `admin` | Superuser | Cambanac | Full access |

**Login:** `POST /api/auth/login/` → `{token, user}`; frontend stores `Token` and sends `Authorization: Token <token>`.

**Password reset:** `POST /api/auth/password-reset/` `{username}` → generates new password (mock SMS channel) and returns it for demo. `POST /api/auth/change-password/` for authenticated change.

---

## Actors & RBAC (Server-Enforced)

| Role | Scope | Permissions |
|---|---|---|
| **Barangay Secretary (Administrator)** | Own barangay | Full CRUD on households, users (create/assign roles/deactivate), centers (create/archive), hazard maps, announcements, stage SMS, all reports |
| **MDRRMO Officer** | **Both barangays**, read-only, municipal | Read household distributions, center status, announcements, SMS logs, compliance reports. No barangay filter. |
| **BDRRMC Chairperson** | Own barangay (executive oversight) | View dashboards, **approve/deny staged SMS**, modify centers/announcements during disaster, executive/compliance reports |
| **Barangay Kagawad/Tanod** | Own barangay, field ops | Field-validation edits to households, manage center operational data (occupancy/resources/status), operational/logistics reports. **Cannot** create/authorize SMS |
| **Barangay Health Worker (BHW)** | **Assigned purok only** | Update **health indicators only** (`has_senior_citizen`, `has_pwd`, `has_pregnant_member`, `has_child`, `has_solo_parent`), view vulnerability/priority lists, zone checklists |
| **Resident** | **Own household only** | Read own profile + CART priority, receive SMS, view public centers/announcements/maps |

RBAC is enforced in **DRF permission classes** (`accounts/permissions.py`) + queryset scoping (`barangay_id` / `assigned_purok` / `household_id`). Vue Router guards are cosmetic only.

---

## Functional Modules (6 Use Cases)

### 4.1 Manage Accounts
- Secretary creates accounts, assigns role & barangay scope, activates/deactivates.
- All roles can `GET /api/auth/me/` and `PATCH /api/auth/me/update/` (email, contact) + `POST /api/auth/change-password/`.
- Password reset generates a new password via mock channel.
- Validation + RBAC on activation checked server-side.

### 4.2 Manage Household Records (Core)
- Secretary encodes/updates/archives `Household` (composition, contact, address, purok, total_members) via `POST/PATCH/DELETE /api/households/`.
- BHW updates **only vulnerability health flags** via `PATCH /api/households/{id}/vulnerability/` (server rejects non-health fields for BHW).
- Kagawad performs field-validation updates.
- **On every household create/update or vulnerability edit: CART runs synchronously**, assigns `evacuation_priority` (High/Medium/Low) + `priority_score`, dashboard refreshes immediately.
- Members via `POST /api/household-members/` (auto-syncs household `total_members` and vulnerability flags).
- Read-only for Chair/MDRRMO/Resident (scoped).

### 4.3 Manage Evacuation Centers
- Secretary: `POST /api/evacuation-centers/` (name, address, capacity, contact) and archive.
- Kagawad: `POST /api/evacuation-centers/{id}/update-occupancy/` → `current_occupancy`, `status`, resources, facility condition.
- Chair: oversight + can modify during active disaster.
- MDRRMO: read-only both barangays.
- Public: `GET /api/public/evacuation-centers/` (no auth) — capacity, occupancy, availability, rate, status.

### 4.4 Announcements / Alerts (Dual-Authorization SMS)
- Secretary authors announcements `POST /api/announcements/` (title, body, publish/expiry, `is_public`, categories: Advisory/Alert/Informational/Emergency).
- **Emergency SMS**: Secretary stages `POST /api/sms-notifications/` with `recipient_type` (`All`/`High`/`Medium`/`Low`/`Custom`) → `approval_status: Pending`.
- Chair must **approve** `POST /api/sms-notifications/{id}/approve/` or **deny** `.../deny/` — no auto-send.
- On approve: system pulls validated contacts from `Household`, sends via `SmsGateway` abstraction (`announcements/sms_gateway.py` — `MockSmsGateway` for sandbox, `SemaphoreGateway` stub for real), logs per-recipient `SmsLog` (`Delivered`/`Failed`/`Pending`, `gateway_response`, `siren_fallback`), updates `SmsNotification.sent_count / failed_count / status`.
- Households with empty `contact_number` get `siren_fallback=true` (logged, siren hardware out of scope).

### 4.5 Public Maps
- Secretary uploads/updates `HazardMap` (title, hazard_type `Flood/Storm Surge/Landslide/Earthquake`, source, `map_url`, description) — links to **Project NOAH** (`https://noah.up.edu.ph/know-your-hazards`), not embedded GIS.
- All roles + unauthenticated: `GET /api/public/hazard-maps/` and `GET /api/hazard-maps/` (auth).

### 4.6 Generate Reports
Role-scoped, print/PDF-ready (browser print):
- Secretary/Kagawad/Chair: `GET /api/reports/demographic/`, `.../vulnerability/`, `.../evacuation-centers/`, `.../sms/`
- MDRRMO: `GET /api/reports/compliance/` — consolidated across Cambanac + Poblacion
- BHW: `GET /api/reports/zone-checklist/?purok=Purok+1` — vulnerable-sector checklists for assigned zone

---

## Database Schema (16 Tables, PostgreSQL)

All PKs are **UUID** (`default=uuid4`), BOOLEAN for flags, ENUM via `choices` + CHECK (Django). Soft-delete via `is_archived`/`archived_at` (never hard-delete). Indexes on `barangay_id`, `household_id`, `status`/`priority`.

| # | Table | PK | Key fields |
|---|---|---|---|
| 1 | `barangays` | `barangay_id` | `name` (unique), `municipality`, `province`, `contact_number`, `created_at` |
| 2 | `emergency_contacts` | `contact_id` | `barangay FK`, `name`, `organization`, `role ENUM`, `contact_number`, `email`, `is_active`, `is_archived` |
| 3 | `evacuation_centers` | `center_id` | `barangay FK`, `name`, `address`, `capacity`, `current_occupancy` (default 0), `status ENUM Active/Inactive/Under Maintenance`, `contact_person`, `managed_by FK→users`, timestamps, soft-delete |
| 4 | `users` | `user_id` | `barangay FK nullable`, `username unique`, `email`, `password (hashed)`, `role ENUM 6 values`, `status ENUM Active/Inactive/Archived`, `contact_number`, `assigned_purok`, `household FK`, `is_active` |
| 5 | `households` | `household_id` | `barangay FK`, `household_number unique`, `head_of_family`, `contact_number`, `address`, `purok` (indexed), `total_members`, `evacuation_priority ENUM High/Medium/Low`, `priority_score DECIMAL(5,2)`, `encoded_by FK→users`, soft-delete |
| 6 | `hazard_maps` | `map_id` | `barangay FK`, `map_title`, `hazard_type ENUM Flood/Storm Surge/Landslide/Earthquake`, `source`, `map_url`, `description`, `uploaded_by FK→users`, soft-delete |
| 7 | `sms_logs` | `log_id` | `sms FK→sms_notifications`, `household FK`, `contact_number`, `delivery_status ENUM Delivered/Failed/Pending`, `gateway_response`, `siren_fallback BOOLEAN`, soft-delete |
| 8 | `announcements` | `announcement_id` | `barangay FK nullable`, `title`, `body`, `is_public BOOLEAN`, `posted_by FK→users`, `published_at`, `expires_at`, soft-delete |
| 9 | `sms_notifications` | `sms_id` | `barangay FK`, `subject`, `message_body`, `recipient_type ENUM All/High/Medium/Low/Custom`, `total_recipients`, `sent_count`, `failed_count`, `status ENUM Pending/Sent/Partially Sent/Failed`, `approval_status ENUM Pending/Approved/Denied`, `initiated_by/approved_by FK→users`, `custom_households M2M`, timestamps, soft-delete |
| 10 | `vulnerability_indicators` | `indicator_id` | `household OneToOne`, `has_senior_citizen`, `has_pwd`, `has_pregnant_member`, `has_child`, `has_solo_parent` (BOOLEAN), `house_material ENUM Concrete/Mixed/Light/Salvaged`, `roof_material ENUM GI Sheet/Cogon/Mixed/Concrete`, `hazard_zone ENUM High/Medium/Low`, `flood_prone`, `storm_surge_prone`, `landslide_prone`, `coastal_zone` (BOOLEAN), `assessed_by FK`, soft-delete |
| 11 | `audit_logs` | `audit_id` | `user FK nullable`, `action ENUM Create/Update/Archive/Restore/Login`, `table_affected`, `record_id`, `ip_address`, `performed_at` (append-only, no update/delete endpoints) |
| 12 | `household_members` | `member_id` | `household FK`, `full_name`, `age`, `sex ENUM Male/Female`, `relationship`, `is_senior_citizen`, `is_pwd`, `is_pregnant`, `is_child` (BOOLEAN), soft-delete |
| 13 | `disasters` | `disaster_id` | `name`, `type ENUM Flood/Storm Surge/Landslide/Earthquake/Fire/Other`, `status ENUM Ongoing/Resolved`, `declared_at`, `resolved_at` |
| 14 | `evacuation_records` | `record_id` | `disaster FK`, `center FK`, `household FK`, `entry_status ENUM Checked-in/Departed`, `entered_at`, `has_water`, `has_electricity`, `has_medical`, `has_food` (BOOLEAN), `discharged_at` |
| 15 | `announcement_categories` | `announcement_category_id` | `announcement FK`, `category ENUM Advisory/Alert/Informational/Emergency` (multivalued child) |
| 16 | `user_addresses` | `address_id` | `user FK`, `street`, `sitio`, `barangay`, `municipality`, `province`, `address_type` (multivalued child) |

Seeded data:
- **Cambanac (upland)**: ~50 HH, 5 centers, high-risk landslide/ground shaking/typhoon, 4 NOAH maps.
- **Poblacion (coastal)**: ~70 HH, 7 centers, high-risk storm surge/liquefaction/tsunami, 4 NOAH maps.
- Enough to exercise all three priority levels (Cambanac: 12 High / 21 Medium / 17 Low; Poblacion: 22/23/25).

Migrations are Postgres-native but SQLite-compatible for sandbox. For Postgres, set env as above; the project auto-detects.

---

## CART Household Vulnerability Classification Engine

**Location:** `backend/households/cart_service.py` — isolated, testable module.

### 1. Feature Encoding (12 dimensions)

| # | Feature | Encoding |
|---|---|---|
| 0 | `has_senior_citizen` | 0/1 |
| 1 | `has_pwd` | 0/1 |
| 2 | `has_pregnant_member` | 0/1 |
| 3 | `has_child` | 0/1 |
| 4 | `has_solo_parent` | 0/1 |
| 5 | `house_material` | Concrete 0, Mixed 1, Light 2, Salvaged 3 |
| 6 | `roof_material` | Concrete 0, GI Sheet 1, Mixed 1, Cogon 2 |
| 7 | `hazard_zone` | Low 0, Medium 1, High 2 |
| 8 | `flood_prone` | 0/1 |
| 9 | `storm_surge_prone` | 0/1 |
| 10 | `landslide_prone` | 0/1 |
| 11 | `coastal_zone` | 0/1 |

Label: Low 0, Medium 1, High 2.

### 2. Threshold Logic (Documented, Deterministic)

`priority_score` (0–100) via weighted sum, then normalized:

```
vuln_count = sum(has_* flags)             # 0–5
vuln_score = min(vuln_count * 12, 40)     # cap 40
house_score = house_risk * 5              # 0–15
roof_score  = roof_risk * 5               # 0–10
zone_score  = hazard_zone * 15            # 0–30
exposure    = sum(flood, storm, slide, coastal) * 7  # 0–28
raw = vuln + house + roof + zone + exposure   # max 123
score = min(100, round(raw/123 * 100, 2))
mapping: score ≥60 → High, ≥30 → Medium, else Low
```

This mirrors a CART tree that splits first on `hazard_zone`, then `vuln_count`, then structural + exposure flags.

### 3. CART Model

- `scikit-learn` `DecisionTreeClassifier(criterion='gini', max_depth=6, min_samples_split=10, min_samples_leaf=5, class_weight='balanced', random_state=2026)` — true CART.
- Trained on **500–800 synthetic samples** generated from the threshold rules plus 5% label noise, so the tree learns the documented splits.
- Model is cached to `households/cart_model.pkl`.
- **Synchronous**: called on every `Household` create/update and `VulnerabilityIndicator` edit; dashboard reflects instantly.
- **Fallback**: if `sklearn` unavailable, the rule-based `score_to_label` is used (documented above), so the system remains functional.

### 4. Testing

`households/tests.py` covers 11 known I/O pairs (extreme high, minimal low, medium, coastal high, upland landslide, score math, thresholds, encoding). Run via `python manage.py test households`.

Explainability: `explain_tree()` exports text tree via `sklearn.tree.export_text` (see `compute_priority_score` comments and `FEATURES` list).

---

## API Overview

All endpoints under `/api/` (Django REST). Auth via `Authorization: Token <token>`. Public endpoints marked AllowAny.

| Domain | Endpoint | Method | Auth | Notes |
|---|---|---|---|---|
| **Auth** | `/api/auth/login/` | POST | public | |
| | `/api/auth/logout/` | POST | auth | |
| | `/api/auth/me/` | GET | auth | |
| | `/api/auth/me/update/` | PATCH | auth | contact/email |
| | `/api/auth/change-password/` | POST | auth | |
| | `/api/auth/password-reset/` | POST | public | mock SMS |
| | `/api/auth/users/` | GET/POST | auth+Secretary | RBAC |
| | `/api/auth/users/{id}/activate/` | POST | Secretary | |
| | `/api/auth/users/{id}/deactivate/` | POST | Secretary | |
| | `/api/auth/emergency-contacts/` | GET/POST | auth | |
| | `/api/core/barangays/` | GET/POST | auth | |
| | `/api/core/public-stats/` | GET | public | |
| **Households** | `/api/households/` | GET/POST | auth (scoped) | filtering: `?search=&priority=&purok=&barangay=` |
| | `/api/households/{id}/` | GET/PATCH/DELETE | auth (scoped) | soft-delete |
| | `/api/households/{id}/vulnerability/` | GET/PATCH | auth (BHW health-only) | triggers CART |
| | `/api/households/dashboard/` | GET | auth | totals, by_purok/barangay |
| | `/api/household-members/` | GET/POST | auth (scoped) | |
| **Evacuation** | `/api/evacuation-centers/` | GET/POST | auth | |
| | `/api/evacuation-centers/{id}/update-occupancy/` | POST | Kagawad/Secretary/Chair | |
| | `/api/public/evacuation-centers/` | GET | public | |
| | `/api/evacuation-records/` | GET/POST | auth | |
| **Announcements** | `/api/announcements/` | GET/POST | auth | categories via `category_list` |
| | `/api/public/announcements/` | GET | public | |
| | `/api/sms-notifications/` | GET/POST | Secretary stage | |
| | `/api/sms-notifications/{id}/approve/` | POST | Chair | sends via gateway |
| | `/api/sms-notifications/{id}/deny/` | POST | Chair | |
| | `/api/sms-logs/` | GET | auth | per-recipient |
| **Maps** | `/api/hazard-maps/` | GET/POST | auth | |
| | `/api/public/hazard-maps/` | GET | public | NOAH links |
| **Reports** | `/api/reports/demographic/` | GET | auth | |
| | `/api/reports/vulnerability/` | GET | auth | |
| | `/api/reports/evacuation-centers/` | GET | auth | |
| | `/api/reports/sms/` | GET | auth | |
| | `/api/reports/zone-checklist/` | GET | auth (BHW) | |
| | `/api/reports/compliance/` | GET | auth (MDRRMO) | municipal |

Audit logging: every Create/Update/Archive/Restore/Login writes to `audit_logs` via `core/utils.log_audit`. `AuditLog` is **append-only** (no update/delete API).

---

## Frontend — Role Dashboards (7 Trees)

Built with **Vue 3 + Vite + Tailwind**, fully responsive (tested at 375px, 768px, 1024px+), WCAG-aligned (contrast, focus outlines, keyboard navigable, semantics).

| View | Route | Who |
|---|---|---|
| **Public** | `/` | Unauthenticated — hero, stats, centers (public), announcements (public), NOAH maps, demo accounts |
| **Login** | `/login` | public |
| **Dashboard** | `/dashboard` | All auth — KPIs (High/Medium/Low), purok distribution, High-priority evacuation list, role-specific quick actions |
| **Households** | `/households`, `/households/:id` | Secretary (full), Kagawad (field), BHW (health-only purok), Resident (own), MDRRMO (read). CART on save. |
| **Evacuation Centers** | `/centers` | Secretary (create/archive), Kagawad (occupancy), Chair (oversight), MDRRMO (read), Resident/public read |
| **Announcements** | `/announcements` | Secretary/Chair (author), all auth (view), public (public only via `/public/announcements`) |
| **SMS** | `/sms` | Secretary (stage), Chair (approve/deny → gateway), MDRRMO (read). Dual-auth enforced. |
| **Hazard Maps** | `/maps` | Secretary (upload), all + public (view). Links to NOAH. |
| **Reports** | `/reports` | Secretary/Kagawad/Chair (demographic/vuln/center/sms), MDRRMO (compliance), BHW (zone checklist). Print-ready. |
| **Users** | `/users` | Secretary (create/activate/deactivate), all auth (view own). Self-update via profile. |
| **Public Maps alias** | `/maps` | also public (no auth) |

Navigation: `Navbar.vue` shows role-sensitive links; `router/index.js` guards by `meta.requiresAuth` and `meta.roles` (server is source of truth). `PriorityBadge.vue` color-codes High/Medium/Low.

**Build:**
```bash
cd frontend
npm install
npm run dev     # Vite dev, proxy /api → :8000
npm run build   # → dist/ (deploy to any static host; frontend expects API at /api)
```

---

## SMS Gateway Abstraction

`backend/announcements/sms_gateway.py`:

```python
class SmsGateway(ABC):
    def send(self, to: str, message: str) -> dict: ...
class MockSmsGateway(SmsGateway):   # 95% success, siren fallback if no number
class SemaphoreGateway(SmsGateway): # real provider stub — swap by setting SMS_GATEWAY_PROVIDER=semaphore
def get_gateway(): # reads settings.SMS_GATEWAY_PROVIDER
```

Business logic never touches the provider directly; swap providers without changing `views.py`.

---

## Data Privacy & Compliance

- No real PII; all resident names/phones/addresses are **Faker-style synthetic** (`seed.py`).
- Document where a real deployment would need a **Data Sharing Agreement** per **RA 10173** (Data Privacy Act).
- `is_archived` soft-delete only; audit trail is tamper-proof.
- Role-based queryset scoping ensures a Resident cannot `GET /api/households/` for another barangay/household; a BHW cannot mutate a purok outside `assigned_purok` — enforced server-side with 403s, not just hidden UI.

---

## Verification Checklist

- [x] Django apps `core/accounts/households/evacuation/announcements/maps_app/reports`, migrations applied, SQLite dev + Postgres-ready (UUID/B00LEAN/ENUM + indexes).
- [x] DRF API covering all 6 use cases with role-scoped permissions + queryset scoping.
- [x] CART service (`households/cart_service.py`) unit-tested (`test households` 11 pass), wired into household/vulnerability flows (synchronous, immediate dashboard).
- [x] SMS dual-authorization (stage → approve/deny → gateway → per-recipient `sms_logs` + `siren_fallback`) against mock gateway — verified via curl (12 High recipients → 9 delivered, 1 failed, 2 siren).
- [x] Vue frontend with 7 trees (public + 6 roles) — Secretary, MDRRMO, Chair, Kagawad/Tanod, BHW, Resident — each with scoped views; public center/map/announcement pages without login.
- [x] Seed data for Cambanac & Poblacion sufficient for all three priorities and every module.
- [x] Responsive Tailwind layout, WCAG focus/contrast, keyboard nav.
- [x] README with setup, tests, CART docs, RBAC, schema, API.

---

## Project Structure

```
safeme/
├── README.md
├── requirements.txt
├── .env.example
├── backend/
│   ├── manage.py
│   ├── safeme/settings.py      # SQLite default, PG via env
│   ├── safeme/urls.py
│   ├── core/                   # Barangay, Disaster, AuditLog, utils, seed command
│   ├── accounts/               # User (RBAC), UserAddress, EmergencyContact, auth views
│   ├── households/             # Household, Member, Vulnerability, CART service + tests
│   ├── evacuation/             # EvacuationCenter, EvacuationRecord
│   ├── announcements/          # Announcement, Category, SmsNotification, SmsLog, gateway
│   ├── maps_app/               # HazardMap
│   ├── reports/                # 6 report endpoints
│   └── db.sqlite3
└── frontend/
    ├── package.json
    ├── vite.config.js          # proxy /api, allowedHosts:true for preview
    ├── index.html
    └── src/
        ├── main.js, App.vue, assets/main.css
        ├── api/client.js
        ├── stores/auth.js
        ├── router/index.js     # guards
        ├── components/Navbar.vue, PriorityBadge.vue
        └── views/{Public,Login,Dashboard,Households,HouseholdDetail,Centers,Announcements,Sms,Maps,Reports,Users}.vue
```

---

## Production Notes

- Set `DJANGO_DEBUG=False`, strong `DJANGO_SECRET_KEY`, and `ALLOWED_HOSTS`.
- Use PostgreSQL (`USE_POSTGRES=true`).
- Serve `frontend/dist` via NGINX or `python -m http.server` & proxy `/api` to Django (or use `whitenoise`).
- For a real SMS provider, implement `SemaphoreGateway.send()` with `requests.post` to Semaphore/Twilio and set `SMS_GATEWAY_PROVIDER`.
- Siren hardware is out of scope — flagged rows in `sms_logs.siren_fallback` can be polled by a barangay siren service.
- Live GIS is intentionally out of scope; maps link to Project NOAH. To add GIS later, add a `GeoJSONField` or integrate Leaflet without breaking static links.

---

## License

Thesis prototype — synthetic data, educational use. Adapt freely for LGU deployment with a proper Data Privacy Agreement and ERB review.

