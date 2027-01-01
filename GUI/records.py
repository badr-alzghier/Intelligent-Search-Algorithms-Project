"""Readable, responsive rows for courses, people, rooms and assignments."""
import flet as ft

from Data import DAYS, SPECIALIZATIONS
from .controls import (
    DANGER, I, INK, LINE, MUTED, P, RADIUS, SOFT_INK, SUBTLE, SUCCESS,
    TABLE_HEADER, TABLE_PAD, W, WARNING, WINE, icon_btn, line, menu_item, popup,
)

SUBJECTS = dict(zip(SPECIALIZATIONS, ("AI", "Software", "Networks")))
COURSE_COLUMNS = [
    # Label, relative width and minimum table width for a separate column.
    ("Course", 30, 0), ("Code", 10, 900), ("Specialization", 22, 660),
    ("Year", 9, 580), ("Lecture", 10, 740), ("Practical", 10, 740), ("Groups", 8, 440),
]


def count_hours(windows):
    return sum(end - start for _, start, end in windows)


def days(windows):
    active = {day for day, _, _ in windows}
    return "Sun – Thu" if len(active) == 5 else ", ".join(DAYS[i][:3] for i in sorted(active)) or "None"


def hours(value):
    return f"{value} hr" if value == 1 else f"{value} hrs"


def identity(title, subtitle=""):
    lines = [line(title, 14, INK, W.W_600, tooltip=title)]
    if subtitle:
        lines.append(line(subtitle, 13, MUTED, tooltip=subtitle))
    return ft.Column(lines, tight=True, spacing=2)


def status(label, icon, color):
    return ft.Row([ft.Icon(icon, size=16, color=color), line(label, 13, color, W.W_500)],
                  spacing=6, tight=True)


