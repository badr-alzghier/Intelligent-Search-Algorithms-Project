"""Section navigation for the full sidebar and compact rail."""

import flet as ft

from .controls import CENTER, I, P, RAIL, STRETCH, W, WHITE, WINE, line, text


SECTIONS = {
    "courses": ("Courses", I.MENU_BOOK_ROUNDED),
    "instructors": ("Instructors", I.PEOPLE_OUTLINE_ROUNDED),
    "rooms": ("Rooms", I.MEETING_ROOM_OUTLINED),
    "assignments": ("Assignments", I.ASSIGNMENT_IND_OUTLINED),
    "validation": ("Validation", I.FACT_CHECK_OUTLINED),
    "datasets": ("Datasets", I.STORAGE_ROUNDED),
}


def sidebar(active_section, navigate, *, width, height, compact):
    def item(section):
        label, icon = SECTIONS[section]
        active = active_section == section
        color = WINE if active else "#F9E8ED"
        controls = [ft.Icon(icon, size=21, color=color)]
        if not compact:
            controls.append(line(label, 15, color, W.W_600 if active else W.W_500))
        return ft.Container(
            ft.Row(controls, spacing=14), height=47, padding=P.symmetric(horizontal=16),
            bgcolor="#FFF5F4" if active else None, border_radius=14, ink=True,
            on_click=lambda _: navigate(section), tooltip=label if compact else None,
        )

    heading = ft.Container(
        text("FITE", 17 if compact else 29, WHITE, W.W_700,
             style=ft.TextStyle(letter_spacing=1.2)),
        alignment=CENTER if compact else ft.Alignment.CENTER_LEFT,
        padding=P.only(left=0 if compact else 32),
        height=94 if height >= 630 else 68,
    )
    items = []
    if not compact and height >= 600:
        items.append(ft.Container(
            text("WORKSPACE", 10.5, "#E4B3C4", W.W_600, style=ft.TextStyle(letter_spacing=1.6)),
            padding=P.only(left=16, top=18, bottom=8)))
    for section in SECTIONS:
        if section == "datasets":
            items.append(ft.Container(ft.Divider(height=1, color="#40FFF1ED"),
                                      padding=P.symmetric(horizontal=11, vertical=13)))
        items.append(item(section))
    parts = [
        heading,
        ft.Container(ft.Column(items, spacing=6, scroll=ft.ScrollMode.AUTO),
                     padding=P.symmetric(horizontal=10 if compact else 16), expand=True),
    ]
    if not compact and height >= 675:
        parts.append(ft.Image("campus.svg", width=width, opacity=0.82,
                              height=width * 200 / 260, fit=ft.BoxFit.FILL,
                              exclude_from_semantics=True))
    return ft.Container(ft.Column(parts, spacing=0, horizontal_alignment=STRETCH),
                        bgcolor=RAIL, width=width)
