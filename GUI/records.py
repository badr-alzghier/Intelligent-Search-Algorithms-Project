"""Readable, responsive rows for courses, people, rooms and assignments."""
import flet as ft

from Data import DAYS, SPECIALIZATIONS
from .controls import (
    BLUSH, CENTER, DANGER, I, INK, LINE, MUTED, P, SUBTLE, W, WINE,
    icon_btn, line, menu_item, pill, popup,
)

# Keep the subject colors consistent across course and assignment lists.
SUBJECTS = {
    SPECIALIZATIONS[0]: ("AI", "#8A3050", "#F8E8ED"),
    SPECIALIZATIONS[1]: ("Software", "#62518D", "#F0EBF9"),
    SPECIALIZATIONS[2]: ("Networks", "#276760", "#E1F2EF"),
}


def subject_icon(course):
    name = course["name"].casefold()
    icons = [
        ("search", I.ACCOUNT_TREE_OUTLINED), ("architecture", I.LAYERS_OUTLINED),
        ("networks", I.HUB_OUTLINED), ("learning", I.PSYCHOLOGY_OUTLINED),
        ("database", I.STORAGE_ROUNDED), ("cloud", I.CLOUD_OUTLINED),
        ("knowledge", I.BUBBLE_CHART_OUTLINED), ("requirements", I.LIST_ALT_ROUNDED),
        ("security", I.SECURITY_OUTLINED), ("vision", I.VISIBILITY_OUTLINED),
        ("testing", I.CODE_ROUNDED), ("distributed", I.LAN_OUTLINED),
    ]
    return next((icon for word, icon in icons if word in name), I.MENU_BOOK_ROUNDED)


def count_hours(windows):
    return sum(end - start for _, start, end in windows)


def days(windows):
    active = {day for day, _, _ in windows}
    return "Sun – Thu" if len(active) == 5 else ", ".join(DAYS[i][:3] for i in sorted(active)) or "None"


def hours(value):
    return f"{value} hr" if value == 1 else f"{value} hrs"


def symbol(icon, fg=WINE, bg=BLUSH, circle=False):
    return ft.Container(
        line(icon, 14, fg, W.W_600) if isinstance(icon, str) else ft.Icon(icon, color=fg, size=21),
        alignment=CENTER, width=40, height=40, bgcolor=bg, border_radius=20 if circle else 12,
    )


def identity(mark, title, subtitle):
    return ft.Row([
        mark, ft.Column([
            line(title, 14, INK, W.W_600, tooltip=title),
            line(subtitle, 12, MUTED),
        ], tight=True, spacing=3, expand=True),
    ], spacing=13)


