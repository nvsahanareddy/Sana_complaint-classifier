# Smart Complaint Assistant

A full-stack civic grievance reporting, classification, duplicate detection, and work-assignment platform built with **FastAPI**, **SQLite**, **Sentence-Transformers** (`all-MiniLM-L6-v2`), **FAISS**, and a **vanilla HTML/CSS/JavaScript** frontend.

Citizens can submit text complaints or geo-tagged map reports; the backend classifies issues into 8 municipal categories, finds similar past resolutions and nearby duplicate reports using vector search, and automatically assigns work to the least-busy technician in the corresponding department (queuing overflow items as `Pending` until a worker frees up).

---

## Key Features

- **Automated Complaint Classification**: Predicts one of 8 civic categories (with confidence scores and top-3 probabilities) using L2-normalized 384-dimensional `all-MiniLM-L6-v2` embeddings and a scikit-learn `LogisticRegression` classifier (`backend/models/classifier.joblib`).
- **Similar Resolution & Text Duplicate Detection**: Searches a static FAISS `IndexFlatIP` index built from historical complaints (`backend/data/complaints.csv`) to surface resolved precedents, median resolution time (`typical_days`), and possible duplicates (cosine similarity ≥ `0.85`).
- **Interactive Neighbourhood Map & Spatial Deduplication**: Leaflet + OpenStreetMap interface (`civic.html`) backed by an in-memory FAISS `IndexIDMap` (`LiveIndex`) rebuilt from report embeddings stored in SQLite. Detects open nearby duplicates within **250 m** (Haversine distance) with cosine similarity ≥ **0.75**, and generates an authority email draft.
- **Crowd Verification Checks**: Neighbours can submit `still_there` or `looks_fixed` checks (one check per user per report, updatable). Checks are advisory by default; setting `AUTO_VERIFY=true` enables automatic close/reopen when reports are in `fix_to_verify`.
- **Automatic Worker Assignment & Pending Queue**: Seeds 4 workers per category (32 total). Each worker holds up to `WORKER_CAPACITY` (default `3`) active jobs across complaints and map reports combined. Overflow work is marked `Pending` / `pending` and automatically assigned oldest-first whenever a job is resolved, rejected, or closed.
- **Role-Based Dashboards**: Separate views for **Citizens**, **Technicians**, and **Administrators**, including per-category dashboards, technician workload/history pages, user management, and in-app notifications.
- **Self-Diagnostics**: Includes both a CLI checker (`backend/app/check_backend.py`) and a browser diagnostic page (`/Diagnose.html`), plus a 28-check end-to-end test suite (`backend/test_all_features.py`).

---

## Architecture

```text
Browser (Vanilla HTML/CSS/JS + Leaflet)
   │  REST API + Bearer token (per-tab sessionStorage)
   ▼
FastAPI Backend (backend/app/main.py + reports.py)
   ├── auth.py       ── PBKDF2-SHA256 passwords & SQLite sessions (7-day TTL)
   ├── assign.py     ── Fixed department map, worker loads, Pending queue
   ├── db.py         ── SQLite schema & idempotent column migrations (app.db)
   └── engine.py     ── ComplaintEngine (LRU embedding cache, warmup, locks)
         ├── SentenceTransformer ("all-MiniLM-L6-v2", 384-D)
         ├── LogisticRegression  (backend/models/classifier.joblib)
         ├── Static FAISS Index  (backend/models/complaints.faiss)
         └── Live FAISS IndexIDMap (rebuilt from reports.embedding BLOBs)
```

---

## Project Structure

