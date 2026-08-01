# Smart Expense Tracker API

A production-quality REST API for tracking personal expenses, built with
**FastAPI**, **Pydantic v2**, and a local **JSON file** storage backend.

No database, no external services — just a clean, layered backend you can
run in seconds and reason about in minutes.

---

## Features

- **Create** an expense (`POST /expenses`)
- **List** all expenses, with optional category filtering (`GET /expenses`)
- **Sum** the total of all expenses, or a single category's subtotal
  (`GET /expenses/total`)
- **Delete** an expense by ID (`DELETE /expenses/{id}`)
- Thorough input validation (title length, positive finite amounts,
  normalized categories, real calendar dates)
- Centralized, consistent error handling (`{"detail": "..."}` for every
  error, no leaked stack traces)
- Atomic JSON persistence — a crash mid-write can never corrupt
  `expenses.json`
- Structured logging (no `print()` statements anywhere)
- Auto-generated, fully annotated OpenAPI/Swagger docs
- A deterministic, isolated pytest suite covering happy paths, validation
  errors, persistence, and edge cases

---

## Architecture

The application follows a strict layered architecture. Business logic
never lives inside route handlers — it lives in the service layer, which
is the only thing routes are allowed to call.

```
Client
  │
  ▼
FastAPI Routes        (src/routes.py)      — HTTP I/O only
  │
  ▼
Business Logic        (src/services.py)    — rules, filtering, totals
  │
  ▼
Storage Layer          (src/storage.py)    — atomic JSON read/write
  │
  ▼
expenses.json
```

Supporting modules:

| Module                  | Responsibility                                             |
|--------------------------|-------------------------------------------------------------|
| `src/main.py`            | App wiring, startup, centralized exception handlers          |
| `src/config.py`          | Centralized, environment-overridable settings                |
| `src/models.py`          | Internal domain model (`Expense`)                             |
| `src/schemas.py`         | Public API request/response models + all validation           |
| `src/exceptions.py`      | Domain exception hierarchy (framework-agnostic)                |
| `src/logging_config.py`  | One-time logging setup, no `print()` anywhere                  |
| `src/utils.py`           | Small shared helpers (domain ↔ API model conversion)          |

Two model layers are kept deliberately separate: `models.Expense` is the
storage-layer source of truth, while `schemas.py` defines the public HTTP
contract. This lets either evolve independently without breaking clients
or on-disk data.

---

## Folder Structure

```
expense-tracker/
├── README.md
├── AI_NOTES.md
├── requirements.txt
├── .gitignore
├── expenses.json
├── src/
│   ├── main.py
│   ├── config.py
│   ├── models.py
│   ├── schemas.py
│   ├── routes.py
│   ├── services.py
│   ├── storage.py
│   ├── utils.py
│   ├── exceptions.py
│   └── logging_config.py
└── tests/
    ├── conftest.py
    ├── test_create.py
    ├── test_get.py
    ├── test_filter.py
    ├── test_total.py
    └── test_delete.py
```

---

## Installation

Requires **Python 3.12+**.

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
```

## Running the application

```bash
uvicorn src.main:app --reload
```

The API is now available at `http://127.0.0.1:8000`.

- Interactive Swagger docs: `http://127.0.0.1:8000/docs`
- ReDoc docs: `http://127.0.0.1:8000/redoc`
- Raw OpenAPI schema: `http://127.0.0.1:8000/openapi.json`

## Running the tests

```bash
pytest
```

Every test uses its own isolated, temporary JSON file (via a
`storage`/`client` fixture in `tests/conftest.py`), so the suite is fully
deterministic and never touches the real `expenses.json` used by a
running instance. Run with `pytest -v` for per-test output, or
`pytest --tb=short` for concise failure traces.

---

## API Endpoints

### `POST /expenses` — Create an expense

**Request**

```json
{
  "title": "Groceries",
  "amount": 1200,
  "category": "food",
  "date": "2026-08-01"
}
```

**Response — `201 Created`**

```json
{
  "id": 1,
  "title": "Groceries",
  "amount": 1200,
  "category": "Food",
  "date": "2026-08-01"
}
```

Note the category is normalized (`"food"` → `"Food"`).

**Response — `422 Unprocessable Entity`** (e.g. negative amount)

```json
{
  "detail": "Validation error on field 'amount': Value error, Amount must be greater than zero."
}
```

---

### `GET /expenses` — List expenses

```
GET /expenses
GET /expenses?category=Food
```

**Response — `200 OK`**

```json
[
  {
    "id": 1,
    "title": "Groceries",
    "amount": 1200,
    "category": "Food",
    "date": "2026-08-01"
  }
]
```