class RecordTable:
    def __init__(self, kind, width, library, editors, open_dataset):
        self.kind, self.width = kind, width
        self.lib, self.edit, self.open_dataset = library, editors, open_dataset
        self.staff = {p["id"]: p["name"] for p in library.current["instructors"]}
        self.load = dict.fromkeys(self.staff, 0)
        for c in library.current["courses"]:
            for session in [c, *c["groups"]]:
                if session["instructor_id"]:
                    self.load[session["instructor_id"]] += 1

    def columns(self):
        # Column name, proportional width and minimum table width for visibility.
        if self.kind == "courses":
            return COURSE_COLUMNS
        if self.kind == "assignments":
            return [("Course", 36, 0), ("Lecture instructor", 26, 550),
                    ("Practicals assigned", 22, 700), ("Status", 17, 420)]
        if self.kind == "instructors":
            return [("Instructor", 32, 0), ("Role", 24, 560), ("Available days", 26, 700),
                    ("Preferred", 14, 820), ("Sessions", 12, 400)]
        if self.kind == "rooms":
            return [("Room", 31, 0), ("Type", 22, 530), ("Open days", 24, 630),
                    ("Booked", 16, 720), ("Available", 16, 400)]
        return [("Dataset", 41, 0), ("Courses", 15, 470),
                ("Instructors", 16, 590), ("Rooms", 13, 660), ("", 16, 390)]

    def cells(self, controls, action):
        visible = [
            ft.Container(control, expand=ratio, alignment=ft.Alignment.CENTER_LEFT,
                         padding=P.only(right=8))
            for (_, ratio, threshold), control in zip(self.columns(), controls)
            if self.width >= threshold
        ]
        return ft.Row([*visible, ft.Container(action, width=36)], spacing=0)

    def header(self, sort, ascending):
        arrow = I.ARROW_UPWARD_ROUNDED if ascending else I.ARROW_DOWNWARD_ROUNDED
        titles = [line(title, 13, SOFT_INK, W.W_600) for title, _, _ in self.columns()]
        titles[0] = ft.Container(
            ft.Row([titles[0], ft.Icon(arrow if ascending is not None else I.UNFOLD_MORE_ROUNDED,
                                       color=MUTED, size=16)], tight=True, spacing=6),
            on_click=sort, tooltip="Sort by name", height=TABLE_HEADER, ink=True,
        )
        return ft.Container(
            self.cells(titles, None), height=TABLE_HEADER, bgcolor=SUBTLE,
            border_radius=RADIUS, padding=P.symmetric(horizontal=TABLE_PAD),
        )

    def course_cells(self, item):
        spec = item["specialization"]
        code = item["code"]
        year = f'Year {item["year"]}'
        groups = item["groups"]
        if self.kind == "assignments":
            title = identity(item["name"], "  ·  ".join(filter(None, (code, SUBJECTS[spec], year))))
            person = self.staff.get(item["instructor_id"])
            assigned = sum(bool(g["instructor_id"]) for g in groups)
            complete = person and assigned == len(groups)
            state = (status("Assigned", I.CHECK_CIRCLE_OUTLINE_ROUNDED, SUCCESS) if complete else
                     status("Incomplete", I.ERROR_OUTLINE_ROUNDED, WARNING))
            return [title, line(person or "Unassigned", tooltip=person),
                    line(f"{assigned} of {len(groups)}"), state]

        # Fold hidden columns into the course name on narrower screens.
        lecture, practical = item["lecture_hours"], item["practical_hours"]
        details = [code, SUBJECTS[spec], year, f"{lecture}h lecture", f"{practical}h practical",
                   "1 group" if len(groups) == 1 else f"{len(groups)} groups"]
        subtitle = "  ·  ".join(value for value, (_, _, threshold) in zip(details, COURSE_COLUMNS[1:])
                               if value and self.width < threshold)
        return [
            identity(item["name"], subtitle),
            line(code or "—", 13, SOFT_INK, tooltip=code, style=ft.TextStyle(font_family="Consolas")),
            line(spec, 14, SOFT_INK, tooltip=spec),
            line(str(item["year"])), line(hours(lecture)), line(hours(practical)),
            line(str(len(groups))),
        ]

    def resource_cells(self, item):
        available = count_hours(item["availability"])
        summary = days(item["availability"])
        day_summary = line(summary, 14, SOFT_INK, tooltip=summary)
        if self.kind == "rooms":
            booked = count_hours(item["blocked"])
            title = identity(item["name"], item["type"] if self.width < 530 else f"{hours(available)} open")
            return [title, line(item["type"], color=SOFT_INK), day_summary, line(hours(booked)),
                    line(hours(available - booked))]
        sub = item["role"] if self.width < 560 else f"{hours(available)} available"
        return [identity(item["name"], sub), line(item["role"], color=SOFT_INK), day_summary,
                line(hours(count_hours(item["preferences"]))), line(str(self.load[item["id"]]))]

    def dataset_cells(self, item, active):
        state = (status("Current", I.CHECK_ROUNDED, WINE) if active else
                 line("Open", 14, WINE, W.W_600))
        title = identity(item["name"])
        return [title, *[line(str(len(item[k]))) for k in ("courses", "instructors", "rooms")], state]

    def row(self, item, height):
        actions = []
        if self.kind == "datasets":
            active = self.lib.current["id"] == item["id"]
            contents = self.dataset_cells(item, active)
            def click(_):
                self.open_dataset(item["id"])
            actions.append(menu_item("Open", click, I.FOLDER_OPEN_OUTLINED))
            if active:
                actions.append(menu_item("Rename", lambda _: self.edit.dataset(rename=True),
                                         I.EDIT_OUTLINED))
            actions.append(menu_item("Duplicate", lambda _: self.edit.dataset(item),
                                     I.CONTENT_COPY_ROUNDED))
        elif self.kind in ("courses", "assignments"):
            contents = self.course_cells(item)
            def click(_):
                if self.kind == "assignments":
                    self.edit.assignments(item)
                else:
                    self.edit.course(item)
            actions.extend([
                menu_item("Edit course", lambda _: self.edit.course(item), I.EDIT_OUTLINED),
                menu_item("Assign instructors", lambda _: self.edit.assignments(item),
                          I.ASSIGNMENT_IND_OUTLINED),
            ])
        else:
            contents = self.resource_cells(item)
            def click(_):
                self.edit.resource(self.kind, item)
            actions.append(menu_item("Edit", click, I.EDIT_OUTLINED))
        if self.kind != "assignments" and (self.kind != "datasets" or len(self.lib.datasets) > 1):
            actions.append(menu_item("Delete", lambda _: self.edit.delete(self.kind, item),
                                     I.DELETE_OUTLINE_ROUNDED, DANGER))
        button = (icon_btn(I.EDIT_OUTLINED, "Edit assignments", click) if self.kind == "assignments"
                  else popup(actions, "Actions for " + item["name"], width=36, height=36))
        return ft.Container(
            self.cells(contents, button), height=height, padding=P.symmetric(horizontal=TABLE_PAD),
            on_click=click, ink=True,
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        )
