"""Dataset checks and temporary, manually selected placements."""

import flet as ft

from Algorithms.timetable import InvalidInputs, Timetable
from Data.common import DAYS, SLOTS_PER_DAY, TIMES
from .controls import (
    BLUSH, CENTER, DANGER, I, INK, LINE, MUTED, P, STRETCH, SUBTLE, W, WHITE,
    line, panel_title, primary, select, text,
)
from .records import SUBJECTS, identity, subject_icon, symbol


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
                ft.TextButton(label, icon=I.EDIT_OUTLINED if issue.record_id else I.ADD_ROUNDED,
                              on_click=lambda _: self._fix(issue)),
            ], spacing=16),
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
            padding=P.symmetric(horizontal=20, vertical=14),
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
            spec, ink, tint = SUBJECTS[course["specialization"]]
            item = identity(symbol(subject_icon(course), ink, tint), session.title,
                            f'{spec} {course["year"]}  ·  {teacher["name"]}  ·  {session.hours} hrs')
            item.expand = True
            cells = [item]
            if key in table.placements:
                choice = table.placements[key]
                cells.extend([
                    ft.Column([
                        line(rooms[choice.room_id], 14, weight=W.W_600, tooltip=rooms[choice.room_id]),
                        line(f"{DAYS[choice.day][:3]}  {TIMES[choice.start]}–{TIMES[choice.end]}",
                             12, MUTED),
                    ], width=150, tight=True, spacing=3),
                    ft.TextButton("Undo", icon=I.UNDO_ROUNDED,
                                  on_click=lambda _, k=key: undo(k)),
                ])
            else:
                cells.append(ft.TextButton("Place", icon=I.ADD_ROUNDED,
                             on_click=lambda _, s=session, t=teacher: self._place(table, s, t)))
            yield ft.Container(ft.Row(cells, spacing=14), height=68,
                               border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
                               padding=P.symmetric(horizontal=20))

    def view(self, gap):
        data = self.lib.current
        if data["id"] not in self._reports:
            self.check()
        _, table, issues = self._reports[data["id"]]
        stale = self.outdated

        def recheck(_):
            self.check()
            self.render()

        header = [line("Validation", 33, INK, W.W_700, expand=True,
                       style=ft.TextStyle(letter_spacing=-0.9))]
        if stale or issues:
            header.append(primary("Recheck inputs", recheck, I.REFRESH_ROUNDED))
        if stale:
            icon, color, tint = I.UPDATE_ROUNDED, "#92451E", "#FBE7DB"
            title = "Results are outdated"
            detail = "Scheduling inputs changed. Recheck to start a new trial with the current data."
        elif issues:
            icon, color, tint = I.ERROR_OUTLINE_ROUNDED, DANGER, BLUSH
            title = "1 input issue" if len(issues) == 1 else f"{len(issues)} input issues"
            detail = "Your draft is saved. Correct these entries before placing sessions."
        else:
            icon, color, tint = I.TASK_ALT_ROUNDED, "#216550", "#E1F2EA"
            title = "Timetable complete" if table.complete else "Input checks passed"
            detail = ("Every required session has one valid placement." if table.complete else
                      "Each session fits individually. Place sessions below to check for conflicts.")
        banner = ft.Container(
            ft.Row([
                ft.Container(ft.Icon(icon, size=25, color=color), width=44, height=44,
                             alignment=CENTER, bgcolor=tint, border_radius=14),
                ft.Column([text(title, 16, weight=W.W_600), text(detail, 13, MUTED)],
                          tight=True, spacing=4, expand=True),
            ], spacing=14),
            padding=18, border_radius=16, bgcolor=WHITE, border=ft.Border.all(1, LINE),
        )
        controls = [ft.Row(header, height=46), banner]
        if not stale:
            if issues:
                label, count = "Entries to review", ""
                rows = [self._issue_row(issue) for issue in issues]
            else:
                label = "Trial placements"
                count = f"{len(table.placements)} of {len(table.sessions)} placed"
                rows = list(self._sessions(table))
            heading = ft.Container(ft.Row([
                line(label, 14, weight=W.W_600, expand=True), line(count, 13, MUTED),
            ]), height=46, bgcolor=SUBTLE, padding=P.symmetric(horizontal=20))
            controls.append(ft.Container(
                ft.Column([heading, ft.ListView(rows, expand=True, spacing=0, padding=0,
                                                key=f'checks-{data["id"]}-{bool(issues)}')],
                          spacing=0, horizontal_alignment=STRETCH),
                border=ft.Border.all(1, LINE), border_radius=18, bgcolor=WHITE, expand=True,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            ))
        return ft.Column(controls, horizontal_alignment=STRETCH, spacing=gap)