```text
Sana_complaint-classifier/
├── start_backend.bat              # Windows launcher (offline HF flags + uvicorn)
├── backend/
│   ├── requirements.txt           # Python dependencies
│   ├── .env.example               # Environment variable template (see Config notes)
│   ├── seed_demo.py               # Seeds 12 demo Bengaluru map reports + 2 demo users
│   ├── reset_technicians.py       # Interactive CLI to rename workers & reset logins
│   ├── test_all_features.py       # 28-test end-to-end FastAPI TestClient suite
│   ├── app/
│   │   ├── main.py                # FastAPI app, lifespan, auth, complaints, admin, static mount
│   │   ├── reports.py             # Map reports router, LiveIndex, Haversine dedup, checks
│   │   ├── engine.py              # ML engine: embeddings cache, classify, similar, recommend
│   │   ├── assign.py              # Category→department map, worker seeding, load & queue logic
│   │   ├── auth.py                # Password hashing, sessions, RBAC dependencies
│   │   ├── db.py                  # SQLite schema, context manager, safe migrations
│   │   ├── config.py              # Paths, model name, thresholds, CORS settings
│   │   └── check_backend.py       # CLI diagnostic script
│   ├── ml/
│   │   ├── generate_data.py       # Generates synthetic 640-row dataset
│   │   ├── train_classifier.py    # Evaluates TF-IDF vs MiniLM + saves classifier.joblib
│   │   ├── build_index.py         # Builds complaints.faiss & embeddings.npy
│   │   └── seed_demo.py           # Forwarding wrapper for backend/seed_demo.py
│   ├── data/
│   │   ├── complaints.csv         # 640 synthetic civic complaints (committed)
│   │   └── app.db                 # SQLite database (auto-created on first run, gitignored)
│   └── models/
│       ├── classifier.joblib      # Trained LogisticRegression model (committed)
│       ├── complaints.faiss       # FAISS IndexFlatIP (must be built locally, gitignored)
│       └── embeddings.npy         # Saved embeddings array (must be built locally, gitignored)
└── frontend/
    ├── index.html / login.js      # Login & Registration (Citizen or Technician)
    ├── civic.html / civic.js      # Interactive neighbourhood map & report workflow
    ├── dashboard.html / dashboard.js  # Citizen complaint form, history & notifications
    ├── admin.html / admin.js      # Admin overview, stats, pending queue & tables
    ├── category.html / category.js    # Per-category workers, queue & work dashboard
    ├── technicians.html / technicians.js  # Directory of all technicians
    ├── technician.html / technician.js    # Single technician workbench & history
    ├── users.html / users.js      # Registered accounts list & role filter
    ├── Diagnose.html              # Browser-based backend & session diagnostic tool
    ├── api.js                     # Shared fetch wrapper & sessionStorage auth helper
    ├── admin-common.js            # Shared staff/admin guards & table helpers
    ├── js/ui.js                   # Theme toggle, stat animations, modal & menu UX
    ├── css/                       # Modular stylesheets (tokens, base, components, dashboard, map, auth)
    └── assets/                    # Icons and images
```

---

## Quick Start

### Prerequisites
- Python **3.10+** (recommended)
- Internet access **once** on first setup to download `sentence-transformers/all-MiniLM-L6-v2` from Hugging Face (and to load Leaflet/Google Fonts/OpenStreetMap tiles in the browser).

### 1. Create a Virtual Environment & Install Dependencies

From the project root (`Sana_complaint-classifier/`):

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Build the Required FAISS Index

`backend/data/complaints.csv` and `backend/models/classifier.joblib` are already included in the repository, but `backend/models/complaints.faiss` and `backend/models/embeddings.npy` are gitignored and **must be generated locally** before the ML engine can start.

From `backend/`:
```bash
# Required before first run (builds complaints.faiss and embeddings.npy)
python -m ml.build_index
```

To regenerate the dataset and retrain the classifier from scratch:
```bash
python -m ml.generate_data
python -m ml.train_classifier
python -m ml.build_index
```

> **Note:** Always run `python -m ml.build_index` after modifying or regenerating `complaints.csv`. At startup, `ComplaintEngine` verifies `index.ntotal == len(df)` and refuses to load a mismatched index. If the index is missing, the server still starts in degraded mode (auth/admin pages work, but ML endpoints return HTTP `503`).

### 3. (Optional) Seed Demo Map Reports

From `backend/`, **before** starting the server:
```bash
python seed_demo.py
```
*(Alternatively: `python -m ml.seed_demo`)*

