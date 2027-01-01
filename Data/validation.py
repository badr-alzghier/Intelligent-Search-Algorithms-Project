"""Validate catalog structure on save and report unfinished work before scheduling."""

from dataclasses import dataclass

from .common import DAYS, SESSION_HOURS, SLOTS_PER_DAY, SPECIALIZATIONS, TIMES


@dataclass(frozen=True)
class Issue:
    """The editor and entry to open, or None for a new entry."""

    kind: str
    record_id: str | None
    title: str
    message: str
    room_type: str | None = None


def available_slots(windows) -> set[tuple[int, int]]:
    """Expand half-open [weekday, first slot, end slot] ranges into hourly cells."""
    if not isinstance(windows, list):
        raise ValueError("Expected a list of time windows.")
    cells = set()
    for index, window in enumerate(windows, 1):
        if (not isinstance(window, (list, tuple)) or len(window) != 3
                or any(type(i) is not int for i in window)):
            raise ValueError(f"Window {index} needs a day, start and end in whole slots.")
        day, start, end = window
        if not (0 <= day < len(DAYS) and 0 <= start < end <= SLOTS_PER_DAY):
            raise ValueError(f"Check window {index}. Use {DAYS[0]} through {DAYS[-1]}, "
                             f"{TIMES[0]}–{TIMES[-1]}, with the end after the start.")
        cells.update((day, slot) for slot in range(start, end))
    return cells


def _record_issues(records, kind):
    """Check that the remaining checks can safely identify each entry."""
    label = kind.removesuffix("s")
    if not isinstance(records, list):
        yield Issue(kind, None, kind.title(), f"Expected a list of {label} records.")
        return
    ids, names = set(), set()
    for index, record in enumerate(records, 1):
        fallback = f"{label.title()} {index}"
        if not isinstance(record, dict):
            yield Issue(kind, None, fallback, f"Expected a {label} record.")
            continue
        key, name = record.get("id"), record.get("name")
        title = name if isinstance(name, str) and name.strip() else fallback
        if not isinstance(key, str) or not key or key in ids:
            yield Issue(kind, None, title, f"Missing or duplicate {label} ID.")
            continue
        ids.add(key)
        if not isinstance(name, str) or not name.strip():
            yield Issue(kind, key, title, f"Enter a {label} name.")
            continue
        if kind != "courses" and name.strip().casefold() in names:
            yield Issue(kind, key, name, f'Another {label} is already named "{name}".')
        names.add(name.strip().casefold())


def _resource_issues(record, kind):
    key, name = record["id"], record["name"]
    if kind == "instructors":
        if record.get("role") not in ("Professor", "Teaching engineer"):
            yield Issue(kind, key, name, "Select an instructor role.")
        field, label = "preferences", "Preferred hours"
    else:
        if record.get("type") not in ("Lecture hall", "Lab"):
            yield Issue(kind, key, name, "Select a room type.")
        field, label = "blocked", "Booked hours"

    hours = {}
    for attr, description in [("availability", "Availability"), (field, label)]:
        try:
            hours[attr] = available_slots(record.get(attr))
        except ValueError as exc:
            yield Issue(kind, key, name, f"{description}. {exc}")
    if len(hours) == 2 and not hours[field] <= hours["availability"]:
        yield Issue(kind, key, name, f"{label} must fall within weekly availability.")


