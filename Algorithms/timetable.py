"""A partial timetable for one fixed set of scheduling inputs.

Initially every required session is unplaced. A transition places one remaining
session in a room for its entire duration or removes a previous placement.
Only legal placements enter the state. The goal is reached exactly when every
required lecture and practical has a placement. No search order is imposed.
"""

from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType

from Data.common import DAYS, SLOTS_PER_DAY, TIMES
from Data.validation import Issue, available_slots, input_issues


SessionKey = tuple[str, str | None]  # Course ID, then group ID or None for a lecture.


@dataclass(frozen=True)
class Session:
    key: SessionKey
    title: str
    instructor_id: str
    hours: int
    groups: frozenset[str]
    shared: frozenset[str]

    @property
    def room_type(self):
        return "Lecture hall" if self.key[1] is None else "Lab"

    def shares_students(self, other):
        # A link means these two groups intersect. It is not transitive.
        return not self.groups.isdisjoint(other.groups) or not self.shared.isdisjoint(other.groups)


@dataclass(frozen=True)
class Placement:
    day: int
    start: int
    end: int
    room_id: str

    def overlaps(self, other):
        return self.day == other.day and self.start < other.end and other.start < self.end


class InvalidInputs(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__(" ".join(f"{i.title}. {i.message}" for i in issues))


def _sessions(courses):
    """A lecture includes every practical group in its year and specialization."""
    by_class = {}
    links = {}
    for course in courses:
        cohort = (course["year"], course["specialization"])
        for group in course["groups"]:
            by_class.setdefault(cohort, set()).add(group["id"])
            links[group["id"]] = frozenset(group["shared"])

    for course in courses:
        members = frozenset(by_class[course["year"], course["specialization"]])
        yield Session(
            (course["id"], None), f'{course["name"]} · Lecture',
            course["instructor_id"], course["lecture_hours"], members,
            frozenset().union(*(links[g] for g in members)),
        )
        for group in course["groups"]:
            yield Session(
                (course["id"], group["id"]), f'{course["name"]} · {group["name"]}',
                group["instructor_id"], course["practical_hours"],
                frozenset([group["id"]]), links[group["id"]],
            )


def _fits(slots, day, start, hours):
    return all((day, s) in slots for s in range(start, start + hours))


def _has_window(slots, hours):
    return any(_fits(slots, day, start, hours) for day, start in slots)


class Timetable:
    """Owns an input snapshot. The public views cannot bypass placement checks."""

    def __init__(self, dataset):
        issues = input_issues(dataset)
        if issues:
            raise InvalidInputs(issues)
        self._data = deepcopy(dataset)
        self._staff = {p["id"]: p for p in self._data["instructors"]}
        self._rooms = {r["id"]: r for r in self._data["rooms"]}
        self._hours = {k: available_slots(p["availability"]) for k, p in self._staff.items()}
        self._open = {k: available_slots(r["availability"]) - available_slots(r["blocked"])
                      for k, r in self._rooms.items()}
        self.sessions = MappingProxyType({s.key: s for s in _sessions(self._data["courses"])})
        self._placed: dict[SessionKey, Placement] = {}
        self.placements = MappingProxyType(self._placed)

    def is_outdated(self, dataset):
        """A renamed dataset still has the same scheduling inputs."""
        return any(self._data[key] != dataset.get(key)
                   for key in ("id", "courses", "instructors", "rooms"))

    @property
    def remaining(self):
        return tuple(key for key in self.sessions if key not in self._placed)

    @property
    def complete(self):
        return len(self._placed) == len(self.sessions)

    def availability_issues(self):
        """Check individual sessions only. Shared resources can still cause conflicts."""
        issues = []
        for s in self.sessions.values():
            staff_slots = self._hours[s.instructor_id]
            person = self._staff[s.instructor_id]["name"]
            if not _has_window(staff_slots, s.hours):
                issues.append(Issue(
                    "instructors", s.instructor_id, s.title,
                    f"{person} needs {s.hours} consecutive hours on one day.",
                ))
                continue
            rooms = [k for k, r in self._rooms.items() if r["type"] == s.room_type]
            if not any(_has_window(staff_slots & self._open[k], s.hours) for k in rooms):
                issues.append(Issue(
                    "rooms", rooms[0] if len(rooms) == 1 else None, s.title,
                    f"No {s.room_type.lower()} is open for {s.hours} consecutive hours "
                    f"when {person} is available. Check opening hours and bookings.",
                    room_type=s.room_type,
                ))
        return issues

    def place(self, key: SessionKey, day: int, start: int, room_id: str) -> Placement:
        """Reject invalid requests before changing any part of the timetable."""
        if key not in self.sessions:
            raise ValueError("Select a required session from this dataset.")
        if key in self._placed:
            raise ValueError("This session already has a placement.")
        session = self.sessions[key]
        if type(day) is not int or not 0 <= day < len(DAYS):
            raise ValueError("Choose a day from Sunday to Thursday.")
        if type(start) is not int or not 0 <= start <= SLOTS_PER_DAY - session.hours:
            raise ValueError(f"Choose a start between {TIMES[0]} and "
                             f"{TIMES[SLOTS_PER_DAY - session.hours]} for this session.")
        if room_id not in self._rooms:
            raise ValueError("Select a room from this dataset.")
        room = self._rooms[room_id]
        if room["type"] != session.room_type:
            raise ValueError(f"This session requires a {session.room_type.lower()}.")
        if not _fits(self._hours[session.instructor_id], day, start, session.hours):
            name = self._staff[session.instructor_id]["name"]
            raise ValueError(f"{name} is unavailable for part or all of this session.")
        if not _fits(self._open[room_id], day, start, session.hours):
            raise ValueError(f'{room["name"]} is closed or booked during this session.')

        proposed = Placement(day, start, start + session.hours, room_id)
        for other_key, existing in self._placed.items():
            if not proposed.overlaps(existing):
                continue
            other = self.sessions[other_key]
            if session.shares_students(other):
                raise ValueError(f"Student conflict with {other.title}.")
            if session.instructor_id == other.instructor_id:
                raise ValueError(f"Instructor conflict with {other.title}.")
            if room_id == existing.room_id:
                raise ValueError(f'Room conflict. {room["name"]} is in use by {other.title}.')
        self._placed[key] = proposed
        return proposed

    def remove(self, key: SessionKey) -> Placement:
        if key not in self._placed:
            raise ValueError("This session has no placement to remove.")
        return self._placed.pop(key)