This script is idempotent and adds 12 sample Bengaluru reports with precomputed embeddings and sample neighbour checks, plus two citizen accounts:
- `demo.reporter@example.com` / `demo-pass-123`
- `demo.neighbour@example.com` / `demo-pass-123`

### 4. Start the Server

- **Windows shortcut** (from project root; requires `backend\.venv`):
  ```cmd
  start_backend.bat
  ```
  Automatically sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` if the MiniLM model is already cached locally.

- **Manual start** (from `backend/`):
  ```bash
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir app
  ```

- **Manual start** (from project root):
  ```bash
  uvicorn app.main:app --reload --app-dir backend
  ```

Open **http://127.0.0.1:8000** (redirects to `/civic.html`, which redirects unauthenticated users to `/index.html`). Interactive OpenAPI docs are available at **http://127.0.0.1:8000/docs**.

---

## Default Accounts & Roles

| Role | Default Credentials | Created By | Notes |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@example.com` / `ChangeMe123!` | `seed_admin()` on first server start | Override with `ADMIN_EMAIL` and `ADMIN_PASSWORD` env vars (only used when no admin exists in `users`). |
| **Citizen (Demo)** | `demo.reporter@example.com` / `demo-pass-123` | `python seed_demo.py` | Optional; also creates `demo.neighbour@example.com`. |
| **Technician** | Self-register on `/index.html` or use `reset_technicians.py` | User registration / CLI | Capped at **4 workers per category** (`MAX_WORKERS_PER_CATEGORY = 4`). |

> **Important:** The login page's click-to-fill demo helper in `frontend/index.html` references `admin@gmail.com` and `technision@gmail.com` (`demo-pass-123`), which are **not** automatically seeded by `main.py` or `seed_demo.py`. Use `admin@example.com` / `ChangeMe123!` for the default admin account, or create matching accounts via registration / `reset_technicians.py`.

---

## Frontend Pages

All pages are served from the same FastAPI server on port `8000` (and also support Live Server on another port via fallback `http://127.0.0.1:8000`). Sessions are stored per tab in `sessionStorage` so you can sign in with different roles in separate tabs simultaneously.

| URL Path | Role | Description |
| :--- | :--- | :--- |
| `/` | Public | Redirects to `/civic.html` |
| `/index.html` | Public | Login & Registration (Citizen or Field Technician) |
| `/civic.html` | Authenticated | Interactive Leaflet map (7 Indian cities), pin reporting, AI preview, duplicate scan, neighbour checks |
| `/dashboard.html` | Citizen | Submit text complaints, view similar resolved cases, track own complaints/reports, notifications (polls every 30 s) |
| `/admin.html` | Admin | Overview KPIs, 8 category cards, pending queue, searchable complaints & map reports management |
| `/category.html?cat=<name>` | Admin | Workers, live loads, pending queue, and all items for one category |
| `/technicians.html` | Admin | Searchable list of all technicians with open jobs, completed count, and availability |
| `/technician.html` | Technician / Admin | Technician workbench: assigned complaints/reports and latest 30 completed items (`?id=<worker_id>` for admins) |
| `/users.html` | Admin | Registered user accounts with search and role filter |
| `/Diagnose.html` | Public | Browser-side backend, database, ML engine, and session check with copyable report |

---

## Configuration (Environment Variables)

> **Note:** The backend reads environment variables directly via `os.environ` and **does not auto-load a `.env` file** (`python-dotenv` is not installed). Export variables in your shell before launching `uvicorn`.

