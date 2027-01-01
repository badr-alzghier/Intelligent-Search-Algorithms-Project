"""Editable weekly hours shared by the instructor and room forms."""

import flet as ft

from Data.common import DAYS, TIMES


_WINE = "#7A193B"
_MUTED = "#756970"
_HOURS = [f"{start}–{end}" for start, end in zip(TIMES, TIMES[1:])]
_AVAILABLE, _SPECIAL, _OFF = range(3)


class WeeklyEditor:
    """Edit half-open [weekday, first slot, end slot] windows without mutating input."""

    def __init__(self, availability, secondary, room=False):
        self._styles = [
            ("Available", ft.Icons.CHECK_ROUNDED, _WINE, "#F8E8ED"),
            ("Booked", ft.Icons.BLOCK_ROUNDED, "#92451E", "#FBE7DB") if room else
            ("Preferred", ft.Icons.STAR_ROUNDED, "#206854", "#DCF2E9"),
            ("Unavailable", ft.Icons.REMOVE_ROUNDED, "#726A70", "#F1EFEF"),
        ]
        self._buttons = [self._button(mode) for mode in range(3)]
        self._select(_AVAILABLE)
        self._cells = {}
        rows = [self._headings()]
        for slot, hour in enumerate(_HOURS):
            row = ft.Row([ft.Text(hour, size=11.5, width=82, color=_MUTED)], spacing=4)
            for day in range(len(DAYS)):
                cell = ft.Container(
                    expand=True, height=25, border_radius=6, ink=True,
                    alignment=ft.Alignment.CENTER,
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
                    ft.Text("Weekly hours", expand=True, size=15, color="#2D2328",
                            weight=ft.FontWeight.W_600),
                    ft.TextButton("All week", height=32, on_click=lambda _: self._fill(True),
                                  tooltip="Open every hour and keep marked times"),
                    ft.TextButton("Clear", height=32, on_click=lambda _: self._fill(False),
                                  tooltip="Remove all weekly hours"),
                ], spacing=0),
                ft.Row(self._buttons, spacing=4),
                ft.Text("Choose a status, then select an hour or a day.", size=12, color=_MUTED),
                ft.Column(rows, spacing=4, tight=True),
            ],
            spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _headings(self):
        row = ft.Row([ft.Text("Time", size=12, color=_MUTED, width=82)], spacing=4)
        for day, name in enumerate(DAYS):
            row.controls.append(ft.Container(
                ft.Text(name[:3], size=12, weight=ft.FontWeight.W_600, color=_WINE),
                expand=True, height=25, alignment=ft.Alignment.CENTER,
                border_radius=6, ink=True, tooltip=f"Apply to all of {name}",
                on_click=lambda _, d=day: self._toggle(d),
            ))
        return row

    def _button(self, mode):
        label, icon, color, _ = self._styles[mode]
        return ft.Container(
            ft.Row([
                ft.Icon(icon, size=14, color=color),
                ft.Text(label, size=12, color=color, weight=ft.FontWeight.W_500,
                        expand=True, expand_loose=True, no_wrap=True),
            ], spacing=3, alignment=ft.MainAxisAlignment.CENTER),
            expand=True, height=34, border_radius=18, ink=True, animate=120,
            on_click=lambda _: self._select(mode),
        )

    def _select(self, mode):
        self._mode = mode
        for index, button in enumerate(self._buttons):
            label, _, color, tint = self._styles[index]
            button.bgcolor = tint if index == mode else "#FFFFFF"
            button.border = ft.Border.all(1.5 if index == mode else 1,
                                          color if index == mode else "#E9E3E4")
            button.tooltip = f"{label} selected" if index == mode else f"Mark as {label.lower()}"

    def _paint(self, day, slot, mode):
        cell = self._cells[day, slot]
        if cell.data == mode:
            return
        label, icon, color, tint = self._styles[mode]
        cell.data = mode
        cell.bgcolor = tint
        cell.content = ft.Icon(icon, size=14, color=color)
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
