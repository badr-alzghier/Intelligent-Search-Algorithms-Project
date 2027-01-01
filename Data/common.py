"""Values shared by catalog records, example data and editing controls."""

from uuid import uuid4

SPECIALIZATIONS = ("Artificial Intelligence", "Software Engineering", "Network Engineering")
DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday")


def new_id():
    return uuid4().hex
