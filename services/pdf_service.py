"""Генерация PDF-отчёта с поддержкой кириллицы (ТЗ п. 3.8).

Структура отчёта:
  1. Титульная часть (проект, клиент, дата)
  2. Исходные данные (среда, параметры процесса)
  3. Параметры трубопровода
  4. Результаты подбора (таблица с повторением заголовка)
  5. Итоговое заключение (сводка + рекомендации)
  6. Колонтитул с номером страницы
"""

import os
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)


# ------------------------------------------------------------
# ШРИФТЫ С КИРИЛЛИЦЕЙ
# ------------------------------------------------------------
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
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


def register_fonts() -> None:
    global _FONT_REGISTERED, _FONT_NAME, _FONT_BOLD
    if _FONT_REGISTERED:
        return

    local_dir = os.path.join(
        os.path.dirname(__file__), "..", "assets", "fonts"
    )
    local_regular = os.path.abspath(
        os.path.join(local_dir, "DejaVuSans.ttf")
    )
    local_bold = os.path.abspath(
        os.path.join(local_dir, "DejaVuSans-Bold.ttf")
    )

    regular_path = (
        local_regular if os.path.exists(local_regular)
        else _find_first(FONT_CANDIDATES)
    )
    bold_path = (
        local_bold if os.path.exists(local_bold)
        else _find_first(BOLD_CANDIDATES)
    )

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


def suggest_filename(project_data: dict) -> str:
    """Человекочитаемое имя файла: 'Отчёт_<проект>_YYYYMMDD.pdf'."""
    name = (project_data or {}).get("project_name") or "проект"
    # Только безопасные символы для имени файла
    safe = "".join(
        c if c.isalnum() or c in "- _" else "_" for c in str(name)
    ).strip().replace(" ", "_")
    stamp = datetime.now().strftime("%Y%m%d")
    return f"Отчёт_{safe}_{stamp}.pdf" if safe else f"Отчёт_{stamp}.pdf"


# ------------------------------------------------------------
# СТИЛИ
# ------------------------------------------------------------
def _styles() -> dict:
    register_fonts()
    return {
        "title": ParagraphStyle(
            "title", fontName=_FONT_BOLD, fontSize=16, leading=20,
            alignment=TA_LEFT, spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", fontName=_FONT_NAME, fontSize=9,
            leading=12, textColor=colors.HexColor("#555555"),
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "h2", fontName=_FONT_BOLD, fontSize=11, leading=15,
            spaceBefore=8, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body", fontName=_FONT_NAME, fontSize=9, leading=12,
            spaceAfter=3,
        ),
        "small": ParagraphStyle(
            "small", fontName=_FONT_NAME, fontSize=8, leading=11,
            textColor=colors.HexColor("#7f8c8d"),
        ),
        "cell": ParagraphStyle(
            "cell", fontName=_FONT_NAME, fontSize=8, leading=11,
        ),
        "cell_center": ParagraphStyle(
            "cell_center", fontName=_FONT_NAME, fontSize=8,
            leading=11, alignment=TA_CENTER,
        ),
        "cell_bold": ParagraphStyle(
            "cell_bold", fontName=_FONT_BOLD, fontSize=8,
            leading=11,
        ),
    }


