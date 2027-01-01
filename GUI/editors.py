"""Catalog editing dialogs. Changes stay in the form until the user saves."""
from copy import deepcopy

import flet as ft

from Data import DAYS, SPECIALIZATIONS, new_id, samples
from Data.common import SESSION_HOURS, SLOTS_PER_DAY
from .availability import WeeklyEditor
from .controls import (
    DANGER, I, LINE, MUTED, P, STRETCH, W, WHITE, WINE,
    field, icon_btn, line, panel_title, primary, select, single_or_pair, text,
)


def person_select(label, selected, people):
    options = [("-", "Unassigned")]
    options.extend((p["id"], p["name"]) for p in sorted(people, key=lambda p: p["name"]))
    return select(label, selected or "-", options)


def person_id(dropdown):
    return None if dropdown.value == "-" else dropdown.value


def session_label(course, session):
    label = "Lecture" if course is session else session["name"]
    return f'{course["name"]} · {label} (Year {course["year"]}, {course["specialization"]})'


def removal_details(dataset, sessions):
    """List each assignment and the other groups that would lose a link."""
    people = {p["id"]: p["name"] for p in dataset["instructors"]}
    links = {g["id"]: session_label(c, g) for c in dataset["courses"] for g in c["groups"]}
    details = []
    for session in sessions:
        label = "Lecture" if "groups" in session else session["name"]
        teacher = people.get(session["instructor_id"], "Unassigned")
        details.append(f"{label} · {teacher}")
        for key in session.get("shared", []):
            details.append(f"  Shares students with {links[key]}")
    return "\n".join(details)


