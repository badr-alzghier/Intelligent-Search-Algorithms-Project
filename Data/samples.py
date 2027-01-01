"""Editable examples of teaching assignments and weekly availability."""

from copy import deepcopy

from .common import SPECIALIZATIONS, new_id


def samples():
    """Build fresh, fictional examples. Editing a copy never changes its template."""
    professors = [
        ("Dr. Basel Haddad", [[0, 0, 4], [2, 2, 6]], [[0, 0, 4]]),
        ("Dr. Khaled Saleh", [[0, 0, 5], [1, 0, 5]], [[1, 0, 3]]),
        ("Dr. Reem Darwish", [[2, 0, 7], [4, 2, 9]], [[2, 0, 3]]),
        ("Dr. Lina Abboud", [[1, 0, 5], [3, 0, 8]], [[3, 1, 6]]),
        ("Dr. Fadi Mansour", [[0, 1, 7], [3, 0, 4]], [[0, 2, 6]]),
        ("Dr. Hala Nasser", [[1, 1, 7], [4, 0, 8]], [[4, 1, 5]]),
    ]
    engineers = [
        ("Omar Khalil", [[1, 1, 5], [3, 3, 8]], [[1, 1, 5]]),
        ("Noor Hamdan", [[0, 2, 9], [2, 0, 9]], [[2, 0, 4]]),
        ("Samer Issa", [[0, 1, 9], [1, 0, 8], [4, 2, 8]], [[1, 2, 6]]),
        ("Yara Habib", [[1, 0, 8], [2, 2, 9], [3, 0, 7]], [[3, 0, 5]]),
        ("Rami Atassi", [[1, 0, 9], [3, 3, 9], [4, 0, 7]], [[1, 1, 5]]),
        ("Dima Shami", [[0, 0, 7], [2, 0, 9], [4, 0, 9]], [[4, 0, 4]]),
        ("Leen Karim", [[0, 0, 8], [1, 0, 8], [3, 0, 9]], [[0, 1, 6]]),
        ("Tareq Jaber", [[2, 0, 9], [3, 0, 9], [4, 0, 9]], [[2, 4, 8]]),
        ("Jana Saad", [[0, 2, 9], [2, 0, 8], [4, 0, 9]], [[4, 0, 5]]),
    ]
    instructors = [
        dict(id=new_id(), name=name, role=role, availability=hours, preferences=preferred)
        for role, staff in [("Professor", professors), ("Teaching engineer", engineers)]
        for name, hours, preferred in staff
    ]
    rooms = [
        dict(id=new_id(), name=name, type=kind, availability=[[day, 0, 9] for day in range(5)],
             blocked=bookings)
        for name, kind, bookings in [
            ("Hall A101", "Lecture hall", [[1, 0, 2]]),
            ("Hall A102", "Lecture hall", [[3, 4, 7]]),
            ("Hall B201", "Lecture hall", []),
            ("Hall B202", "Lecture hall", [[4, 2, 6]]),
            ("AI Lab", "Lab", [[0, 0, 2]]),
            ("Systems Lab", "Lab", [[2, 6, 9]]),
            ("Networks Lab", "Lab", []),
            ("Computing Lab", "Lab", [[1, 1, 3]]),
        ]
    ]
    # Code, title, lecture/practical durations, professor index, practical staff indices.
    offerings = [
        ("AI 401", "Intelligent Search Algorithms", 2, 2, 0, (0, 1, 2)),
        ("SE 402", "Software Architecture", 3, 2, 1, (3, 4)),
        ("NE 401", "Computer Networks", 2, 3, 2, (5, 6, 7)),
        ("AI 501", "Machine Learning", 3, 2, 3, (8, 1)),
        ("SE 501", "Database Systems", 2, 2, 4, (2, 3, 4, 5)),
        ("NE 502", "Cloud Computing", 2, 3, 5, (6, 7)),
        ("AI 402", "Knowledge Representation", 2, 2, 0, (2, 0, 1)),
        ("SE 401", "Requirements Engineering", 2, 3, 1, (4, 3)),
        ("NE 402", "Network Security", 3, 2, 2, (7, 5, 6)),
        ("AI 502", "Computer Vision", 2, 3, 3, (1, 8)),
        ("SE 502", "Software Testing", 2, 2, 4, (3, 4, 5, 2)),
        ("NE 501", "Distributed Systems", 3, 2, 5, (7, 6)),
    ]
    specs = dict(zip(("AI", "SE", "NE"), SPECIALIZATIONS))
    courses = []
    previous_groups = {}
    for code, name, lecture, practical, professor, staff in offerings:
        prefix, number = code.split()
        year = int(number[0])
        groups = []
        for index, engineer in enumerate(staff, start=1):
            teacher = instructors[len(professors) + engineer]
            group = dict(id=new_id(), name=f"Group {index}", instructor_id=teacher["id"], shared=[])
            key = (prefix, year, index)
            if key in previous_groups:
                other = previous_groups[key]
                group["shared"].append(other["id"])
                other["shared"].append(group["id"])
            previous_groups[key] = group
            groups.append(group)
        courses.append(dict(id=new_id(), code=code, name=name, year=year, specialization=specs[prefix],
                            lecture_hours=lecture, practical_hours=practical, groups=groups,
                            instructor_id=instructors[professor]["id"]))

    full = dict(id=new_id(), name="Faculty 2026–27", courses=courses,
                instructors=instructors, rooms=rooms)
    small = dict(id=new_id(), name="AI · Year 4", courses=[courses[0], courses[6]],
                 instructors=[instructors[0], *instructors[6:9]], rooms=[rooms[0], rooms[4], rooms[5]])
    return [full, deepcopy(small)]
