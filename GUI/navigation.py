"""Section navigation for the full sidebar and compact rail."""

import flet as ft

from .controls import (
    BLUSH, CANVAS, CENTER, I, MUTED, P, RAIL, SOFT_INK, STRETCH, W, WINE, line, text,
)


# An open book with the stepped roofline of the faculty entrance.
_MARK = f"""<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <path fill="{WINE}" d="M1 7l13.8 4.8V29L1 24.2zM17.2 11.8L31 7v17.2L17.2 29z"/>
  <path fill="{WINE}" d="M5 2l11 4 11-4v3.7l-11 4-11-4z"/>
  <path fill="{RAIL}" d="M5 13l6 2v2.5l-6-2zM21 16l6-2v11.6l-6 2z"/>
</svg>""".encode()


SECTIONS = {
    "courses": ("Courses", I.MENU_BOOK_OUTLINED),
    "instructors": ("Instructors", I.GROUP_OUTLINED),
    "rooms": ("Rooms", I.MEETING_ROOM_OUTLINED),
    "assignments": ("Assignments", I.ASSIGNMENT_IND_OUTLINED),
    "validation": ("Validation", I.FACT_CHECK_OUTLINED),
    "datasets": ("Datasets", I.DATASET_OUTLINED),
}


def sidebar(active_section, navigate, *, width, height, compact):
    def item(section):
        label, icon = SECTIONS[section]
        active = active_section == section
        controls = [ft.Icon(icon, size=20, color=WINE if active else MUTED)]
        if not compact:
            controls.append(line(label, 15, WINE if active else SOFT_INK,
                                 W.W_600 if active else W.W_400))
        button = ft.Container(
            ft.Row(controls, spacing=12, tight=True),
            alignment=CENTER if compact else ft.Alignment.CENTER_LEFT,
            padding=P.symmetric(horizontal=0 if compact else 14), height=44,
            bgcolor=BLUSH if active else None, border_radius=12, ink=True,
            on_click=lambda _: navigate(section), tooltip=label if compact else None,
        )
        return ft.Semantics(content=button, selected=active, label=label if compact else None)

    brand = [ft.Image(_MARK, width=30, height=30, exclude_from_semantics=not compact,
                      semantics_label="FITE" if compact else None)]
    if not compact:
        brand.append(text("FITE", 23, WINE, W.W_700, style=ft.TextStyle(letter_spacing=-0.5)))
    heading = ft.Container(
        ft.Row(brand, tight=True, spacing=10), height=72 if height >= 640 else 56,
        alignment=CENTER if compact else ft.Alignment.CENTER_LEFT,
        padding=P.only(left=0 if compact else 28),
    )
    items = []
    for section in SECTIONS:
        if section == "datasets":
            items.append(ft.Container(ft.Divider(height=1, color="#20802443"),
                                      padding=P.symmetric(horizontal=12, vertical=10)))
        items.append(item(section))
    parts = [
        heading,
        ft.Container(ft.Column(items, spacing=4, scroll=ft.ScrollMode.AUTO),
                     padding=P.only(left=12 if compact else 16, right=12 if compact else 16,
                                    top=16 if height >= 640 else 8), expand=True),
    ]
    if not compact and height >= 675:
        parts.append(ft.Container(
            ft.Image("campus.svg", width=width, height=width * 200 / 260, opacity=0.78,
                     fit=ft.BoxFit.FILL, exclude_from_semantics=True),
            foreground_decoration=ft.BoxDecoration(gradient=ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                colors=["#00FFFFFF", CANVAS], stops=[0.78, 1],
            )),
        ))
    return ft.Container(
        ft.Column(parts, spacing=0, horizontal_alignment=STRETCH), width=width,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
            colors=[RAIL, "#FAF6F7", CANVAS], stops=[0, 0.62, 1],
        ),
    )
