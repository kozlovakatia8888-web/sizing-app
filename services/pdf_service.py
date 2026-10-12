"""Сервис генерации PDF-отчёта (с поддержкой кириллицы)"""
import os
from datetime import datetime
from typing import Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib import colors


# ------------------------------------------------------------
# ПОИСК ШРИФТА С КИРИЛЛИЦЕЙ
# ------------------------------------------------------------
FONT_CANDIDATES = [
    # Windows
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    # macOS
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]

BOLD_CANDIDATES = [
    r"C:\Windows\Fonts\DejaVuSans-Bold.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\tahomabd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]

_FONT_REGISTERED = False
_FONT_NAME = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"


def _find_first(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def register_fonts():
    """Регистрирует шрифты с поддержкой кириллицы. Вызывается один раз."""
    global _FONT_REGISTERED, _FONT_NAME, _FONT_BOLD
    if _FONT_REGISTERED:
        return

    # Ищем шрифт проекта (можно положить свой в assets/fonts)
    local_font = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "DejaVuSans.ttf")
    local_font = os.path.abspath(local_font)

    regular_path = local_font if os.path.exists(local_font) else _find_first(FONT_CANDIDATES)
    bold_path = _find_first(BOLD_CANDIDATES)

    if regular_path:
        try:
            pdfmetrics.registerFont(TTFont("AppFont", regular_path))
            _FONT_NAME = "AppFont"
        except Exception:
            _FONT_NAME = "Helvetica"

    if bold_path:
        try:
            pdfmetrics.registerFont(TTFont("AppFont-Bold", bold_path))
            _FONT_BOLD = "AppFont-Bold"
        except Exception:
            _FONT_BOLD = _FONT_NAME
    else:
        _FONT_BOLD = _FONT_NAME

    _FONT_REGISTERED = True


def is_cyrillic_supported() -> bool:
    register_fonts()
    return _FONT_NAME != "Helvetica"


# ------------------------------------------------------------
# ГЕНЕРАЦИЯ PDF
# ------------------------------------------------------------
def export_pdf(
    path: str,
    project_data: dict,
    sizing_results: list,
    fluid_data: Optional[dict] = None,
    extra_data: Optional[dict] = None,
) -> None:
    """Создаёт PDF-отчёт по результатам расчёта"""
    register_fonts()

    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4
    margin = 15 * mm
    y = height - margin

    # ---------- Шапка ----------
    c.setFont(_FONT_BOLD, 16)
    c.drawString(margin, y, "Отчёт по подбору расходомеров")
    y -= 10 * mm

    c.setFont(_FONT_NAME, 9)
    c.drawString(margin, y, f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    y -= 8 * mm

    # ---------- Проект ----------
    c.setFont(_FONT_BOLD, 11)
    c.drawString(margin, y, "Данные проекта")
    y -= 6 * mm
    c.setFont(_FONT_NAME, 9)

    project = project_data or {}
    project_map = [
        ("Название проекта", "project_name"),
        ("PA №", "pa_no"),
        ("VK №", "vk_no"),
        ("Поз.", "pos"),
        ("Метка (Tag No.)", "tag_no"),
        ("Ссылка", "reference"),
        ("Клиент", "customer"),
        ("Ссылка клиента", "customer_ref"),
        ("Комментарий", "comments"),
    ]
    for label, key in project_map:
        val = project.get(key, "").strip() if isinstance(project.get(key), str) else project.get(key, "")
        if val:
            c.drawString(margin, y, f"{label}: {_short(val, 90)}")
            y -= 5 * mm

    y -= 3 * mm

    # ---------- Параметры среды ----------
    if fluid_data:
        c.setFont(_FONT_BOLD, 11)
        c.drawString(margin, y, "Параметры среды")
        y -= 6 * mm
        c.setFont(_FONT_NAME, 9)

        fluid = fluid_data.get("fluid", {})
        pipe = fluid_data.get("pipe", {})
        choice = fluid_data.get("fluid_choice", "")

        if choice:
            c.drawString(margin, y, f"Вещество: {choice}")
            y -= 5 * mm

        pairs = [
            ("Плотность, кг/м³", fluid.get("density")),
            ("Вязкость, мПа·с", fluid.get("viscosity")),
            ("Температура, °C", fluid.get("temperature")),
            ("Давление, бар", fluid.get("pressure")),
            ("Скорость звука, м/с", fluid.get("sound_speed")),
            ("Проводимость, мкС/см", fluid.get("conductivity")),
            ("Расход, м³/ч", fluid.get("flow_rate")),
            ("Наружный диаметр, мм", pipe.get("outer_dia")),
            ("Толщина стенки, мм", pipe.get("wall_thickness")),
            ("Материал трубы", pipe.get("pipe_material")),
        ]
        for label, val in pairs:
            if val not in (None, ""):
                c.drawString(margin, y, f"{label}: {val}")
                y -= 5 * mm

        y -= 3 * mm

    # ---------- Результаты ----------
    c.setFont(_FONT_BOLD, 11)
    c.drawString(margin, y, "Результаты подбора")
    y -= 6 * mm

    # Заголовки таблицы
    c.setFont(_FONT_BOLD, 9)
    c.setFillColor(colors.HexColor("#e8eef3"))
    c.rect(margin, y - 5 * mm, width - 2 * margin, 6 * mm, stroke=0, fill=1)
    c.setFillColor(colors.black)

    cols = [
        ("Модель", margin + 2),
        ("Тип", margin + 60 * mm),
        ("Статус", margin + 90 * mm),
        ("Расход", margin + 120 * mm),
        ("Примечание", margin + 140 * mm),
    ]
    for label, x in cols:
        c.drawString(x, y - 4 * mm, label)
    y -= 8 * mm

    c.setFont(_FONT_NAME, 9)
    for r in sizing_results:
        if y < margin + 20 * mm:
            c.showPage()
            y = height - margin
            c.setFont(_FONT_NAME, 9)

        model = _short(str(r.get("device_model", "")), 30)
        dtype = _short(str(r.get("device_type", "")), 14)
        status = _short(str(r.get("status", "")), 14)
        flow = f"{r.get('flow', 0):.2f}"
        msg = _short(str(r.get("message", "")), 45)

        c.drawString(margin + 2, y, model)
        c.drawString(margin + 60 * mm, y, dtype)
        c.drawString(margin + 90 * mm, y, status)
        c.drawString(margin + 120 * mm, y, flow)
        c.drawString(margin + 140 * mm, y, msg)
        y -= 5 * mm

    # ---------- Футер ----------
    c.setFont(_FONT_NAME, 8)
    c.setFillColor(colors.HexColor("#7f8c8d"))
    c.drawRightString(width - margin, margin / 2,
                      f"Страница сгенерирована приложением «Расчёт расходомеров»")
    c.save()


def _short(text: str, max_len: int) -> str:
    text = str(text).replace("\n", " ").strip()
    return text if len(text) <= max_len else text[: max_len - 1] + "…"