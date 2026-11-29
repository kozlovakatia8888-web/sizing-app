"""Единая палитра и ttk-стили приложения (Candy Pastel Edition)."""

import tkinter as tk
from tkinter import ttk

# ============================================================
# ЦВЕТА (взяты из референса)
# ============================================================
# Основные цвета из палитры
PRIMARY     = "#3e6787"  # Глубокий синий (шапка, акценты)
MINT        = "#def4e4"  # Нежно-мятный (фон страниц / успех)
LEMON       = "#f4f4bd"  # Лимонный (предупреждения)
PEACH       = "#f4d4bd"  # Персиковый (подсветка, hover)
ROSE        = "#b48b8b"  # Пыльная роза (границы, muted)

# Производные
BG              = "#f7faf8"  # Основной фон (почти белый с зеленцой)
SURFACE         = "#ffffff"  # Карточки, поля ввода (чистый белый)
FG              = "#1f2933"  # Основной текст (темно-серый)
MUTED           = ROSE       # Второстепенный текст
BORDER          = "#e1e8e5"  # Мягкие границы

INPUT_BG        = SURFACE
INPUT_BORDER    = BORDER

ACCENT          = PRIMARY
ACCENT_HOVER    = "#2b4c66"  # Темнее основного синего
ACCENT_LIGHT    = MINT       # Для подсветок

# Статусы (используем пастельные фоны + темный текст)
SUCCESS         = "#1e8449" 
SUCCESS_BG      = MINT
WARNING         = "#b9770e"
WARNING_BG      = LEMON
DANGER          = "#a93226"
DANGER_BG       = "#fbeceb"

# Алиасы для обратной совместимости со старыми страницами
NEUTRAL         = "#7b8794"
NEUTRAL_BG      = "#eef1f3"

# Тулбар и навигация
TOOLBAR_BG      = PRIMARY
TOOLBAR_FG      = "#ffffff"
TOOLBAR_BTN     = PRIMARY
TOOLBAR_BTN_ACTIVE = "#2b4c66"
TOOLBAR_SEPARATOR  = "#567f9e"

# Служебные
STATUSBAR_BG    = "#eef4f1"
ROW_ALT_BG      = "#f4f8f6"
CARD_BG         = SURFACE

# ============================================================
# ОТСТУПЫ
# ============================================================
PAD_PAGE   = 20
PAD_BLOCK  = 14
PAD_FIELD  = 8
PAD_TIGHT  = 4

# ============================================================
# ШРИФТЫ
# ============================================================
FONT_TITLE    = ("Segoe UI", 16, "bold")
FONT_SUBTITLE = ("Segoe UI", 11, "bold")
FONT_HEADING  = ("Segoe UI", 10, "bold")
FONT_BODY     = ("Segoe UI", 10)
FONT_SMALL    = ("Segoe UI", 9)
FONT_MONO     = ("Consolas", 10)
FONT_TOOLBAR  = ("Segoe UI", 10)

# ============================================================
# НАСТРОЙКА TTK
# ============================================================
def setup_ttk_styles(root: tk.Misc) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # --- Treeview (Таблицы) ---
    style.configure(
        "Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=FG,
        rowheight=28,
        font=FONT_BODY,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background=MINT,
        foreground=FG,
        font=FONT_HEADING,
        padding=(8, 8),
        relief="flat",
        borderwidth=0,
    )
    style.map(
        "Treeview.Heading",
        background=[("active", PEACH)],
    )
    style.map(
        "Treeview",
        background=[("selected", PRIMARY)],
        foreground=[("selected", "white")],
    )

    # --- Combobox ---
    style.configure(
        "TCombobox",
        fieldbackground=SURFACE,
        background=SURFACE,
        foreground=FG,
        arrowcolor=PRIMARY,
        padding=6,
        relief="flat",
        borderwidth=1,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", SURFACE)],
        selectbackground=[("readonly", SURFACE)],
        selectforeground=[("readonly", FG)],
        bordercolor=[("focus", PRIMARY)],
    )

    # --- Notebook (Вкладки) ---
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background=BG,
        foreground=MUTED,
        padding=(16, 8),
        font=FONT_HEADING,
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", SURFACE)],
        foreground=[("selected", PRIMARY)],
    )

    # --- LabelFrame ---
    style.configure(
        "TLabelframe",
        background=BG,
        bordercolor=BORDER,
        relief="solid",
        borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label",
        background=BG,
        foreground=PRIMARY,
        font=FONT_SUBTITLE,
    )

def status_colors(status_text: str) -> tuple[str, str, str]:
    """Возвращает (fg, bg, icon) для текста статуса."""
    s = (status_text or "").strip()
    if s == "Совместим":
        return SUCCESS, SUCCESS_BG, "✓"
    if s == "Ограниченно":
        return WARNING, WARNING_BG, "!"
    if s == "Несовместим":
        return DANGER, DANGER_BG, "✕"
    return NEUTRAL, NEUTRAL_BG, "•"