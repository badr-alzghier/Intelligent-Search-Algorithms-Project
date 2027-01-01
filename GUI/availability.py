"""Editable weekly hours shared by the instructor and room forms."""

import flet as ft

from Data.common import DAYS, TIMES
from .controls import (
    BLUSH, CENTER, I, MUTED, OUTLINE, RADIUS, STRETCH, SUBTLE, SUCCESS, SUCCESS_BG,
    W, WARNING, WARNING_BG, WHITE, WINE, line, text,
)


_HOURS = [f"{start}–{end}" for start, end in zip(TIMES, TIMES[1:])]
_TIME_WIDTH = 88
_CELL_HEIGHT = 28
_AVAILABLE, _SPECIAL, _OFF = range(3)


class WeeklyEditor:
    """Edit half-open [weekday, first slot, end slot] windows without mutating input."""

    def __init__(self, availability, secondary, room=False):
        self._styles = [
            ("Available", I.CHECK_ROUNDED, WINE, BLUSH),
            ("Booked", I.BLOCK_ROUNDED, WARNING, WARNING_BG) if room else
            ("Preferred", I.STAR_ROUNDED, SUCCESS, SUCCESS_BG),
            ("Unavailable", I.REMOVE_ROUNDED, MUTED, SUBTLE),
        ]
        self._buttons = [self._button(mode) for mode in range(3)]
        self._select(_AVAILABLE)
        self._cells = {}
        rows = [self._headings()]
        for slot, hour in enumerate(_HOURS):
            row = ft.Row([line(hour, 12, MUTED, width=_TIME_WIDTH)], spacing=4)
            for day in range(len(DAYS)):
                cell = ft.Container(
                    expand=True, height=_CELL_HEIGHT, border_radius=4, ink=True, alignment=CENTER,
                    on_click=lambda _, d=day, s=slot: self._toggle(d, s),
                )
                self._cells[day, slot] = cell
                self._paint(day, slot, _OFF)
                row.controls.append(cell)
            rows.append(row)

        for mode, windows in [(_AVAILABLE, availability), (_SPECIAL, secondary)]:
            for day, start, end in windows:
                for slot in range(start, end):
                    self._paint(day, slot, mode)

        self.control = ft.Column(
            [
                ft.Row([
                    line("Weekly hours", 14, weight=W.W_600, expand=True),
                    ft.TextButton("All week", height=36, on_click=lambda _: self._fill(True),
                                  tooltip="Open every hour and keep marked times"),
                    ft.TextButton("Clear", height=36, on_click=lambda _: self._fill(False),
                                  tooltip="Remove all weekly hours"),
                ], spacing=0),
                ft.Row(self._buttons, spacing=8),
                text("Choose a status, then select an hour or a day.", 13, MUTED),
                ft.Column(rows, spacing=4, tight=True),
            ],
            spacing=8, tight=True, horizontal_alignment=STRETCH,
        )

    def _headings(self):
        row = ft.Row([line("Time", 12, MUTED, W.W_500, width=_TIME_WIDTH)], spacing=4)
        for day, name in enumerate(DAYS):
            row.controls.append(ft.Container(
                line(name[:3], 12, WINE, W.W_600),
                expand=True, height=_CELL_HEIGHT, alignment=CENTER,
                border_radius=4, ink=True, tooltip=f"Apply to all of {name}",
                on_click=lambda _, d=day: self._toggle(d),
            ))
        return row

    def _button(self, mode):
        label, icon, color, _ = self._styles[mode]
        return ft.Container(
            ft.Row([
                ft.Icon(icon, size=16, color=color),
                line(label, 13, color, W.W_500, expand=True, expand_loose=True),
            ], spacing=4, alignment=ft.MainAxisAlignment.CENTER),
            expand=True, height=36, border_radius=RADIUS, ink=True, animate=120,
            on_click=lambda _: self._select(mode),
        )

    def _select(self, mode):
        self._mode = mode
        for index, button in enumerate(self._buttons):
            label, _, color, tint = self._styles[index]
            button.bgcolor = tint if index == mode else WHITE
            button.border = ft.Border.all(1.5, color) if index == mode else ft.Border.all(1, OUTLINE)
            button.tooltip = f"{label} selected" if index == mode else f"Mark as {label.lower()}"

    def _paint(self, day, slot, mode):
        cell = self._cells[day, slot]
        if cell.data == mode:
            return
        label, icon, color, tint = self._styles[mode]
        cell.data = mode
        cell.bgcolor = tint
        cell.content = ft.Icon(icon, size=16, color=color)
        cell.tooltip = f"{DAYS[day]} {_HOURS[slot]} · {label}"

    def _toggle(self, day, slot=None):
        slots = range(len(_HOURS)) if slot is None else [slot]
        mode = self._mode
        if all(self._cells[day, s].data == mode for s in slots):
            mode = _OFF if mode == _AVAILABLE else _AVAILABLE
        for s in slots:
            self._paint(day, s, mode)

    def _fill(self, available):
        for (day, slot), cell in self._cells.items():
            if not available or cell.data == _OFF:
                self._paint(day, slot, _AVAILABLE if available else _OFF)

    def values(self):
        """Return opening hours and their preferred or booked subset."""
        def windows(modes):
            result = []
            for (day, slot), cell in sorted(self._cells.items()):
                if cell.data not in modes:
                    continue
                if result and result[-1][0] == day and result[-1][2] == slot:
                    result[-1][2] += 1
                else:
                    result.append([day, slot, slot + 1])
            return result

        return windows({_AVAILABLE, _SPECIAL}), windows({_SPECIAL})
