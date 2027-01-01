"""Check catalog records and their references before loading or saving."""

from .common import DAYS, SPECIALIZATIONS


def _check_records(records, label, *, unique_names=True):
    if not isinstance(records, list):
        raise ValueError(f"Expected a list of {label} records.")
    ids, names = set(), set()
    for record in records:
        key, name = record["id"], record["name"]
        if not isinstance(key, str) or not key or key in ids:
            raise ValueError(f"Missing or duplicate {label} ID.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Enter a {label} name.")
        if unique_names and name.strip().casefold() in names:
            raise ValueError(f'Another {label} is already named "{name}".')
        names.add(name.strip().casefold())
        ids.add(key)
    return ids


def _slots(windows):
    """Convert half-open hourly windows to cells for validating user input."""
    if not isinstance(windows, list):
        raise ValueError("Expected a list of time windows.")
    cells = set()
    for day, start, end in windows:
        if (any(type(i) is not int for i in (day, start, end))
                or not 0 <= day < len(DAYS) or not 0 <= start < end <= 9):
            raise ValueError("Use Sunday to Thursday, between 08:30 and 17:30.")
        cells.update((day, slot) for slot in range(start, end))
    return cells


def _validate_dataset(dataset):
    instructors = _check_records(dataset["instructors"], "instructor")
    for person in dataset["instructors"]:
        if person["role"] not in ("Professor", "Teaching engineer"):
            raise ValueError("Select an instructor role.")
        if not _slots(person["preferences"]) <= _slots(person["availability"]):
            raise ValueError("Preferred hours must fall within teaching availability.")
    _check_records(dataset["rooms"], "room")
    for room in dataset["rooms"]:
        if room["type"] not in ("Lecture hall", "Lab"):
            raise ValueError("Select a room type.")
        if not _slots(room["blocked"]) <= _slots(room["availability"]):
            raise ValueError("Booked hours must fall within room availability.")

    _check_records(dataset["courses"], "course", unique_names=False)
    names, codes, groups = set(), set(), {}
    for course in dataset["courses"]:
        year, specialization = course["year"], course["specialization"]
        if type(year) is not int or year not in (4, 5) or specialization not in SPECIALIZATIONS:
            raise ValueError("Select a year and specialization.")
        durations = (course["lecture_hours"], course["practical_hours"])
        if any(type(hours) is not int or hours not in (2, 3) for hours in durations):
            raise ValueError("Choose two or three hours for each session.")
        name, code = course["name"].strip().casefold(), course["code"].strip().casefold()
        if (year, specialization, name) in names or (code and (year, specialization, code) in codes):
            raise ValueError("A course with that name or code already exists for this year and specialization.")
        names.add((year, specialization, name))
        codes.add((year, specialization, code))
        if not course["groups"]:
            raise ValueError("Add at least one practical group.")
        _check_records(course["groups"], "group")
        for session in [course, *course["groups"]]:
            if session["instructor_id"] is not None and session["instructor_id"] not in instructors:
                raise ValueError("A selected instructor no longer exists.")
        for group in course["groups"]:
            if group["id"] in groups:
                raise ValueError("Group IDs must be unique across courses.")
            if not isinstance(group["shared"], list) or len(set(group["shared"])) != len(group["shared"]):
                raise ValueError("Choose each shared group only once.")
            groups[group["id"]] = (course["id"], group["shared"])
    for group_id, (owner, links) in groups.items():
        for other in links:
            if other not in groups or groups[other][0] == owner or group_id not in groups[other][1]:
                raise ValueError("Shared groups must be linked in both directions across courses.")


def validate(state):
    try:
        if type(state["version"]) is not int or state["version"] != 1:
            raise ValueError("Unsupported catalog file version.")
        ids = _check_records(state["datasets"], "dataset")
        if state["active"] not in ids:
            raise ValueError("No active dataset in the catalog.")
        for dataset in state["datasets"]:
            _validate_dataset(dataset)
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("The catalog contains missing or invalid fields.") from exc
