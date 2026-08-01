"""
JSON file storage layer.

This module is the only place in the codebase that touches the
filesystem for expense data. It is responsible for:

* Loading expenses from disk, tolerating a missing or empty file.
* Detecting and reporting corrupted JSON without crashing the process.
* Persisting expenses atomically, so a crash mid-write can never leave
  ``expenses.json`` in a half-written, unparsable state.
* Generating monotonically increasing IDs that are never reused, even
  after deletions.

The storage layer works exclusively with the internal ``Expense`` domain
model; it knows nothing about HTTP or the public API schemas.
"""

from __future__ import annotations

import json
import logging
import tempfile
from pathlib import Path
from threading import Lock

from pydantic import ValidationError

from src.config import get_settings
from src.exceptions import InvalidExpenseDataError, StorageCorruptedError
from src.models import Expense

logger = logging.getLogger(__name__)

# Guards read-modify-write sequences against concurrent request handling.
# FastAPI can run sync path operations in a thread pool, so without this
# lock two simultaneous writes could interleave and lose data.
_storage_lock = Lock()


class JsonExpenseStorage:
    """Encapsulates all persistence concerns for expense records."""

    def __init__(self, file_path: Path | None = None) -> None:
        settings = get_settings()
        self._file_path = file_path or settings.data_file

    @property
    def file_path(self) -> Path:
        return self._file_path

    def load_expenses(self) -> list[Expense]:
        """Load all expenses from the JSON file.

        Returns an empty list if the file does not exist yet or is empty,
        which allows the application to start cleanly on a fresh checkout.
        Raises ``StorageCorruptedError`` if the file exists but contains
        content that cannot be parsed as valid JSON, or does not match the
        expected schema.
        """

        with _storage_lock:
            return self._load_expenses_unlocked()

    def _load_expenses_unlocked(self) -> list[Expense]:
        if not self._file_path.exists():
            logger.info("Storage file %s does not exist yet; starting empty.", self._file_path)
            return []

        raw_text = self._file_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            logger.info("Storage file %s is empty; starting empty.", self._file_path)
            return []

        try:
            raw_data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            logger.error("Storage file %s contains invalid JSON: %s", self._file_path, exc)
            raise StorageCorruptedError(
                "Expense storage file contains invalid JSON and could not be read."
            ) from exc

        if not isinstance(raw_data, list):
            logger.error("Storage file %s does not contain a JSON array.", self._file_path)
            raise StorageCorruptedError("Expense storage file must contain a JSON array.")

        try:
            return [Expense.model_validate(item) for item in raw_data]
        except ValidationError as exc:
            logger.error("Storage file %s contains records with an invalid shape: %s", self._file_path, exc)
            raise InvalidExpenseDataError(
                "Expense storage file contains records that do not match the expected schema."
            ) from exc

    def save_expenses(self, expenses: list[Expense]) -> None:
        """Persist all expenses to disk atomically.

        Writes to a temporary file in the same directory and then renames
        it over the target file. ``os.replace`` (used internally by
        ``Path.replace``) is atomic on both POSIX and Windows, so readers
        never observe a partially written file.
        """

        with _storage_lock:
            self._save_expenses_unlocked(expenses)

    def _save_expenses_unlocked(self, expenses: list[Expense]) -> None:
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        serializable = [
            json.loads(expense.model_dump_json()) for expense in expenses
        ]

        fd, tmp_path_str = tempfile.mkstemp(
            dir=self._file_path.parent, prefix=".expenses_", suffix=".tmp"
        )
        tmp_path = Path(tmp_path_str)
        try:
            with open(fd, "w", encoding="utf-8") as tmp_file:
                json.dump(serializable, tmp_file, indent=2, default=str)
            tmp_path.replace(self._file_path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
        logger.debug("Persisted %d expense(s) to %s.", len(expenses), self._file_path)

    def generate_next_id(self, expenses: list[Expense]) -> int:
        """Compute the next available ID.

        IDs always increase and are never reused: the next ID is always
        one greater than the highest ID ever assigned among the currently
        stored records, not simply ``len(expenses) + 1`` (which would
        collide after deletions).
        """

        if not expenses:
            return 1
        return max(expense.id for expense in expenses) + 1


def get_storage() -> JsonExpenseStorage:
    """FastAPI dependency factory for the storage layer."""

    return JsonExpenseStorage()
