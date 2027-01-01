"""Start the FITE Windows desktop app."""

from pathlib import Path

import flet as ft

from Data import catalog_path, open_library
from GUI.controls import CANVAS, I, empty_state, theme
from GUI.workspace import Workspace


def main(page: ft.Page):
    page.title = "FITE"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = theme()
    page.bgcolor = CANVAS
    page.padding = page.spacing = 0
    page.window.width, page.window.height = 1290, 740
    page.window.min_width, page.window.min_height = 800, 560
    try:
        library = open_library()
    except (ValueError, OSError) as exc:
        page.add(empty_state(I.ERROR_OUTLINE_ROUNDED, "Cannot open the local catalog",
                             f"{exc}\nCheck {catalog_path()} and reopen FITE."))
        return
    Workspace(page, library)


if __name__ == "__main__":
    assets = Path(__file__).resolve().parent / "GUI" / "assets"
    ft.run(main, view=ft.AppView.FLET_APP, assets_dir=str(assets))