| Variable | Default | Used In | Description |
| :--- | :--- | :--- | :--- |
| `ADMIN_EMAIL` | `admin@example.com` | `app/main.py` | Initial admin email created if no admin account exists |
| `ADMIN_PASSWORD` | `ChangeMe123!` | `app/main.py` | Initial admin password created if no admin account exists |
| `WORKER_CAPACITY` | `3` | `app/assign.py` | Max concurrent open jobs (complaints + reports) per worker |
| `VERIFY_THRESHOLD` | `2` | `app/reports.py` | `looks_fixed` votes needed to auto-close when `AUTO_VERIFY=true` |
| `AUTO_VERIFY` | `false` | `app/reports.py` | Allow neighbour checks to auto-close/reopen `fix_to_verify` reports |
| `ALLOW_SELF_VERIFY` | `false` | `app/reports.py` | Allow a report's creator's own check to count toward `VERIFY_THRESHOLD` |
| `AUTHORITY_EMAIL` | `""` | `app/reports.py` | Recipient address for generated `mailto:` email drafts |
| `ALLOW_ALL_ORIGINS` | `true` | `app/config.py` | When `true`, sets CORS `allow_origins=["*"]` |
| `CORS_ORIGINS` | `localhost/127.0.0.1` ports `8000, 5500, 5503` | `app/config.py` | Allowed origins when `ALLOW_ALL_ORIGINS=false` |
| `DB_JOURNAL_MODE` | `DELETE` | `app/db.py` | SQLite journal mode (`DELETE` or `WAL`; `DELETE` avoids OneDrive sync locks) |
| `HF_HUB_OFFLINE` | unset | `start_backend.bat` | Set to `1` to skip Hugging Face network calls when cached |
| `TRANSFORMERS_OFFLINE` | unset | `start_backend.bat` | Set to `1` to run `transformers` offline when cached |
| `HF_HOME` | `~/.cache/huggingface` | `app/check_backend.py` | Custom Hugging Face cache directory |

---

## Machine Learning Details

### Dataset (`backend/data/complaints.csv`)
Generated by `backend/ml/generate_data.py` (`seed=42`):
- **640 synthetic complaints** (80 per class across 8 categories, **631 unique texts**).
- **10 Bengaluru wards**: BTM Layout, HSR Layout, Indiranagar, Jayanagar, Koramangala, Malleshwaram, Marathahalli, Rajajinagar, Whitefield, Yelahanka.
- **Statuses**: 457 `Resolved` (~71.4%), 183 `Pending` (~28.6%).
- Each category uses **5–6 sentence templates** combined with random prefixes, ward names, and suffixes; resolutions are sampled randomly from 3 templates per category, and `resolution_days` is uniformly sampled from `1` to `14`.

### Categories & Departments
| Category | Department (`assign.py`) | Seeded Workers |
| :--- | :--- | :--- |
| Roads and Potholes | Public Works Department | 4 |
| Garbage and Sanitation | Solid Waste Management | 4 |
| Street Lights | Electricity and Street Lighting Department | 4 |
| Water Supply | Water Supply and Sewerage Board | 4 |
| Drainage and Sewage | Drainage and Sewerage Division | 4 |
| Noise and Pollution | Pollution Control Board | 4 |
| Public Transport | Transport Department | 4 |
| Encroachment and Illegal Construction | Town Planning Department | 4 |

### Model Training (`backend/ml/train_classifier.py`)
1. Performs an 80/20 stratified train/test split (`random_state=42`).
2. Benchmarks **TF-IDF (1–2 grams, sublinear TF) + Logistic Regression** against **MiniLM embeddings (`all-MiniLM-L6-v2`, normalized) + Logistic Regression**, printing classification reports and Macro-F1.
3. Refits the embedding-based `LogisticRegression(max_iter=1000)` on all 640 rows and writes `backend/models/classifier.joblib`.

### Vector Search Thresholds
- **Text complaints (`engine.py` / `config.py`)**: Searches top `min(len(rows), 200)` static vectors, filters by predicted category and `Resolved` status (falling back to unresolved if `< k`). Flags `possible_duplicate` when similarity ≥ `0.85`.
- **Map reports (`reports.py`)**: Searches top `25` vectors in `LiveIndex` with similarity ≥ `0.75`, loads non-closed matches from SQLite, and keeps those within `250 m` (Haversine distance).
- **Caching**: `ComplaintEngine` keeps an in-memory thread-safe LRU cache of 512 text embeddings and warms up the model during server startup.

