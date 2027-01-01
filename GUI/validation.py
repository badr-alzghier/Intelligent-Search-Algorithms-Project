"""Dataset checks and temporary, manually selected placements."""

import flet as ft

from Algorithms.timetable import InvalidInputs, Timetable
from Data.common import DAYS, SLOTS_PER_DAY, TIMES
from .controls import (
    DANGER, I, LINE, MUTED, P, RADIUS, SOFT_INK, STRETCH, SUBTLE, SUCCESS, TABLE_HEADER,
    TABLE_PAD, W, WARNING, heading, line, panel_title, primary, select, text,
)
from .records import SUBJECTS, identity


class ValidationView:
    """Keep distinct check results for each open dataset, outside the saved catalog."""

    def __init__(self, library, editors, render):
        self.lib, self.edit, self.render = library, editors, render
        self._reports = {}

    def check(self):
        data = self.lib.current
        try:
            table = Timetable(data)
        except InvalidInputs as error:
            table, issues = None, error.issues
        else:
            issues = table.availability_issues()
        # Library publishes a new snapshot on save, leaving older snapshots intact.
        self._reports[data["id"]] = (data, table, issues)

    @property
    def outdated(self):
        data = self.lib.current
        report = self._reports.get(data["id"])
        if not report:
            return False
        previous, table, _ = report
        if table is not None:
            return table.is_outdated(data)
        return any(previous[key] != data[key] for key in ("courses", "instructors", "rooms"))

    def after_save(self):
        for key in self._reports.keys() - {d["id"] for d in self.lib.datasets}:
            del self._reports[key]

    def room_uses(self, room_id):
        report = self._reports.get(self.lib.current["id"])
        if not report or self.outdated:
            return []
        _, table, issues = report
        if issues:
            return []
        return [table.sessions[key].title for key, choice in table.placements.items()
                if choice.room_id == room_id]

    def _fix(self, issue):
        kind = issue.kind
        entries = self.lib.current["courses" if kind == "assignments" else kind]
        record = next((r for r in entries if r["id"] == issue.record_id), None)
        if kind == "assignments":
            self.edit.assignments(record)
        elif kind == "courses":
            self.edit.course(record)
        else:
            self.edit.resource(kind, record, default_type=issue.room_type)

    def _issue_row(self, issue):
        label = "Edit" if issue.record_id else "Add " + (issue.room_type or issue.kind[:-1]).lower()
        return ft.Container(
            ft.Row([
                ft.Container(panel_title(issue.title, issue.message), expand=True),
                ft.TextButton(label, on_click=lambda _: self._fix(issue)),
            ], spacing=16),
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
            padding=P.symmetric(horizontal=TABLE_PAD, vertical=10),
        )

    def _place(self, table, session, teacher):
        data = self.lib.current
        rooms = [(r["id"], r["name"]) for r in data["rooms"] if r["type"] == session.room_type]
        hours = "   ·   ".join(f"{DAYS[d][:3]} {TIMES[a]}–{TIMES[b]}"
                               for d, a, b in teacher["availability"])
        day = select("Day", 0, enumerate(DAYS), expand=True)
        starts = [(i, f"{TIMES[i]} – {TIMES[i + session.hours]}")
                  for i in range(SLOTS_PER_DAY - session.hours + 1)]
        start = select("Time", 0, starts, expand=True)
        room = select(session.room_type, rooms[0][0], rooms)

        def place():
            if table.is_outdated(self.lib.current):
                raise ValueError("The inputs changed. Close this form and recheck the dataset.")
            table.place(session.key, int(day.value), int(start.value), room.value)
            self.render()

        self.edit.dialog("Check placement", [
            panel_title(session.title, f'{teacher["name"]}  ·  {session.hours} hours'),
            panel_title("Instructor availability", hours),
            ft.Row([day, start], spacing=12), room,
            text("A valid placement stays in this trial until you undo it, change inputs or close the app.",
                 13, MUTED),
        ], "Check and place", place, width=450)

    def _sessions(self, table):
        data = self.lib.current
        courses = {c["id"]: c for c in data["courses"]}
        people = {p["id"]: p for p in data["instructors"]}
        rooms = {r["id"]: r["name"] for r in data["rooms"]}

        def undo(key):
            table.remove(key)
            self.render()

        for key, session in table.sessions.items():
            course = courses[key[0]]
            teacher = people[session.instructor_id]
            spec = SUBJECTS[course["specialization"]]
            item = identity(session.title,
                            f'{spec} {course["year"]}  ·  {teacher["name"]}  ·  {session.hours} hrs')
            item.expand = True
            cells = [item]
            if key in table.placements:
                choice = table.placements[key]
                when = f"{DAYS[choice.day][:3]}  {TIMES[choice.start]}–{TIMES[choice.end]}"
                placement = identity(rooms[choice.room_id], when)
                placement.width = 150
                cells.extend([placement, ft.TextButton("Undo", on_click=lambda _, k=key: undo(k))])
            else:
                cells.append(ft.TextButton(
                    "Place", on_click=lambda _, s=session, t=teacher: self._place(table, s, t),
                ))
            yield ft.Container(ft.Row(cells, spacing=16), height=60,
                               border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
                               padding=P.symmetric(horizontal=TABLE_PAD))

    def view(self, gap):
        data = self.lib.current
        if data["id"] not in self._reports:
            self.check()
        _, table, issues = self._reports[data["id"]]
        stale = self.outdated

        def recheck(_):
            self.check()
            self.render()

        header = [heading("Validation")]
        if stale or issues:
            header.append(primary("Recheck inputs", recheck, I.REFRESH_ROUNDED))
        if stale:
            icon, color = I.UPDATE_ROUNDED, WARNING
            title = "Results are outdated"
            detail = "Scheduling inputs changed. Recheck to start a new trial."
        elif issues:
            icon, color = I.ERROR_OUTLINE_ROUNDED, DANGER
            title = "1 input issue" if len(issues) == 1 else f"{len(issues)} input issues"
            detail = "Your draft is saved. Fix the issues below before placing sessions."
        else:
            icon, color = I.TASK_ALT_ROUNDED, SUCCESS
            title = "Timetable complete" if table.complete else "Input checks passed"
            detail = ("Every required session has a valid placement." if table.complete else
                      "Each session fits on its own. Place sessions to check for conflicts.")
        status = ft.Row([
            ft.Icon(icon, size=20, color=color),
            ft.Column([text(title, 14, weight=W.W_600), text(detail, 13, MUTED)],
                      tight=True, spacing=2, expand=True),
        ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.START)
        controls = [ft.Row(header, height=40), status]
        if not stale:
            if issues:
                label, count = "Entries to review", ""
                rows = [self._issue_row(issue) for issue in issues]
            else:
                label = "Trial placements"
                count = f"{len(table.placements)} of {len(table.sessions)} placed"
                rows = list(self._sessions(table))
            table_header = ft.Container(
                ft.Row([line(label, 13, SOFT_INK, W.W_500, expand=True), line(count, 13, MUTED)]),
                height=TABLE_HEADER, bgcolor=SUBTLE, border_radius=RADIUS,
                padding=P.symmetric(horizontal=TABLE_PAD),
            )
            listing = ft.ListView(rows, expand=True, spacing=0, padding=0,
                                  key=f'checks-{data["id"]}-{bool(issues)}')
            controls.append(ft.Column([table_header, listing], expand=True, spacing=0,
                                      horizontal_alignment=STRETCH))
        return ft.Column(controls, horizontal_alignment=STRETCH, spacing=gap)