def _course_issues(courses, instructors, *, scheduling):
    names, codes, groups = set(), set(), {}
    for course in courses:
        key, name = course["id"], course["name"]
        year, specialization = course.get("year"), course.get("specialization")
        code = course.get("code")
        if type(year) is not int or year not in (4, 5) or specialization not in SPECIALIZATIONS:
            yield Issue("courses", key, name, "Select a year and specialization.")
        elif not isinstance(code, str):
            yield Issue("courses", key, name, "Enter a text course code or leave it blank.")
        else:
            by_name = (year, specialization, name.strip().casefold())
            by_code = (year, specialization, code.strip().casefold())
            if by_name in names or (code.strip() and by_code in codes):
                yield Issue("courses", key, name,
                            "Use a unique course name and code within this year and specialization.")
            names.add(by_name)
            codes.add(by_code)

        for label in ("lecture", "practical"):
            hours = course.get(f"{label}_hours")
            if type(hours) is not int or hours not in SESSION_HOURS:
                yield Issue("courses", key, name, f"Set the {label} duration to 2 or 3 hours.")

        practicals = course.get("groups")
        if not practicals:
            yield Issue("courses", key, name, "Add at least one practical group.")
            practicals = []
        if problem := next(_record_issues(practicals, "groups"), None):
            yield Issue("courses", key, name, f"{problem.title}. {problem.message}")
            practicals = []

        missing, unresolved = [], []
        for session in [course, *practicals]:
            teacher = session.get("instructor_id")
            label = "the lecture" if session is course else session["name"]
            if teacher is None:
                if scheduling or "instructor_id" not in session:
                    missing.append(label)
            elif not isinstance(teacher, str) or teacher not in instructors:
                unresolved.append(label)
        details = []
        for entries, action in [(missing, "Assign teaching staff to"),
                                (unresolved, "Replace missing instructors for")]:
            if entries:
                targets = (entries[0] if len(entries) == 1
                           else ", ".join(entries[:-1]) + " and " + entries[-1])
                details.append(f"{action} {targets}.")
        if details:
            yield Issue("assignments", key, f"{name} · Year {year}, {specialization}",
                        " ".join(details))

        for group in practicals:
            group_id, links = group["id"], group.get("shared")
            if group_id in groups:
                yield Issue("courses", key, name, f'{group["name"]} needs a unique group ID.')
            elif (not isinstance(links, list) or not all(isinstance(link, str) for link in links)
                  or len(set(links)) != len(links)):
                yield Issue("courses", key, name, f'Check the shared groups for {group["name"]}.')
            else:
                groups[group_id] = (course, group)

    for group_id, (course, group) in groups.items():
        for link in group["shared"]:
            if link not in groups:
                message = f'{group["name"]} links to a missing group. Remove or replace that link.'
            else:
                other_course, other_group = groups[link]
                if other_course is not course and group_id in other_group["shared"]:
                    continue
                message = (f'Check the shared students in {group["name"]}. '
                           "Links must connect different courses in both directions.")
            yield Issue("courses", course["id"], course["name"], message)
            break


def _dataset_issues(dataset, *, scheduling):
    problems = []
    for kind in ("courses", "instructors", "rooms"):
        problems.extend(_record_issues(dataset.get(kind), kind))
    if problems:
        yield from problems
        return  # Unreliable IDs or missing lists make reference checks misleading.

    courses = dataset["courses"]
    instructors = {person["id"] for person in dataset["instructors"]}
    if scheduling and not courses:
        yield Issue("courses", None, "No courses", "Add a course and its practical groups.")
    if scheduling and courses:
        if not instructors:
            yield Issue("instructors", None, "No instructors", "Add instructors before assigning sessions.")
        for room_type, use in [("Lecture hall", "lectures"), ("Lab", "practicals")]:
            if not any(room.get("type") == room_type for room in dataset["rooms"]):
                yield Issue("rooms", None, f"Missing {room_type.lower()}",
                            f"Add a {room_type.lower()} for {use}.", room_type=room_type)

    for kind in ("instructors", "rooms"):
        for record in dataset[kind]:
            yield from _resource_issues(record, kind)
    yield from _course_issues(courses, instructors, scheduling=scheduling)


def input_issues(dataset) -> list[Issue]:
    """Return all actionable input errors, including unassigned sessions in drafts."""
    return list(_dataset_issues(dataset, scheduling=True))


def validate(state):
    """Reject the first structural error, but allow incomplete work to be saved."""
    try:
        if type(state["version"]) is not int or state["version"] != 1:
            raise ValueError("Unsupported catalog file version.")
        if issue := next(_record_issues(state["datasets"], "datasets"), None):
            raise ValueError(f"{issue.title}. {issue.message}")
        if state["active"] not in {record["id"] for record in state["datasets"]}:
            raise ValueError("No active dataset in the catalog.")
        for dataset in state["datasets"]:
            if issue := next(_dataset_issues(dataset, scheduling=False), None):
                raise ValueError(f'{dataset["name"]} · {issue.title}. {issue.message}')
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("The catalog contains missing or invalid fields.") from exc