class Editors:
    def __init__(self, page, library, refresh, room_uses=None):
        self.page, self.lib, self.refresh = page, library, refresh
        self.room_uses = room_uses

    @property
    def narrow(self):
        return (self.page.width or 1000) < 550

    def dialog(self, title, controls, action, callback, *, danger=False, width=520):
        """Keep validation feedback visible even when the form must scroll."""
        error = text("", 13, DANGER, visible=False)

        def save(_):
            try:
                result = callback()
            except (ValueError, OSError) as exc:
                error.value = str(exc)
                error.visible = True
                return
            self.page.pop_dialog()
            if result:
                self.refresh(**result)

        header = ft.Row([
            line(title, 20, weight=W.W_600, expand=True),
            icon_btn(I.CLOSE_ROUNDED, "Close", lambda _: self.page.pop_dialog()),
        ], spacing=8)
        if action:
            buttons = [
                ft.TextButton("Cancel", height=40, on_click=lambda _: self.page.pop_dialog()),
                primary(action, save, color=DANGER if danger else WINE),
            ]
        else:
            buttons = [primary("Got it", lambda _: self.page.pop_dialog())]
        inset = 16 if self.narrow else 24
        self.page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=WHITE, elevation=2, barrier_color="#52181A1D",
            shape=ft.RoundedRectangleBorder(radius=16), inset_padding=P.all(16),
            title=ft.Column([header, error], spacing=8, tight=True),
            title_padding=P.only(left=inset, right=inset - 8, top=16, bottom=8),
            content=ft.Container(
                ft.Column(controls, tight=True, spacing=16, horizontal_alignment=STRETCH),
                width=width,
            ),
            content_padding=P.symmetric(horizontal=inset, vertical=8),
            actions_padding=P.symmetric(horizontal=inset, vertical=16),
            scrollable=True, actions=buttons,
        ))

    def save_record(self, kind, entry, new):
        self.lib.upsert(kind, entry)
        return dict(message="Added" if new else "Changes saved", reveal=entry["id"])

    def resource(self, kind, original=None, *, default_type=None):
        room = kind == "rooms"
        noun = "room" if room else "instructor"
        record = original or {}
        key = "type" if room else "role"
        choices = ("Lecture hall", "Lab") if room else ("Professor", "Teaching engineer")
        secondary = "blocked" if room else "preferences"
        name = field("Room name" if room else "Full name", record.get("name", ""),
                     autofocus=True)
        role = select("Room type" if room else "Teaching role", record.get(key, default_type or choices[0]),
                      [(c, c) for c in choices])
        hours = WeeklyEditor(
            record.get("availability", [[d, 0, SLOTS_PER_DAY] for d in range(len(DAYS))]),
            record.get(secondary, []), room=room,
        )

        def save():
            available, marked = hours.values()
            data = {"id": record.get("id") or new_id(), "name": name.value.strip(),
                    key: role.value, "availability": available, secondary: marked}
            return self.save_record(kind, data, original is None)

        self.dialog(("Edit " if original else "Add ") + noun, [
            single_or_pair(name, role, self.narrow), hours.control,
        ], "Save changes" if original else "Add " + noun, save)

    def shared_students(self, course_id, shared, update_label):
        choices = []
        for course in self.lib.current["courses"]:
            if course["id"] == course_id:
                continue
            for group in course["groups"]:
                caption = session_label(course, group)
                box = ft.Checkbox(label=caption, value=group["id"] in shared)
                choices.append((group["id"], box))

        def apply():
            shared[:] = [key for key, box in choices if box.value]
            update_label()

        description = "Select the other practical groups that include students from this group."
        if not choices:
            description = "Add another course to link groups that share students."
        self.dialog("Shared students", [
            text(description, 14, MUTED),
            ft.Column([box for _, box in choices], spacing=0, tight=True),
        ], "Apply", apply, width=440)

    def course(self, original=None):
        record = original or {}
        people = self.lib.current["instructors"]
        name = field("Course name", record.get("name", ""), autofocus=True)
        code = field("Code (optional)", record.get("code", ""))
        year = select("Year", record.get("year", 4), [(4, "Year 4"), (5, "Year 5")])
        spec = select("Specialization", record.get("specialization", SPECIALIZATIONS[0]),
                      [(s, s) for s in SPECIALIZATIONS])
        durations = [(hours, f"{hours} hours") for hours in SESSION_HOURS]
        lecture = select("Lecture duration", record.get("lecture_hours", SESSION_HOURS[0]), durations)
        practical = select("Practical duration", record.get("practical_hours", SESSION_HOURS[0]), durations)
        lecturer = person_select("Lecture instructor", record.get("instructor_id"), people)
        group_rows = ft.Column(tight=True, spacing=16, horizontal_alignment=STRETCH)
        groups = []

        def remove(entry, row):
            if len(groups) <= 1:
                return

            def confirm():
                groups.remove(entry)
                group_rows.controls.remove(row)
                groups[0]["remove"].disabled = len(groups) == 1

            draft = dict(id=entry["id"], name=entry["name"].value.strip() or "Unnamed group",
                         instructor_id=person_id(entry["teacher"]), shared=entry["shared"])
            saved = next((g for g in record.get("groups", []) if g["id"] == draft["id"]), None)
            controls = [text(f'Remove “{draft["name"]}” from this course?', 15)]
            if saved and saved != draft:
                controls.append(panel_title("Saved group", removal_details(self.lib.current, [saved])))
            controls.extend([
                panel_title("Assignment and links to remove", removal_details(self.lib.current, [draft])),
                text("This change takes effect when you save the course.", 13, MUTED),
            ])
            self.dialog("Remove group", controls, "Remove", confirm, danger=True, width=440)

        def add_group(group):
            gid = group["id"]
            group_name = field("Group name", group["name"])
            teacher = person_select("Instructor", group.get("instructor_id"), people)
            shared = list(group.get("shared", []))
            link = ft.TextButton(icon=I.LINK_ROUNDED, height=36)
            def update_label():
                link.content = f"Shared students ({len(shared)})" if shared else "Link shared students"

            update_label()
            link.on_click = lambda _: self.shared_students(record.get("id"), shared, update_label)
            delete = icon_btn(I.REMOVE_CIRCLE_OUTLINE_ROUNDED, "Remove group",
                              lambda _: remove(entry, row))
            entry = dict(id=gid, name=group_name, teacher=teacher, shared=shared, remove=delete)
            groups.append(entry)
            groups[0]["remove"].disabled = len(groups) == 1
            row = ft.Column([
                single_or_pair(group_name, teacher, self.narrow, 2, 3),
                ft.Row([link, ft.Container(expand=True), delete], spacing=0),
            ], spacing=4, tight=True, horizontal_alignment=STRETCH)
            group_rows.controls.append(row)

        def append_group(_):
            number = len(groups) + 1
            while any(g["name"].value.strip() == f"Group {number}" for g in groups):
                number += 1
            add_group({"id": new_id(), "name": f"Group {number}"})

        if original:
            for group in original["groups"]:
                add_group(group)
        else:
            append_group(None)

        def save():
            updated_groups = [
                {"id": g["id"], "name": g["name"].value.strip(),
                 "instructor_id": person_id(g["teacher"]), "shared": g["shared"]}
                for g in groups
            ]
            return self.save_record("courses", {
                "id": record.get("id") or new_id(), "name": name.value.strip(),
                "code": code.value.strip(), "year": int(year.value),
                "specialization": spec.value, "lecture_hours": int(lecture.value),
                "practical_hours": int(practical.value), "instructor_id": person_id(lecturer),
                "groups": updated_groups,
            }, original is None)

        controls = [
            single_or_pair(name, code, self.narrow, 2, 1),
            single_or_pair(spec, year, self.narrow, 2, 1),
            single_or_pair(lecture, practical, self.narrow),
            lecturer,
            ft.Divider(height=1, color=LINE),
            ft.Row([line("Practical groups", 14, weight=W.W_600, expand=True),
                    ft.TextButton("Add group", icon=I.ADD_ROUNDED, height=36,
                                  on_click=append_group)], spacing=8),
            group_rows,
        ]
        self.dialog("Edit course" if original else "Add course", controls,
                    "Save changes" if original else "Add course", save)

    def assignments(self, original):
        course = deepcopy(original)
        people = self.lib.current["instructors"]
        sessions = [course, *course["groups"]]
        menus = [person_select("Lecture" if s is course else s["name"], s["instructor_id"], people)
                 for s in sessions]

        def save():
            for session, dropdown in zip(sessions, menus):
                session["instructor_id"] = person_id(dropdown)
            return self.save_record("courses", course, False)

        self.dialog("Teaching assignments", [
            panel_title(course["name"], f'{course["specialization"]}  ·  Year {course["year"]}'),
            *menus,
        ], "Save changes", save, width=430)

    def delete(self, kind, item):
        noun = kind[:-1]
        controls = [text(f'Remove “{item["name"]}” from this dataset?', 15)]
        decision = None
        if kind == "datasets":
            controls = [
                text(f'Delete “{item["name"]}” and all its records? This cannot be undone.', 15),
                text(f'{len(item["courses"])} courses · {len(item["instructors"])} instructors · '
                     f'{len(item["rooms"])} rooms', 14, MUTED),
            ]
        elif kind == "courses":
            controls.append(panel_title(
                "Sessions and links to remove",
                removal_details(self.lib.current, [item, *item["groups"]]),
            ))
        elif kind == "rooms" and self.room_uses:
            sessions = self.room_uses(item["id"])
            if sessions:
                controls.extend([
                    panel_title("Trial placements in this room", "\n".join(sessions)),
                    text("Deleting this room invalidates the trial. Cancel to keep it.", 13, MUTED),
                ])
        elif kind == "instructors":
            affected = [
                session_label(c, s)
                for c in self.lib.current["courses"] for s in [c, *c["groups"]]
                if s["instructor_id"] == item["id"]
            ]
            if affected:
                options = [("choose", "Choose an action"), ("-", "Clear assignments")]
                options.extend(
                    (p["id"], f'Reassign to {p["name"]}')
                    for p in sorted(self.lib.current["instructors"], key=lambda p: p["name"])
                    if p["id"] != item["id"]
                )
                decision = select("All affected sessions", "choose", options)
                controls.extend([panel_title("Affected sessions", "\n".join(affected)), decision])

        def confirm():
            if kind == "datasets":
                self.lib.delete(item["id"])
            elif decision is not None:
                if not decision.value or decision.value == "choose":
                    raise ValueError("Choose a replacement instructor or clear the assignments.")
                self.lib.remove(kind, item["id"], replacement_id=person_id(decision))
            else:
                self.lib.remove(kind, item["id"])
            return dict(message=noun.capitalize() + " removed")

        self.dialog("Delete " + noun, controls, "Delete", confirm, danger=True, width=460)

    def dataset(self, source=None, rename=False):
        title = "Rename dataset" if rename else "Duplicate dataset" if source else "New dataset"
        default = self.lib.current["name"] if rename else source["name"] + " copy" if source else ""
        name = field("Dataset name", default, autofocus=True)
        controls = [name]
        if not source and not rename:
            templates = {s["id"]: s for s in samples()}
            options = [("-", "Blank dataset")]
            options += [(key, f'{s["name"]}  ·  {len(s["courses"])} courses')
                        for key, s in templates.items()]
            start = select("Start with", "-", options)
            controls.append(start)

        def save():
            if rename:
                self.lib.rename(name.value)
                return dict(message="Dataset renamed")
            else:
                self.lib.create(name.value, source or templates.get(start.value))
                return dict(message="Dataset created", navigate="courses")

        self.dialog(title, controls, "Rename" if rename else "Duplicate" if source else "Create",
                    save, width=410)

    def help(self):
        self.dialog("Using FITE", [
            panel_title("Start with a dataset",
                        "Use Datasets to create a blank catalog or copy a sample. Changes save locally when you confirm a form."),
            panel_title("Add staff and rooms",
                        "Choose a status in Weekly hours, then select time slots or whole days. Booked hours belong to other years."),
            panel_title("Set up courses",
                        "Choose the year, specialization, durations and practical groups. Use Link shared students to mark groups with students in common."),
            panel_title("Assign instructors",
                        "Open Assignments to choose who teaches each lecture and group. You can leave assignments open while building your catalog."),
            panel_title("Check the timetable inputs",
                        "Open Validation to review missing data and try placements. Trial placements are temporary. Recheck after changing scheduling inputs."),
        ], None, None, width=430)
