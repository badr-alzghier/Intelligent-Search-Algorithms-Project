"""Editable course catalogs. Identifiers are local to each saved dataset."""

import json
import os
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock

from .common import new_id
from .samples import samples
from .validation import validate

_KINDS = ("courses", "instructors", "rooms")
_WRITE_LOCK = RLock()  # Flet may open multiple sessions on the same local file.


def catalog_path() -> Path:
    """Resolve the current user's local storage directory at startup."""
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FITE" / "catalog.json"


def _decode(payload):
    state = json.loads(payload.decode("utf-8"))
    validate(state)
    return state


def _publish(path, payload, *, replace):
    """Publish a complete file. First-run writes may never overwrite another copy."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=path.parent, delete=False)
    temp_path = Path(temp.name)
    try:
        with temp:
            temp.write(payload)
            temp.flush()
            os.fsync(temp.fileno())
        if replace:
            temp_path.replace(path)
        elif os.name == "nt":
            temp_path.rename(path)  # On Windows, rename fails if the target exists.
        else:
            path.hardlink_to(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)


def open_library() -> "Library":
    """Copy the previous catalog on first launch, keeping the original untouched."""
    path = catalog_path()
    with _WRITE_LOCK:
        if not path.exists():
            previous = path.parents[1] / "Cohort" / path.name
            try:
                payload = previous.read_bytes()
            except FileNotFoundError:
                pass  # A fresh installation starts with sample data.
            else:
                try:
                    _decode(payload)
                except ValueError as exc:
                    raise ValueError(f"Cannot import the catalog at {previous}. {exc}") from exc
                try:
                    _publish(path, payload, replace=False)
                except FileExistsError:
                    pass  # Another process initialized the destination first.
        return Library(path)


def _find(records, record_id):
    for record in records:
        if record["id"] == record_id:
            return record
    raise ValueError("This item no longer exists. Reopen the dataset and try again.")


def _sync_links(courses, previous, updated=None):
    """Replace only the reciprocal links owned by the course being edited."""
    old_ids = {g["id"] for g in previous["groups"]} if previous else set()
    incoming = {}
    if updated:
        for group in updated["groups"]:
            for other in group["shared"]:
                incoming.setdefault(other, []).append(group["id"])
    for course in courses:
        if course is updated:
            continue
        for group in course["groups"]:
            kept = [key for key in group["shared"] if key not in old_ids]
            group["shared"] = kept + incoming.get(group["id"], [])


class Library:
    """Local JSON catalog. Treat current and datasets as read-only snapshots.

    Pass edited records to upsert to publish a new, validated snapshot.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        with _WRITE_LOCK:
            self._saved = self._read()
            if self._saved is None:
                initial = samples()[0]
                self._save({"version": 1, "active": initial["id"], "datasets": [initial]})
            else:
                self._state = _decode(self._saved)

    @property
    def datasets(self):
        return self._state["datasets"]

    @property
    def current(self):
        return _find(self.datasets, self._state["active"])

    def _read(self):
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return None

    def _save(self, state):
        validate(state)
        if self._saved != self._read():
            raise ValueError("The catalog was changed elsewhere. Reopen the app before saving.")
        payload = json.dumps(state, ensure_ascii=False, indent=2).encode("utf-8")
        _publish(self.path, payload, replace=self._saved is not None)
        self._state, self._saved = state, payload

    @contextmanager
    def _edit(self):
        with _WRITE_LOCK:
            state = deepcopy(self._state)
            yield state
            self._save(state)

    def create(self, name, source=None):
        with self._edit() as state:
            dataset = deepcopy(source) if source is not None else {key: [] for key in _KINDS}
            dataset.update(id=new_id(), name=name.strip())
            state["datasets"].append(dataset)
            state["active"] = dataset["id"]

    def switch(self, dataset_id):
        with self._edit() as state:
            state["active"] = _find(state["datasets"], dataset_id)["id"]

    def rename(self, name):
        with self._edit() as state:
            _find(state["datasets"], state["active"])["name"] = name.strip()

    def delete(self, dataset_id):
        with self._edit() as state:
            records = state["datasets"]
            if len(records) == 1:
                raise ValueError("Keep at least one dataset.")
            records.remove(_find(records, dataset_id))
            if dataset_id == state["active"]:
                state["active"] = records[0]["id"]

    def upsert(self, kind, record):
        if kind not in _KINDS:
            raise ValueError("Unknown record type.")
        if not isinstance(record, dict):
            raise ValueError("Expected a catalog record.")
        item = deepcopy(record)
        if kind == "courses":
            item.setdefault("code", "")
        with self._edit() as state:
            records = _find(state["datasets"], state["active"])[kind]
            old = next((r for r in records if r["id"] == item.get("id")), None)
            if old:
                records[records.index(old)] = item
            else:
                records.append(item)
            if kind == "courses":
                try:
                    _sync_links(records, old, item)
                except (KeyError, TypeError) as exc:
                    raise ValueError(
                        f'{item.get("name", "Course")}. Check practical groups and shared students.'
                    ) from exc

    def remove(self, kind, record_id, *, replacement_id=None):
        """Remove a record and transfer or clear its instructor assignments in one save."""
        if kind not in _KINDS:
            raise ValueError("Unknown record type.")
        if replacement_id is not None and kind != "instructors":
            raise ValueError("Only teaching assignments can be reassigned.")
        with self._edit() as state:
            dataset = _find(state["datasets"], state["active"])
            records = dataset[kind]
            old = _find(records, record_id)
            records.remove(old)
            if kind == "courses":
                _sync_links(records, old)
            if kind == "instructors":
                if replacement_id is not None and not any(p["id"] == replacement_id for p in records):
                    raise ValueError("Choose another instructor from this dataset.")
                for course in dataset["courses"]:
                    for session in [course, *course["groups"]]:
                        if session["instructor_id"] == record_id:
                            session["instructor_id"] = replacement_id