---

## Database Schema (`backend/data/app.db`)

| Table | Purpose |
| :--- | :--- |
| `users` | Accounts (`id`, `name`, `email` unique, `password_hash`, `role` in `user`/`admin`/`technician`/`technision`, `created_at`) |
| `sessions` | Active Bearer tokens (`token` PK, `user_id` FK, `created_at`; 7-day TTL, pruned on auth) |
| `workers` | Municipal workers (`id`, `name`, `category`, `active`, `user_id` FK, `email`) |
| `complaints` | Text complaints (`id`, `user_id`, `text`, `ward`, `category`, `confidence`, `department`, `status`, `worker_id`, `created_at`) |
| `notifications` | User alerts (`id`, `user_id`, `complaint_id`, `title`, `message`, `is_read`, `created_at`) |
| `reports` | Geo-tagged map reports (`id`, `user_id`, `title`, `text`, `category`, `confidence`, `department`, `city`, `area`, `lat`, `lng`, `status`, `worker_id`, `embedding` BLOB, `created_at`, `updated_at`) |
| `checks` | Neighbour verification votes (`id`, `report_id`, `user_id`, `kind`, `note`, `created_at`; `UNIQUE(report_id, user_id)`) |

---

## API Reference

All protected routes require `Authorization: Bearer <token>`.

### Health & ML Utilities
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Server, ML engine status, DB connectivity & row counts |
| `POST` | `/api/classify` | Admin | Predict category & top-3 probabilities (`{text, k}`) |
| `POST` | `/api/similar` | Admin | Top-K similar historical complaints from static FAISS index |
| `POST` | `/api/analyze` | Admin | Combined classification, similar resolutions & duplicate flag |

### Authentication & Profile
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register `user` or `technician` (requires valid `category`; max 4/category) |
| `POST` | `/api/auth/login` | Public | Verify password and issue 7-day session token |
| `POST` | `/api/auth/logout` | Auth | Delete current session token |
| `GET` | `/api/me` | Auth | Current user profile, `is_admin`, `is_technician`, `worker_id` |

### Citizen Complaints & Notifications
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/complaints` | Auth | Classify, match past cases, save, auto-assign & notify (`{text, ward}`) |
| `GET` | `/api/complaints` | Auth | List the current user's complaints |
| `GET` | `/api/notifications` | Auth | Latest 50 notifications + unread count |
| `POST` | `/api/notifications/read-all` | Auth | Mark all user notifications as read |
| `POST` | `/api/notifications/{id}/read` | Auth | Mark a single notification as read |

### Map Reports & Neighbour Checks
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/reports` | Auth | Latest 500 map reports + summary stats |
| `GET` | `/api/reports/mine` | Auth | Reports filed by the current user |
| `POST` | `/api/reports/preview` | Auth | Classify, find nearby open duplicates (250 m), past cases & email draft |
| `POST` | `/api/reports` | Auth | Create report, store embedding, auto-assign & add to `LiveIndex` |
| `GET` | `/api/reports/{id}` | Auth | Report details, latest 20 checks, past cases & `typical_days` |
| `POST` | `/api/reports/{id}/checks` | Auth | Upsert `still_there` or `looks_fixed` vote (auto-verifies only if `AUTO_VERIFY=true`) |
| `POST` | `/api/reports/{id}/status` | Admin / Assigned Tech | Set `open`, `in_progress`, `fix_to_verify`, or `closed`; triggers queue fill & notification |