# ------------------------------------------------------------
# ЭКСПОРТ
# ------------------------------------------------------------
def export_pdf(
    path: str,
    project_data: dict,
    sizing_results: list,
    fluid_data: Optional[dict] = None,
    extra_data: Optional[dict] = None,
) -> None:
    register_fonts()
    st = _styles()

    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=(project_data or {}).get("project_name", "Отчёт"),
        author="Приложение «Расчёт расходомеров»",
    )

    story: list = []
    project = project_data or {}
    fluid_data = fluid_data or {}
    extra_data = extra_data or {}

    # ---------- ТИТУЛЬНАЯ ЧАСТЬ (п. 3.8.1) ----------
    story.append(Paragraph(
        "Отчёт по подбору расходомеров", st["title"]
    ))
    meta_bits = [
        f"Дата формирования: "
        f"{datetime.now().strftime('%d.%m.%Y %H:%M')}",
    ]
    if project.get("project_name"):
        meta_bits.append(f"Проект: {project['project_name']}")
    if project.get("customer"):
        meta_bits.append(f"Клиент: {project['customer']}")
    if project.get("pa_no") or project.get("vk_no"):
        ids = " / ".join(
            v for v in (project.get("pa_no"), project.get("vk_no")) if v
        )
        meta_bits.append(f"PA / VK: {ids}")
    if project.get("tag_no"):
        meta_bits.append(f"Tag No.: {project['tag_no']}")
    story.append(Paragraph(
        " | ".join(meta_bits), st["subtitle"]
    ))

    # ---------- ПРОЕКТ (п. 3.8.1) ----------
    project_rows = _kv_rows([
        ("Название", project.get("project_name")),
        ("Клиент", project.get("customer")),
        ("PA №", project.get("pa_no")),
        ("VK №", project.get("vk_no")),
        ("Позиция", project.get("pos")),
        ("Tag No.", project.get("tag_no")),
        ("Ссылка", project.get("reference")),
        ("Ссылка клиента", project.get("customer_ref")),
        ("Комментарий", project.get("comments")),
    ], st)
    if project_rows:
        story.append(Paragraph("Проект", st["h2"]))
        story.append(_kv_table(project_rows, st))
        story.append(Spacer(1, 4 * mm))

    # ---------- ИСХОДНЫЕ ДАННЫЕ (п. 3.8.2) ----------
    fluid = fluid_data.get("fluid", {}) or {}
    fluid_choice = fluid_data.get("fluid_choice", "") or ""

    source_rows = _kv_rows([
        ("Рабочая среда", fluid_choice),
        ("Плотность", _num(fluid.get("density"), "кг/м³")),
        ("Вязкость", _num(fluid.get("viscosity"), "мПа·с")),
        ("Скорость звука", _num(fluid.get("sound_speed"), "м/с")),
        ("Проводимость", _num(fluid.get("conductivity"), "мкСм/см")),
        ("Температура", _num(fluid.get("temperature"), "°C")),
        ("Давление", _num(fluid.get("pressure"), "бар")),
        ("Расход", _num(fluid.get("flow_rate"), "м³/ч")),
    ], st)
    if source_rows:
        story.append(Paragraph("Исходные данные", st["h2"]))
        story.append(_kv_table(source_rows, st))
        story.append(Spacer(1, 4 * mm))

    # ---------- ПАРАМЕТРЫ ТРУБОПРОВОДА (п. 3.8.3) ----------
    pipe = fluid_data.get("pipe", {}) or {}
    outer = pipe.get("outer_dia")
    wall = pipe.get("wall_thickness")
    inner = None
    try:
        if outer is not None and wall is not None:
            inner = float(outer) - 2 * float(wall)
            if inner <= 0:
                inner = None
    except (TypeError, ValueError):
        inner = None

    pipe_rows = _kv_rows([
        ("Наружный диаметр", _num(outer, "мм")),
        ("Толщина стенки", _num(wall, "мм")),
        ("Внутренний диаметр", _num(inner, "мм") if inner is not None
                                 else "—"),
        ("Материал трубы", pipe.get("pipe_material")),
        ("Материал футеровки", pipe.get("lining_material")),
    ], st)
    if pipe_rows:
        story.append(Paragraph("Параметры трубопровода", st["h2"]))
        story.append(_kv_table(pipe_rows, st))
        story.append(Spacer(1, 4 * mm))

    # ---------- РЕЗУЛЬТАТЫ (п. 3.8.4) ----------
    story.append(Paragraph("Результаты подбора", st["h2"]))
    if sizing_results:
        story.append(_results_table(sizing_results, st))
    else:
        story.append(Paragraph(
            "Расчёт не выполнялся — результаты отсутствуют.",
            st["body"],
        ))
    story.append(Spacer(1, 4 * mm))

    # ---------- ИТОГОВОЕ ЗАКЛЮЧЕНИЕ (п. 3.8.5) ----------
    if sizing_results:
        story.append(Paragraph("Итоговое заключение", st["h2"]))
        story.append(_summary_block(sizing_results, st))

    # ---------- СБОРКА ----------
    doc.build(
        story,
        onFirstPage=_page_footer,
        onLaterPages=_page_footer,
    )


# ------------------------------------------------------------
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ------------------------------------------------------------

def _num(value, unit: str = "") -> str:
    """Форматирует число с единицей. Пустое — '', None — ''."""
    if value is None or value == "":
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    s = f"{v:g}"
    return f"{s} {unit}".strip()


def _kv_rows(pairs, st) -> list:
    """Список (label, value) для непустых значений."""
    rows = []
    for label, value in pairs:
        if value is None or value == "":
            continue
        rows.append((label, str(value)))
    return rows