Category filtering is case-insensitive (`?category=food` and
`?category=FOOD` both match records stored as `"Food"`).

---

### `GET /expenses/total` — Overall or category total

```
GET /expenses/total
```

```json
{ "total": 2250 }
```

```
GET /expenses/total?category=Food
```

```json
{ "category": "Food", "total": 900 }
```

The `category` field is present only when a filter was applied.

---

### `DELETE /expenses/{id}` — Delete an expense

```
DELETE /expenses/3
```

**Response — `200 OK`**

```json
{ "message": "Expense with id 3 was deleted successfully." }
```

**Response — `404 Not Found`**

```json
{ "detail": "Expense not found." }
```

---

## Error Responses

Every error, regardless of cause, is returned in the same shape:

```json
{ "detail": "A human-readable explanation." }
```

| Status | Meaning                                                    |
|--------|-------------------------------------------------------------|
| `400`  | A recognized domain error not covered by a more specific code |
| `404`  | Requested expense ID does not exist                         |
| `422`  | Request payload failed validation                           |
| `500`  | Storage is corrupted, or an unexpected server error occurred |

Stack traces are never exposed to clients; unexpected exceptions are
caught by a catch-all handler and logged server-side at `CRITICAL` level.

---

## Swagger / OpenAPI

Every endpoint is documented with a summary, description, tags, response
model, explicit status codes, and example payloads. Visit `/docs` for an
interactive UI where you can execute requests directly against a running
instance.

---

## Assumptions & Design Decisions

- **Single JSON array file**, not one-file-per-record — simplest possible
  storage model that still satisfies atomic-write and corruption-recovery
  requirements at this scale.
- **IDs are never reused.** The next ID is `max(existing IDs) + 1`, not
  `len(records) + 1`, so deleting record `#2` and creating a new one does
  not silently reassign `#2`.
- **Category normalization** uses `str.title()` (e.g. `"grocery store"` →
  `"Grocery Store"`). This is a deliberate, simple normalization rule —
  good enough for a small personal tracker, though it will title-case
  every word, including ones a stricter system might not (e.g. `"of"`,
  `"the"`).
- **Category filtering is case-insensitive** and compares against the
  already-normalized stored value.
- **Amount is rounded to 2 decimal places** on write, matching standard
  currency precision.
- **A single overall `TotalResponse` schema** (with an optional
  `category` field, excluded when `None`) is used for both the "all
  expenses" and "category" total endpoints, rather than two separate
  response models joined by a `Union`. This avoids ambiguity in how a
  Union response model gets validated/serialized and keeps the contract
  simple and predictable.
- **A process-wide threading lock** guards every read-modify-write
  storage operation, since FastAPI can execute synchronous path
  operations in a thread pool.

## Future Improvements

- Pagination (`limit`/`offset` or cursor-based) for `GET /expenses` once
  datasets grow large.
- Update/edit endpoint (`PATCH /expenses/{id}`), intentionally out of
  scope for this assignment.
- Swap the JSON file for a real database (e.g. PostgreSQL via SQLAlchemy)
  behind the exact same `storage.py` interface — the service and route
  layers would not need to change.
- Structured request IDs / correlation IDs in logs for easier tracing in
  a multi-instance deployment.
- Rate limiting and authentication if this were ever exposed beyond a
  trusted, single-user context.

## Recommended Git Commit History

If turning this into a real Git history, the following sequence keeps
each commit focused and reviewable:

1. `chore: initialize project skeleton and .gitignore`
2. `feat: configure FastAPI app metadata and settings`
3. `feat: add domain model and API request/response schemas`
4. `feat: implement atomic JSON storage layer`
5. `feat: implement expense service layer (business logic)`
6. `feat: add CRUD routes for expenses`
7. `feat: add comprehensive input validation`
8. `feat: add centralized exception handling and logging`
9. `test: add pytest suite for create, get, filter, total, delete`
10. `docs: write README and AI_NOTES`
11. `refactor: final cleanup and consistency pass`

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `ModuleNotFoundError: No module named 'src'` | Run commands from the `expense-tracker/` root, not from inside `src/`. |
| `pip install` fails on a pinned version | Ensure you're on Python 3.12+; older interpreters may not have wheels for the pinned versions in `requirements.txt`. |
| `500` responses from every endpoint | `expenses.json` is likely corrupted (invalid JSON or not a JSON array). Inspect it, fix or delete it — a fresh empty file (`[]`) will be treated as no data. |
| Tests fail with file-permission errors | Ensure the process has write access to pytest's `tmp_path` (this is virtually always the case; it indicates an unusual sandboxed environment). |
| Swagger shows fields you didn't expect | The response models are the source of truth — check `src/schemas.py`; `category` on `/expenses/total` is only present when a filter was used. |