class RecordTable:
    def __init__(self, kind, width, library, editors, open_dataset):
        self.kind, self.width = kind, width
        self.lib, self.edit, self.open_dataset = library, editors, open_dataset
        self.pad = 22 if width >= 820 else 13
        self.staff = {p["id"]: p["name"] for p in library.current["instructors"]}
        self.load = dict.fromkeys(self.staff, 0)
        for c in library.current["courses"]:
            for session in [c, *c["groups"]]:
                if session["instructor_id"]:
                    self.load[session["instructor_id"]] += 1

    def columns(self):
        # Column name, proportional width and minimum table width for visibility.
        if self.kind == "courses":
            return [("Course", 34, 0), ("Specialization", 24, 680), ("Year", 10, 585),
                    ("Lecture", 11, 790), ("Practical", 11, 790), ("Groups", 9, 440)]
        if self.kind == "assignments":
            return [("Course", 38, 0), ("Lecture instructor", 27, 600),
                    ("Practicals assigned", 23, 740), ("Status", 17, 420)]
        if self.kind == "instructors":
            return [("Instructor", 32, 0), ("Role", 24, 560), ("Available days", 26, 780),
                    ("Preferred", 14, 890), ("Sessions", 12, 400)]
        if self.kind == "rooms":
            return [("Room", 31, 0), ("Type", 22, 530), ("Open days", 24, 700),
                    ("Booked", 16, 760), ("Available", 16, 400)]
        return [("Dataset", 41, 0), ("Courses", 15, 470),
                ("Instructors", 16, 620), ("Rooms", 13, 700), ("", 16, 390)]

    def cells(self, controls, action):
        visible = [
            ft.Container(control, expand=ratio, alignment=ft.Alignment.CENTER_LEFT,
                         padding=P.only(right=5))
            for (_, ratio, threshold), control in zip(self.columns(), controls)
            if self.width >= threshold
        ]
        return ft.Row([*visible, ft.Container(action, width=36)], spacing=0)

    def header(self, sort, ascending):
        arrow = I.ARROW_UPWARD_ROUNDED if ascending else I.ARROW_DOWNWARD_ROUNDED
        titles = [line(title, 12.5, MUTED, W.W_500) for title, _, _ in self.columns()]
        titles[0] = ft.Container(
            ft.Row([titles[0], ft.Icon(arrow if ascending is not None else I.UNFOLD_MORE_ROUNDED,
                                       color=MUTED, size=16)], tight=True, spacing=6),
            on_click=sort, tooltip="Sort by name", border_radius=6,
        )
        return ft.Container(
            self.cells(titles, None), height=46, bgcolor=SUBTLE,
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
            padding=P.symmetric(horizontal=self.pad),
        )

    def course_cells(self, item):
        spec = item["specialization"]
        short, fg, bg = SUBJECTS[spec]
        year = f'Year {item["year"]}'
        subtitle = item["code"] or year
        if self.width < 680 or self.kind == "assignments":
            subtitle = "  ·  ".join(filter(None, (item["code"], short, year)))
        mark = symbol(subject_icon(item), fg, bg)
        title = identity(mark, item["name"], subtitle)
        groups = item["groups"]
        if self.kind == "assignments":
            person = self.staff.get(item["instructor_id"])
            assigned = sum(bool(g["instructor_id"]) for g in groups)
            complete = person and assigned == len(groups)
            status = pill("Assigned", "#276760", "#E1F2EF") if complete else pill("Incomplete")
            return [title, line(person or "Unassigned"), line(f"{assigned} of {len(groups)}"), status]
        group_count = ft.Row([ft.Icon(I.GROUP_OUTLINED, size=17, color=MUTED),
                              line(str(len(groups)))], spacing=6)
        return [title, pill(spec if self.width >= 880 else short, fg, bg), line(year),
                line(hours(item["lecture_hours"])), line(hours(item["practical_hours"])), group_count]

    def resource_cells(self, item):
        available = count_hours(item["availability"])
        day_summary = line(days(item["availability"]), 13, MUTED)
        if self.kind == "rooms":
            lab = item["type"] == "Lab"
            icon = I.SCIENCE_OUTLINED if lab else I.SCHOOL_OUTLINED
            booked = count_hours(item["blocked"])
            title = identity(symbol(icon), item["name"],
                             item["type"] if self.width < 530 else f"{hours(available)} open")
            return [title, pill(item["type"]), day_summary, line(hours(booked)),
                    line(hours(available - booked))]
        initials = "".join(s[0] for s in item["name"].removeprefix("Dr. ").split()[:2])
        prof = item["role"] == "Professor"
        fg, bg = (WINE, BLUSH) if prof else ("#276760", "#E1F2EF")
        mark = symbol(initials.upper(), fg, bg, circle=True)
        sub = item["role"] if self.width < 560 else f"{hours(available)} available"
        return [identity(mark, item["name"], sub), pill(item["role"], fg, bg), day_summary,
                line(hours(count_hours(item["preferences"]))), line(str(self.load[item["id"]]))]

    def dataset_cells(self, item, active):
        status = pill("Current") if active else line("Open", 13, WINE, W.W_600)
        title = identity(symbol(I.FOLDER_OPEN_OUTLINED if active else I.FOLDER_OUTLINED),
                         item["name"], "Current dataset" if active else "Saved locally")
        return [title, *[line(str(len(item[k]))) for k in ("courses", "instructors", "rooms")], status]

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
            self.cells(contents, button), height=height, padding=P.symmetric(horizontal=self.pad),
            on_click=click, ink=True,
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        )
