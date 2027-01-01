"""Shared Material 3 theme and controls for the catalog."""
import flet as ft

WINE = "#802443"
RAIL = "#F6EFF1"
BLUSH = "#F2E3E8"
CANVAS = WHITE = "#FFFFFF"
INK = "#242126"
SOFT_INK = "#504B52"
MUTED = "#6F6870"
LINE = "#ECE9EB"
OUTLINE = "#DAD5D9"
SUBTLE = "#F8F7F8"
DANGER = "#AF2634"
SUCCESS, SUCCESS_BG = "#24664D", "#E6F3EB"
WARNING, WARNING_BG = "#8B4F1C", "#FAEEDF"

RADIUS = 8
TABLE_HEADER = 40
TABLE_PAD = 12

I = ft.Icons
P = ft.Padding
W = ft.FontWeight
STRETCH = ft.CrossAxisAlignment.STRETCH
CENTER = ft.Alignment.CENTER
ELLIPSIS = ft.TextOverflow.ELLIPSIS


def input_border():
    return {
        ft.ControlState.DEFAULT: ft.OutlineInputBorder(
            border_radius=RADIUS, side=ft.BorderSide(1, OUTLINE)),
        ft.ControlState.FOCUSED: ft.OutlineInputBorder(
            border_radius=RADIUS, side=ft.BorderSide(1.5, WINE)),
    }


def theme():
    return ft.Theme(
        use_material3=True, color_scheme_seed=WINE, font_family="Segoe UI",
        color_scheme=ft.ColorScheme(
            primary=WINE, on_primary=WHITE, primary_container=BLUSH,
            on_primary_container=WINE, secondary_container=BLUSH, on_secondary_container=WINE,
            surface=WHITE, on_surface=INK, on_surface_variant=MUTED, surface_tint=WHITE,
            surface_container_low=SUBTLE, surface_container=RAIL,
            surface_container_high=BLUSH, surface_container_highest=BLUSH,
            outline=OUTLINE, outline_variant=LINE, error=DANGER,
        ),
        scaffold_bgcolor=CANVAS, hover_color="#0A802443", focus_color="#1F802443",
        text_button_theme=ft.TextButtonTheme(style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS), icon_size=18,
            text_style=ft.TextStyle(size=14, weight=W.W_600),
        )),
        popup_menu_theme=ft.PopupMenuTheme(
            color=WHITE, elevation=4, shadow_color="#30242126",
            shape=ft.RoundedRectangleBorder(radius=12, side=ft.BorderSide(1, LINE)),
        ),
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True, fill_color=WHITE, border=input_border(),
            hint_style=ft.TextStyle(size=14, color=MUTED),
            content_padding=P.symmetric(horizontal=12, vertical=12),
        ),
        scrollbar_theme=ft.ScrollbarTheme(radius=10, thickness=5),
    )


def text(value, size=14, color=INK, weight=W.W_400, **kwargs):
    return ft.Text(value, size=size, color=color, weight=weight, **kwargs)


def line(value, size=14, color=INK, weight=W.W_400, **kwargs):
    return text(value, size, color, weight, no_wrap=True, max_lines=1,
                overflow=ELLIPSIS, **kwargs)


def heading(label):
    return line(label, 30, INK, W.W_600, expand=True,
                style=ft.TextStyle(letter_spacing=-0.8))


def primary(label, click, icon=None, color=WINE, height=40):
    return ft.FilledButton(
        label, icon=icon, on_click=click, height=height, bgcolor=color, color=WHITE, elevation=0,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS),
            padding=P.symmetric(horizontal=16), icon_size=18, icon_color=WHITE,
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
        on_click=click, height=40,
    )


def popup(items, tip, content=None, **kwargs):
    return ft.PopupMenuButton(
        content=content, items=items, tooltip=tip,
        icon=None if content else I.MORE_HORIZ_ROUNDED,
        icon_color=MUTED, icon_size=22, padding=0, menu_position=ft.PopupMenuPosition.UNDER,
        border_radius=RADIUS, **kwargs,
    )


def field(label, value="", **kwargs):
    return ft.TextField(
        value=value, label=label, height=48, text_size=14, color=INK, **kwargs,
    )


def select(label, value, options, **kwargs):
    return ft.Dropdown(
        label=label, value=str(value), height=48, text_size=14, menu_height=280,
        options=[ft.DropdownOption(key=str(k), text=v) for k, v in options],
        **kwargs,
    )


def panel_title(title, detail=None):
    rows = [text(title, 15, weight=W.W_600)]
    if detail:
        rows.append(text(detail, 13, MUTED))
    return ft.Column(rows, spacing=4, tight=True)


def single_or_pair(left, right, narrow=False, left_ratio=1, right_ratio=1):
    if narrow:
        return ft.Column([left, right], spacing=16, tight=True, horizontal_alignment=STRETCH)
    left.expand, right.expand = left_ratio, right_ratio
    return ft.Row([left, right], spacing=12)


def empty_state(icon, title, caption):
    return ft.Container(
        ft.Column([
            ft.Icon(icon, size=30, color=MUTED),
            text(title, 18, weight=W.W_600, text_align=ft.TextAlign.CENTER),
            text(caption, 14, MUTED, text_align=ft.TextAlign.CENTER),
        ], tight=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        alignment=CENTER, padding=20, expand=True,
    )