### Staff & Admin Management
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/technician/worker` | Technician | Signed-in technician's active jobs & latest 30 completed items |
| `POST` | `/api/technician/complaints/{id}/status` | Assigned Tech | Update assigned complaint (`In Progress`, `Resolved`, `Rejected`) |
| `GET` | `/api/admin/complaints` | Admin | All complaints with citizen info, ML metadata & assigned worker |
| `POST` | `/api/admin/complaints/{id}/status` | Admin | Update any complaint (`In Progress`, `Resolved`, `Rejected`) |
| `POST` | `/api/admin/complaints/{id}/department` | Admin | Override a complaint's assigned department |
| `GET` | `/api/admin/reports` | Admin | All map reports with reporter info, worker & vote counts |
| `GET` | `/api/admin/users` | Admin | All registered users |
| `GET` | `/api/admin/stats` | Admin | Totals & breakdowns by status/category |
| `GET` | `/api/admin/categories` | Admin | Per-category summary cards (workers, active load, capacity, pending) |
| `GET` | `/api/admin/category?name=` | Admin | Detailed view of one category (workers, pending queue, complaints, reports) |
| `GET` | `/api/admin/workers` | Admin | All technicians with current load and completed count |
| `GET` | `/api/admin/worker?id=` | Admin | Single technician dashboard |

---

## Testing & Diagnostics

From the `backend/` folder (with virtual environment activated):

```bash
# Run the 28-check end-to-end test suite (uses FastAPI TestClient)
python test_all_features.py

# Check installed libraries, model/index files, SQLite lock/mode, port 8000 & HF cache
python -m app.check_backend

# Interactively rename technicians and create/reset technician login credentials
python reset_technicians.py
```

> **Note:** `test_all_features.py` runs against the real `backend/data/app.db` (creating temporary records and deleting them at the end of the run). `reset_technicians.py` automatically creates `backend/data/app.db.backup` before making changes.

---

## Known Limitations & Implementation Notes

- **Synthetic dataset inflation**: Because `complaints.csv` is built from only 5–6 templates per class, random train/test splitting places near-identical templates in both splits, inflating reported F1 scores. Replace `complaints.csv` with real, deduplicated data (preserving the same 8 columns) and rebuild the model and index for production evaluation.
- **Department name discrepancy**: `complaints.csv` / `generate_data.py` use older department names for 4 categories (`Water Supply Board`, `Electricity Department`, `Sewerage Board`, `Transport Corporation`), while `assign.py` uses updated names (`Water Supply and Sewerage Board`, `Electricity and Street Lighting Department`, `Drainage and Sewerage Division`, `Transport Department`). Because `POST /api/reports/preview` calls `engine.department_for()` (CSV mode) whereas report/complaint creation calls `assign.department_for()`, the preview can display a different department name than what is saved.
- **Pre-filter vector caps**: `engine.similar()` retrieves the top 200 vectors before filtering by category/resolved status, and `find_nearby_similar()` retrieves the top 25 vectors before filtering out closed or distant reports (> 250 m). Closed reports remain in `LiveIndex` and are filtered in SQL.
- **`.env` file not auto-loaded**: Export environment variables in your shell rather than relying on a `.env` file. Note that `.env.example` lists `ADMIN_EMAILS` (unused by code) and omits `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `AUTO_VERIFY`, `WORKER_CAPACITY`, and `DB_JOURNAL_MODE`.
- **Permissive default CORS**: `ALLOW_ALL_ORIGINS` defaults to `true`, configuring `allow_origins=["*"]` with `allow_credentials=True`. Set `ALLOW_ALL_ORIGINS=false` and configure `CORS_ORIGINS` for production deployments.
- **Open technician signup**: Anyone can self-register as a `technician` on `/api/auth/register` until a category reaches 4 workers, gaining access to citizen emails on assigned jobs.
- **Legacy role string**: The typo `'technision'` is accepted alongside `'technician'` in the SQLite `CHECK` constraint and auth/frontend checks for backward compatibility with older databases.
- **Offline ML training scripts**: Unlike `engine.py`, `ml/train_classifier.py` and `ml/build_index.py` do not attempt `local_files_only=True` fallback before contacting Hugging Face.
- **Citizen response consistency**: `USER_COLS` omits `category` and `department` from the saved `complaint` object, though `POST /api/complaints` returns them at the top level of the JSON payload (and `POST /api/reports/preview` returns `category`, `department`, and `draft` to any authenticated user).
- **No rate limiting & default password**: Auth endpoints are not rate-limited; always override `ADMIN_PASSWORD` outside local development.
