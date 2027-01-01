"""Values shared by catalog records, example data and editing controls."""

from uuid import uuid4

SPECIALIZATIONS = ("Artificial Intelligence", "Software Engineering", "Network Engineering")
DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday")
SLOTS_PER_DAY = 9
SESSION_HOURS = (2, 3)
# Boundaries include closing time. Slot 0 runs from 08:30 to 09:30.
TIMES = tuple(f"{8 + offset:02}:30" for offset in range(SLOTS_PER_DAY + 1))


def new_id():
    return uuid4().hex
