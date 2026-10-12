"""Общие стили и цвета приложения"""

# Цвета
BG = "#f5f7fa"
FG = "#2c3e50"
TOOLBAR_BG = "#2c3e50"
TOOLBAR_BTN = "#34495e"
TOOLBAR_BTN_ACTIVE = "#3b5998"
TOOLBAR_FG = "white"
ACCENT = "#3498db"
SUCCESS = "#2ecc71"
DANGER = "#e74c3c"
MUTED = "#7f8c8d"
BORDER = "#d0d7de"
INPUT_BG = "#ffffff"

# Шрифты
FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_SUBTITLE = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 9)
FONT_TOOLBAR = ("Segoe UI", 9)
FONT_MONO = ("Consolas", 10)


def setup_ttk_styles(root):
    """Настраивает ttk-стили для всего приложения"""
    from tkinter import ttk
    style = ttk.Style()
    style.theme_use("clam")

    root.configure(bg=BG)

    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=FG, font=FONT_BODY)
    style.configure("TLabelframe", background=BG, foreground=FG, font=FONT_SUBTITLE)
    style.configure("TLabelframe.Label", background=BG, foreground=FG)
    style.configure("TButton", background="#ecf0f1", foreground=FG, borderwidth=0)
    style.map("TButton", background=[("active", "#bdc3c7")])

    # Таблица результатов
    style.configure("Treeview",
                    background=INPUT_BG, fieldbackground=INPUT_BG,
                    foreground=FG, rowheight=22)
    style.configure("Treeview.Heading",
                    background="#e8eef3", foreground=FG,
                    font=FONT_SUBTITLE, relief="flat")
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])