def _kv_table(rows, st) -> Table:
    data = [
        [
            Paragraph(_escape(label), st["cell_bold"]),
            Paragraph(_escape(value), st["cell"]),
        ]
        for label, value in rows
    ]
    t = Table(data, colWidths=[55 * mm, 125 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25,
         colors.HexColor("#e0e0e0")),
    ]))
    return t


def _results_table(results: list, st) -> Table:
    header = [
        Paragraph("Модель", st["cell_bold"]),
        Paragraph("Тип", st["cell_bold"]),
        Paragraph("Статус", st["cell_bold"]),
        Paragraph("Расход,\nм³/ч", st["cell_bold"]),
        Paragraph("Ограничения / примечание", st["cell_bold"]),
    ]
    data = [header]
    for r in results:
        status = str(r.get("status", ""))
        status_colored = _colorize_status(status)
        data.append([
            Paragraph(_escape(str(r.get("device_model", ""))),
                      st["cell"]),
            Paragraph(_escape(str(r.get("device_type", ""))),
                      st["cell"]),
            Paragraph(status_colored, st["cell"]),
            Paragraph(_fmt_num(r.get("flow")), st["cell_center"]),
            Paragraph(_escape(str(r.get("message", ""))),
                      st["cell"]),
        ])

    # repeatRows=1 — заголовок повторяется на новых страницах (ТЗ п. 3.8).
    t = Table(
        data,
        colWidths=[38 * mm, 24 * mm, 25 * mm, 18 * mm, 75 * mm],
        repeatRows=1,
    )
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef3")),
        ("GRID", (0, 0), (-1, -1), 0.25,
         colors.HexColor("#c8d0d8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _summary_block(results: list, st) -> Table:
    total = len(results)
    ok = sum(1 for r in results if "Совместим" == str(r.get("status")))
    limited = sum(
        1 for r in results if "Ограниченно" == str(r.get("status"))
    )
    bad = sum(
        1 for r in results if "Несовместим" == str(r.get("status"))
    )

    # Рекомендуемые — подходящие с наибольшим «запасом» по расходу.
    suitable = [r for r in results if "Совместим" in str(r.get("status"))]
    suitable.sort(
        key=lambda r: -(float(r.get("flow") or 0)),
    )
    top = suitable[:3]

    lines = [
        f"Всего проверено приборов: {total}",
        f"  • Подходит: {ok}",
        f"  • Подходит с ограничениями: {limited}",
        f"  • Не подходит: {bad}",
    ]
    if top:
        lines.append("")
        lines.append("Рекомендуемые варианты (по результатам проверки):")
        for r in top:
            lines.append(
                f"  – {r.get('device_model', '')} "
                f"({r.get('device_type', '')})"
            )
    elif ok + limited:
        lines.append("")
        lines.append(
            "Полностью совместимых приборов нет, "
            "есть варианты с ограничениями."
        )
    else:
        lines.append("")
        lines.append(
            "Среди проверенных приборов совместимых нет."
        )

    if bad:
        reasons = [
            r for r in results if "Несовместим" == str(r.get("status"))
        ][:3]
        lines.append("")
        lines.append("Примеры причин отклонения:")
        for r in reasons:
            lines.append(
                f"  – {r.get('device_model', '')}: "
                f"{r.get('message', '')}"
            )

    body = "<br/>".join(_escape(line) for line in lines)
    p = Paragraph(body, st["body"])
    t = Table([[p]], colWidths=[180 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6f8fa")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d0d7de")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _colorize_status(status: str) -> str:
    s = _escape(status)
    if "Совместим" == status:
        return f'<font color="#1e8449">{s}</font>'
    if "Ограниченно" in status:
        return f'<font color="#b9770e">{s}</font>'
    if "Несовместим" in status:
        return f'<font color="#a93226">{s}</font>'
    return s


def _fmt_num(value) -> str:
    if value is None or value == "":
        return "—"
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return str(value)


def _escape(text: str) -> str:
    """Экранирует спецсимволы для Paragraph."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _page_footer(canvas, doc) -> None:
    """Колонтитул: подпись + номер страницы."""
    register_fonts()
    canvas.saveState()
    canvas.setFont(_FONT_NAME, 8)
    canvas.setFillColor(colors.HexColor("#7f8c8d"))
    canvas.drawString(
        15 * mm, 10 * mm,
        "Сформировано приложением «Расчёт расходомеров»",
    )
    canvas.drawRightString(
        A4[0] - 15 * mm, 10 * mm,
        f"Стр. {doc.page}",
    )
    canvas.restoreState()