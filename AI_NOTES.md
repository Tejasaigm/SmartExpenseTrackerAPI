# AI Notes

This document is an honest account of how AI assistance was used to build
this project, what was reviewed and changed, and why. It intentionally
avoids generic boilerplate ("AI wrote some code and it was reviewed") in
favor of concrete specifics.

## What the AI generated

All source files under `src/` and `tests/`, plus `README.md`,
`requirements.txt`, and `.gitignore`, were AI-generated as a first draft
based on the assignment brief. Every file was generated as a complete,
working module rather than a stub — the brief explicitly required no
placeholders or `TODO`s, and the draft honored that from the start.

## What was reviewed and changed after the first draft

The first draft was reviewed line-by-line against the assignment's
mandatory requirements checklist. Three concrete issues were found and
fixed:

1. **Union response model for `/expenses/total`.** The first draft
   modeled the "overall total" and "category total" responses as two
   separate Pydantic models (`TotalResponse`, `CategoryTotalResponse`)
   joined with a `Union` type hint on the route's `response_model`.
   On review, this was flagged as a latent correctness risk: FastAPI/
   Pydantic resolve `Union` response models by attempting each member in
   order, and because `CategoryTotalResponse` is structurally a superset
   of `TotalResponse` (it has all of `TotalResponse`'s fields plus one
   more), there was a real risk of the `category` field silently getting
   dropped depending on how Pydantic's union validation picked a match.
   **Fix:** collapsed both into a single `TotalResponse` model with an
   `Optional[str] category` field, and used `response_model_exclude_none`
   on the route so the field disappears from the JSON body entirely when
   no category filter was applied. This removes the ambiguity outright
   rather than relying on subtle union-resolution behavior.

2. **Redundant try/except in the delete route.** The first draft's
   `delete_expense` route wrapped `service.delete_expense(...)` in a
   `try/except ExpenseNotFoundError` block that did nothing but
   re-raise the same exception — dead code left over from an earlier
   version where the route translated the exception into an
   `HTTPException` manually. Once centralized exception handlers were
   added to `main.py`, that manual translation became unnecessary, but
   the leftover `try/except` wasn't cleaned up in the same pass.
   **Fix:** removed the try/except; the domain exception now propagates
   naturally to the handler registered in `main.py`. This also let a
   now-unused `ExpenseNotFoundError` import be removed from `routes.py`.

3. **Duplicate service-factory function.** `services.py` originally
   defined a module-level `get_expense_service(storage)` factory that
   was never actually called anywhere — `routes.py` independently
   defines its own `get_expense_service` as a proper FastAPI dependency
   (`Depends(get_storage)`). Having two functions with the same name and
   overlapping purpose in different modules is confusing and violates
   DRY. **Fix:** removed the unused one from `services.py`, keeping
   the FastAPI-aware version as the single source of truth in
   `routes.py`.

## Validation logic worth calling out

- `amount` rejects `NaN` and `Infinity` explicitly via `math.isnan` /
  `math.isinf` in a custom validator, because Python's `float` — and by
  extension Pydantic's default float coercion — happily accepts both,
  and the assignment explicitly required rejecting them. A raw
  `gt=0` constraint alone would **not** catch `NaN` (since `NaN > 0` is
  `False` in Python, so it actually would be caught) — but it would
  **not** catch `Infinity` (since `Infinity > 0` is `True`). Testing this
  directly (`test_nan_amount_returns_422`) required sending a raw JSON
  body containing a literal `NaN` token, since a JSON-serializable
  Python payload can't normally produce that value client-side; standard
  library `json.loads` accepts `NaN`/`Infinity` as a non-standard
  extension, which is what makes the test possible at all.
- Impossible calendar dates (e.g. `2026-02-30`) are rejected by
  Pydantic's own `date` type coercion before any custom validator runs —
  no extra code was needed for that specific case, but a test
  (`test_impossible_date_returns_422`) was still written to pin down
  that behavior rather than assume it.
- Category normalization uses `str.title()`. This was a deliberate,
  simple choice for a personal expense tracker; it was **not** upgraded
  to a smarter title-casing algorithm (e.g. one that respects
  articles/prepositions) because the assignment's scope didn't call for
  it, and adding that complexity would be speculative (YAGNI).

## AI suggestions considered and rejected

- **SQLite instead of raw JSON, "for realism."** Rejected outright — the
  assignment is explicit that storage must be a local JSON file with no
  SQL database involved. Following the brief precisely mattered more
  than what might otherwise be a reasonable production suggestion.
- **A single `models.py` shared between storage and API responses**
  (i.e. skip `schemas.py` and reuse the domain model as the response
  model directly). Rejected: keeping the internal domain model and the
  public API contract as separate types is a small amount of extra code
  now, but it avoids a common real-world failure mode where adding an
  internal-only field to the domain model accidentally leaks it into
  the public API, or where an API-only concern (like `extra="forbid"`
  request validation) ends up wrongly attached to the persisted-data
  model.
- **Global in-memory cache of the loaded expenses list** to avoid
  re-reading the JSON file on every request. Rejected for this
  assignment's scope: it would reintroduce exactly the kind of mutable
  global state the code-quality requirements explicitly warn against,
  and would require careful invalidation logic for a performance
  benefit that doesn't matter at the file sizes this project targets.

## Testing performed

The full pytest suite (31 tests across 5 files) was written to exercise
every behavior called out in the assignment's testing checklist:
creation, listing, filtering (including case-insensitivity), overall and
category totals, deletion (including repeat-delete and invalid-ID-type
cases), and storage edge cases (missing file, empty file, corrupted
JSON, large datasets, persistence across requests).

**Sandbox limitation, disclosed here for transparency:** the execution
environment used to prepare this submission has no network access, so
`pip install` could not fetch FastAPI/Pydantic/pytest wheels, and the
test suite could not be executed end-to-end in that environment. Every
file was instead verified with `python -m py_compile` (confirming there
are no syntax errors) and reviewed manually, tracing each test's
expected FastAPI/Pydantic behavior (type coercion order, validator
execution order, `Union`-vs-single-model response serialization, JSON
`NaN` parsing semantics) against the actual library documentation and
source behavior from memory. **Before relying on this submission, run
`pip install -r requirements.txt && pytest` locally** to get a real,
executed pass/fail signal — that command has not been run against these
exact files.
