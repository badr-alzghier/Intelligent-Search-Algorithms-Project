"""Shared Material 3 theme and controls for the catalog."""
import flet as ft

WINE = "#7A193B"
RAIL = "#711738"
BLUSH = "#F8E8ED"
CANVAS = "#FCFAF8"
WHITE = "#FFFFFF"
INK = "#2D2328"
MUTED = "#756C70"
LINE = "#EAE4E4"
OUTLINE = "#DBD3D5"
SUBTLE = "#F8F5F4"
DANGER = "#AE2936"

I = ft.Icons
P = ft.Padding
W = ft.FontWeight
STRETCH = ft.CrossAxisAlignment.STRETCH
CENTER = ft.Alignment.CENTER
ELLIPSIS = ft.TextOverflow.ELLIPSIS


def theme():
    return ft.Theme(
        use_material3=True, color_scheme_seed=WINE,
        color_scheme=ft.ColorScheme(
            primary=WINE, on_primary=WHITE, primary_container=BLUSH,
            on_primary_container=WINE, secondary_container=BLUSH, on_secondary_container=WINE,
            surface=WHITE, on_surface=INK, on_surface_variant=MUTED, surface_tint=WHITE,
            surface_container_low=CANVAS, surface_container=WHITE,
            surface_container_high=SUBTLE, surface_container_highest=BLUSH,
            outline=OUTLINE, outline_variant=LINE, error=DANGER,
        ),
        scaffold_bgcolor=CANVAS,
        popup_menu_theme=ft.PopupMenuTheme(
            color=WHITE, elevation=3, shadow_color="#362F1A22",
            shape=ft.RoundedRectangleBorder(radius=15),
        ),
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True, fill_color=WHITE,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(1, OUTLINE)),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(1.5, WINE)),
            },
            hint_style=ft.TextStyle(size=14, color="#898083"),
            content_padding=P.symmetric(horizontal=14, vertical=14),
        ),
        scrollbar_theme=ft.ScrollbarTheme(radius=10, thickness=5),
    )


def text(value, size=14, color=INK, weight=W.W_400, **kwargs):
    return ft.Text(value, size=size, color=color, weight=weight, **kwargs)


def line(value, size=14, color=INK, weight=W.W_400, **kwargs):
    return text(value, size, color, weight, no_wrap=True, max_lines=1,
                overflow=ELLIPSIS, **kwargs)


def primary(label, click, icon=None, color=WINE, height=44):
    return ft.FilledButton(
        label, icon=icon, on_click=click, height=height, bgcolor=color, color=WHITE,
        style=ft.ButtonStyle(
            padding=P.symmetric(horizontal=20), icon_size=21, icon_color=WHITE,
            text_style=ft.TextStyle(size=14, weight=W.W_600),
        ),
    )


def icon_btn(icon, tip, click, color=MUTED, size=20):
    return ft.IconButton(
        icon, tooltip=tip, on_click=click, icon_color=color, icon_size=size,
        width=36, height=36, padding=0, hover_color=BLUSH,
    )


def menu_item(label, click, icon=None, color=INK):
    return ft.PopupMenuItem(
        content=line(label, 14, color, W.W_500),
        icon=ft.Icon(icon, color=color, size=19) if icon else None,
        on_click=click, height=43,
    )


def popup(items, tip, content=None, **kwargs):
    return ft.PopupMenuButton(
        content=content, items=items, tooltip=tip,
        icon=None if content else I.MORE_HORIZ_ROUNDED,
        icon_color=MUTED, icon_size=22, padding=0, menu_position=ft.PopupMenuPosition.UNDER,
        border_radius=12, **kwargs,
    )


def field(label, value="", **kwargs):
    return ft.TextField(
        value=value, label=label, height=50, text_size=14, color=INK, **kwargs,
    )


def select(label, value, options, **kwargs):
    return ft.Dropdown(
        label=label, value=str(value), height=50, text_size=14, menu_height=280,
        options=[ft.DropdownOption(key=str(k), text=v) for k, v in options],
        **kwargs,
    )


def pill(label, fg=WINE, bg=BLUSH):
    return ft.Container(
        line(label, 12, fg, W.W_500), bgcolor=bg,
        border_radius=20, padding=P.symmetric(horizontal=11, vertical=5),
    )


def panel_title(title, detail=None):
    rows = [text(title, 15, weight=W.W_600)]
    if detail:
        rows.append(text(detail, 12, MUTED))
    return ft.Column(rows, spacing=3, tight=True)


def single_or_pair(left, right, narrow=False, left_ratio=1, right_ratio=1):
    if narrow:
        return ft.Column([left, right], spacing=14, tight=True, horizontal_alignment=STRETCH)
    left.expand, right.expand = left_ratio, right_ratio
    return ft.Row([left, right], spacing=12)


def empty_state(icon, title, caption):
    return ft.Container(
        ft.Column([
            ft.Container(ft.Icon(icon, size=27, color=WINE), bgcolor=BLUSH, width=58,
                         height=58, alignment=CENTER, border_radius=20),
            text(title, 18, weight=W.W_600, text_align=ft.TextAlign.CENTER),
            text(caption, 14, MUTED, text_align=ft.TextAlign.CENTER),
        ], tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        alignment=CENTER, padding=20, expand=True,
    )
