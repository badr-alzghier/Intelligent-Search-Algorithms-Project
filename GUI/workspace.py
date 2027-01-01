"""Manage the active dataset, filters, pagination and workspace layout."""

import flet as ft

from Data import SPECIALIZATIONS
from .controls import (
    BLUSH, CENTER, I, INK, MUTED, OUTLINE, P, RADIUS, SOFT_INK, STRETCH,
    TABLE_HEADER, TABLE_PAD, W, WHITE, WINE, empty_state, heading, icon_btn, line,
    input_border, menu_item, popup, primary, text,
)
from .editors import Editors
from .navigation import SECTIONS, sidebar
from .records import RecordTable
from .validation import ValidationView


TITLE_HEIGHT = 40
TOOLBAR_HEIGHT = 40
FOOTER_HEIGHT = 52


class Workspace:
    def __init__(self, page, library):
        self.page, self.lib = page, library
        self.edit = Editors(page, library, self.refresh,
                            room_uses=lambda room: self.validation.room_uses(room))
        self.validation = ValidationView(library, self.edit, self.render)
        self.root = ft.Row(expand=True, spacing=0, vertical_alignment=STRETCH)
        self.kind = "courses"
        self.reset()
        self.render()
        page.on_resize = lambda _: self.render()
        page.add(self.root)

    def reset(self):
        self.query = ""
        self.filters = {}
        self.index = 0
        self.ascending = None

    def go(self, section):
        self.kind = section
        self.reset()
        self.render()

    def refresh(self, message, reveal=None, navigate=None):
        self.validation.after_save()
        if navigate:
            self.go(navigate)
        elif self.kind == "validation":
            self.validation.check()
            self.render()
        else:
            if reveal and not any(r["id"] == reveal for r in self.filtered()):
                self.reset()
            if reveal:
                rows = self.filtered()
                self.index = next(i for i, row in enumerate(rows) if row["id"] == reveal) // self.limit
            self.render()
        self.page.show_dialog(ft.SnackBar(
            text(message, 14, WHITE), bgcolor=INK, duration=1700,
            behavior=ft.SnackBarBehavior.FLOATING, width=min(self.width - 36, 290),
            shape=ft.RoundedRectangleBorder(radius=RADIUS),
        ))

    def open_dataset(self, key):
        if key != self.lib.current["id"]:
            try:
                self.lib.switch(key)
            except (ValueError, OSError) as exc:
                self.edit.dialog("Cannot open dataset", [text(str(exc))], None, None)
                return
        self.go("courses")

    def top_bar(self):
        stale = self.validation.outdated and self.kind != "validation"
        items = [
            menu_item(d["name"], lambda _, k=d["id"]: self.open_dataset(k),
                      I.CHECK_ROUNDED if d["id"] == self.lib.current["id"] else I.FOLDER_OUTLINED)
            for d in self.lib.datasets
        ]
        items += [
            menu_item("New dataset", lambda _: self.edit.dataset(), I.ADD_ROUNDED, WINE),
            menu_item("Manage datasets", lambda _: self.go("datasets"), I.DATASET_OUTLINED),
        ]
        switcher = ft.Container(
            ft.Row([
                ft.Icon(I.FOLDER_OPEN_OUTLINED, size=19, color=SOFT_INK),
                line(self.lib.current["name"], 14, SOFT_INK, W.W_600,
                     expand=True, expand_loose=True),
                ft.Icon(I.KEYBOARD_ARROW_DOWN_ROUNDED, size=18, color=MUTED),
            ], spacing=8, tight=True),
            height=40, max_width=min(360, self.body_width - (360 if stale else 200)),
        )
        controls = [popup(items, "Switch dataset", switcher), ft.Container(expand=True)]
        if stale:
            controls.append(ft.TextButton("Checks outdated", icon=I.UPDATE_ROUNDED,
                                          on_click=lambda _: self.go("validation")))
        if self.body_width >= 560:
            controls.extend([
                ft.Icon(I.CHECK_CIRCLE_OUTLINE_ROUNDED, size=16, color=MUTED),
                line("Saved locally", 13, MUTED),
                ft.Container(width=4),
            ])
        controls.append(icon_btn(I.HELP_OUTLINE_ROUNDED, "Help", lambda _: self.edit.help(), size=21))
        return ft.Container(
            ft.Row(controls, spacing=8), height=self.bar_height,
            padding=P.only(left=self.gutter, right=self.gutter - 8),
        )

    def add_button(self):
        if self.kind == "datasets":
            return primary("New dataset", lambda _: self.edit.dataset(), I.ADD_ROUNDED)
        if self.kind == "assignments":
            return ft.TextButton("Add instructor", icon=I.PERSON_ADD_OUTLINED,
                                 on_click=lambda _: self.add_instructor(), height=40)
        kind = self.kind
        def add(_):
            if kind == "courses":
                self.edit.course()
            else:
                self.edit.resource(kind)
        return primary("Add " + kind[:-1], add, I.ADD_ROUNDED)

    def add_instructor(self):
        self.go("instructors")
        self.edit.resource("instructors")

    def records(self):
        if self.kind == "datasets":
            return self.lib.datasets
        return self.lib.current["courses" if self.kind == "assignments" else self.kind]

    def filtered(self):
        rows = self.records()
        search = self.query.strip().casefold()
        if search:
            rows = [r for r in rows if any(search in r.get(k, "").casefold()
                    for k in ("name", "code", "specialization", "role", "type"))]
        for key, value in self.filters.items():
            if key == "status":
                rows = [r for r in rows if all(s["instructor_id"] for s in [r, *r["groups"]])
                        == (value == "Assigned")]
            else:
                rows = [r for r in rows if r[key] == value]
        if self.ascending is not None:
            rows = sorted(rows, key=lambda r: r["name"].casefold(), reverse=not self.ascending)
        return rows

    def sort(self, _):
        self.ascending = not self.ascending
        self.show_page(0)

    def filter(self, key=None, value=None):
        if key is None:
            self.filters.clear()
        elif value is None:
            self.filters.pop(key, None)
        else:
            self.filters[key] = value
        self.filter_box.content = self.filter_controls()
        self.show_page(0)

    def filter_menu(self, key, title, values, min_width):
        selected = self.filters.get(key)
        options = [(None, title), *values]
        label = dict(options)[selected]
        items = [menu_item(name, lambda _, v=v: self.filter(key, v),
                           I.CHECK_ROUNDED if v == selected else None, WINE if v == selected else INK)
                 for v, name in options]
        shown = ft.Container(
            ft.Row([
                line(label, 14, WINE if selected else SOFT_INK, W.W_500),
                ft.Icon(I.KEYBOARD_ARROW_DOWN_ROUNDED, color=MUTED, size=17),
            ], tight=True, spacing=8, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            padding=P.symmetric(horizontal=12), bgcolor=BLUSH if selected else WHITE,
            border_radius=RADIUS, border=ft.Border.all(1, BLUSH if selected else OUTLINE),
            height=TOOLBAR_HEIGHT, min_width=min_width,
        )
        return popup(items, title, shown)

    def filter_controls(self):
        menus = []
        if self.filters:
            menus.append(ft.TextButton("Clear filters", height=TOOLBAR_HEIGHT,
                                       on_click=lambda _: self.filter()))
        if self.kind in ("courses", "assignments"):
            menus.append(self.filter_menu("year", "All years", [(4, "Year 4"), (5, "Year 5")], 112))
            if self.kind == "courses":
                menus.append(self.filter_menu("specialization", "All specializations",
                                              [(s, s) for s in SPECIALIZATIONS], 178))
            else:
                menus.append(self.filter_menu("status", "All statuses",
                                              [(s, s) for s in ("Assigned", "Incomplete")], 145))
        elif self.kind == "instructors":
            menus.append(self.filter_menu("role", "All roles",
                                          [(s, s) for s in ("Professor", "Teaching engineer")], 142))
        elif self.kind == "rooms":
            menus.append(self.filter_menu("type", "All types",
                                          [(s, s) for s in ("Lecture hall", "Lab")], 142))
        return ft.Row(menus, tight=True, spacing=8, scroll=ft.ScrollMode.AUTO if self.stacked else None)

    def toolbar(self):
        def changed(_):
            self.query = search.value or ""
            clear.visible = bool(self.query)
            self.show_page(0)

        def clear_query(_):
            search.value = ""
            changed(None)

        clear = icon_btn(I.CLOSE_ROUNDED, "Clear search", clear_query)
        clear.visible = bool(self.query)
        noun = "courses" if self.kind == "assignments" else self.kind
        search = ft.TextField(
            hint_text="Search " + noun, value=self.query, height=TOOLBAR_HEIGHT,
            text_size=14, dense=True, border=input_border(),
            content_padding=P.symmetric(vertical=8, horizontal=12),
            on_change=changed, prefix_icon=ft.Icon(I.SEARCH_ROUNDED, size=20, color=MUTED),
            suffix_icon=clear, expand=not self.stacked, expand_loose=True,
            max_width=None if self.stacked else 320,
        )
        self.filter_box = ft.Container(self.filter_controls())
        if self.kind == "datasets":
            return ft.Row([search], height=TOOLBAR_HEIGHT)
        if self.stacked:
            return ft.Column([search, self.filter_box], spacing=8, horizontal_alignment=STRETCH)
        return ft.Row([search, self.filter_box], spacing=16, height=TOOLBAR_HEIGHT,
                      alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

    def page_button(self, number):
        active = number == self.index
        return ft.Container(
            line(str(number + 1), 14, WINE if active else SOFT_INK, W.W_600 if active else W.W_400),
            width=32, height=32, bgcolor=BLUSH if active else None, border_radius=RADIUS,
            alignment=CENTER, on_click=lambda _: self.show_page(number), ink=True,
            tooltip=f"Page {number + 1}",
        )

    def show_page(self, number):
        rows = self.filtered()
        count = len(rows)
        pages = max(1, (count + self.limit - 1) // self.limit)
        self.index = max(0, min(pages - 1, number))
        start = self.index * self.limit
        end = min(start + self.limit, count)
        table = RecordTable(self.kind, self.body_width, self.lib, self.edit, self.open_dataset)
        self.listing.controls.clear()
        if not count:
            has_data = bool(self.records())
            label, icon = SECTIONS[self.kind]
            title = "No matching results" if has_data else f"No {label.lower()} yet"
            caption = "Try another search or clear the filters." if has_data else (
                "Add a course first, then assign its instructors." if self.kind == "assignments"
                else f"Select Add {self.kind[:-1]} to get started."
            )
            self.listing.controls.append(empty_state(icon, title, caption))
            return
        self.listing.controls.append(table.header(self.sort, self.ascending))
        self.listing.controls.append(ft.ListView(
            controls=[table.row(r, self.row_height) for r in rows[start:end]],
            spacing=0, expand=True, padding=0,
        ))
        noun = "courses" if self.kind == "assignments" else self.kind
        if pages == 1:
            caption = f"{count} {noun if count != 1 else noun[:-1]}"
            self.listing.controls.append(ft.Container(
                line(caption, 13, MUTED), height=FOOTER_HEIGHT,
                alignment=ft.Alignment.CENTER_LEFT, padding=P.only(left=TABLE_PAD),
            ))
            return
        prev = icon_btn(I.CHEVRON_LEFT_ROUNDED, "Previous page",
                        lambda _: self.show_page(self.index - 1))
        nxt = icon_btn(I.CHEVRON_RIGHT_ROUNDED, "Next page", lambda _: self.show_page(self.index + 1))
        prev.disabled = self.index == 0
        nxt.disabled = self.index == pages - 1
        left = max(0, min(self.index - 1, pages - 3))
        nums = [self.page_button(i) for i in range(left, min(left + 3, pages))]
        caption = f"{start + 1}–{end} of {count} {noun}"
        self.listing.controls.append(ft.Container(
            ft.Row([line(caption, 13, MUTED, expand=True), prev, *nums, nxt], spacing=4),
            padding=P.only(left=TABLE_PAD, right=4), height=FOOTER_HEIGHT,
        ))

    def catalog_view(self, top, gap, bottom):
        self.stacked = self.body_width < 630 and self.kind != "datasets"
        toolbar_height = TOOLBAR_HEIGHT * 2 + 8 if self.stacked else TOOLBAR_HEIGHT
        rows_height = (self.height - self.bar_height - top - bottom - 2 * gap
                       - TITLE_HEIGHT - toolbar_height - TABLE_HEADER - FOOTER_HEIGHT)
        self.limit = min(16, max(1, int(rows_height / 56)))
        self.row_height = min(68, max(52, rows_height / self.limit))
        label, _ = SECTIONS[self.kind]
        self.listing = ft.Column(spacing=0, expand=True, horizontal_alignment=STRETCH)
        self.show_page(self.index)
        return ft.Column([
            ft.Row([heading(label), self.add_button()], height=TITLE_HEIGHT),
            self.toolbar(), self.listing,
        ], horizontal_alignment=STRETCH, spacing=gap)

    def render(self):
        self.width, self.height = self.page.width or 1300, self.page.height or 820
        self.rail = self.width < 1020
        self.nav_width = 72 if self.rail else 208 if self.width < 1240 else 224
        self.gutter = 20 if self.rail else 28 if self.width < 1240 else 40
        self.body_width = self.width - self.nav_width - 2 * self.gutter
        short = self.height < 640
        self.bar_height = 56 if short else 72
        top, gap, bottom = (8, 12, 8) if short else (16, 16, 12)
        body = (self.validation.view(gap) if self.kind == "validation"
                else self.catalog_view(top, gap, bottom))
        main = ft.Column([
            self.top_bar(), ft.Container(body, expand=True,
                padding=P.only(left=self.gutter, right=self.gutter, top=top, bottom=bottom)),
        ], spacing=0, expand=True, horizontal_alignment=STRETCH)
        navigation = sidebar(self.kind, self.go, width=self.nav_width,
                             height=self.height, compact=self.rail)
        self.root.controls = [navigation, main]
