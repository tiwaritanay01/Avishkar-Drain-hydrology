"""Build the polished 6-slide Aavishkar 2026 presentation deck.

Editable source script for `outputs/aavishkar_2026_deck_polished.pptx`.
Design language: 16:9 widescreen (13.333 x 7.5 in), Times New Roman typography,
blue-green pastel palette preserved from poster v7 and original deck, blind-judging safe.
"""

from pathlib import Path
from typing import List, Optional

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (
    XL_CHART_TYPE,
    XL_LABEL_POSITION,
    XL_LEGEND_POSITION,
    XL_TICK_LABEL_POSITION,
)
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "outputs" / "deck_assets"
OUT_PPTX = ROOT / "outputs" / "aavishkar_2026_deck_polished.pptx"

FONT_NAME = "Times New Roman"

# Approved blue-green pastel palette (no neon colours)
DARK_TEAL = RGBColor(0x1F, 0x43, 0x50)
MID_SLATE = RGBColor(0x2F, 0x55, 0x66)
STEEL_BLUE = RGBColor(0x3F, 0x7F, 0x9E)
SAGE_GREEN = RGBColor(0x3F, 0x81, 0x73)
MINT_ACCENT = RGBColor(0xA8, 0xD8, 0xC8)
PASTEL_MINT = RGBColor(0xD7, 0xEC, 0xE3)
LIGHT_BLUE_BG = RGBColor(0xE2, 0xF0, 0xEF)
SOFT_CREAM_BG = RGBColor(0xF4, 0xFA, 0xF9)
MUTED_TEXT = RGBColor(0x4A, 0x66, 0x70)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARM_CREAM = RGBColor(0xF8, 0xF5, 0xEA)
WARM_BORDER = RGBColor(0xB8, 0x86, 0x3B)

SLIDE_SECTIONS = [
    "1 Title",
    "2 Problem & Solution",
    "3 Technical Approach",
    "4 Feasibility",
    "5 Impacts",
    "6 References",
]


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def clear_shadow(shp) -> None:
    shp.shadow.inherit = False
    spPr = shp._element.spPr
    effectLst = spPr.find(qn("a:effectLst"))
    if effectLst is not None:
        spPr.remove(effectLst)
    spPr.append(parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: Optional[RGBColor] = None,
    line_color: Optional[RGBColor] = None,
    line_pt: float = 1.25,
    rounded: bool = False,
    dashed: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    clear_shadow(shp)
    if rounded:
        shp.adjustments[0] = 0.08
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
        if dashed:
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        shp.line.fill.background()
    return shp


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_size: float = 16.0,
    color: RGBColor = DARK_TEAL,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    margin_lr: float = 0.06,
    margin_tb: float = 0.04,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    if text:
        lines = text.split("\n")
        for idx, line_txt in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = line_txt
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.italic = italic
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: List[str],
    font_size: float = 16.5,
    color: RGBColor = DARK_TEAL,
    space_after: float = 6.0,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, line in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(space_after)
        r_bul = p.add_run()
        r_bul.text = "•  "
        r_bul.font.name = FONT_NAME
        r_bul.font.size = Pt(font_size)
        r_bul.font.color.rgb = SAGE_GREEN
        r_bul.font.bold = True

        r_txt = p.add_run()
        r_txt.text = line
        r_txt.font.name = FONT_NAME
        r_txt.font.size = Pt(font_size)
        r_txt.font.color.rgb = color
    return tb


def add_arrow(
    slide,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor = DARK_TEAL,
    width_pt: float = 2.25,
    dashed: bool = False,
):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    clear_shadow(conn)
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    if dashed:
        conn.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    ln = conn.line._get_or_add_ln()
    ln.append(parse_xml('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle" w="med" len="med"/>'))
    return conn


def add_picture_fit(
    slide,
    img_path: Path,
    left: float,
    top: float,
    box_w: float,
    box_h: float,
    border_color: Optional[RGBColor] = MINT_ACCENT,
):
    """Place image preserving natural aspect ratio inside (left, top, box_w, box_h) without stretching."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_ratio = box_w / box_h
    img_ratio = iw / ih
    if img_ratio > box_ratio:
        w = box_w
        h = box_w / img_ratio
        x = left
        y = top + (box_h - h) / 2.0
    else:
        h = box_h
        w = box_h * img_ratio
        y = top
        x = left + (box_w - w) / 2.0
    if border_color is not None:
        add_rect(slide, x - 0.03, y - 0.03, w + 0.06, h + 0.06, fill_color=WHITE, line_color=border_color, line_pt=1.5)
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_shell(slide, title: str, slide_num: int) -> None:
    """Consistent header bar with thin mint accent line and clean footer."""
    set_slide_bg(slide, SOFT_CREAM_BG)
    add_rect(slide, 0.0, 0.0, 13.333, 0.78, fill_color=DARK_TEAL)
    add_rect(slide, 0.0, 0.78, 13.333, 0.03, fill_color=MINT_ACCENT)
    add_textbox(slide, 0.48, 0.09, 11.4, 0.60, title, font_size=26, color=WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 12.15, 0.09, 0.72, 0.60, f"{slide_num}/6", font_size=18, color=MINT_ACCENT, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    add_rect(slide, 0.48, 7.12, 12.37, 0.015, fill_color=MINT_ACCENT)
    add_textbox(
        slide, 0.48, 7.15, 12.37, 0.28,
        "Aavishkar Convention 2026  ·  Engineering & Technology  ·  UG",
        font_size=10.5, color=MUTED_TEXT, valign=MSO_ANCHOR.MIDDLE,
    )


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text


def style_table_cell(
    cell,
    text: str,
    font_size: float = 16.0,
    bold: bool = False,
    color: RGBColor = DARK_TEAL,
    fill_color: Optional[RGBColor] = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
):
    if fill_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.07)
    cell.margin_right = Inches(0.07)
    cell.margin_top = Inches(0.02)
    cell.margin_bottom = Inches(0.02)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_NAME
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color


def set_cell_borders(table, border_hex: str = "A8D8C8") -> None:
    for row in table.rows:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            for edge in ("lnL", "lnR", "lnT", "lnB"):
                existing = tcPr.find(qn(f"a:{edge}"))
                if existing is not None:
                    tcPr.remove(existing)
                tcPr.append(
                    parse_xml(
                        f'<a:{edge} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="9525">'
                        f'<a:solidFill><a:srgbClr val="{border_hex}"/></a:solidFill>'
                        f'</a:{edge}>'
                    )
                )


def enable_value_labels(plot, font_size: float, num_fmt: str) -> None:
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.show_value = True
    dl.show_category_name = False
    dl.show_series_name = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.name = FONT_NAME
    dl.font.size = Pt(font_size)
    dl.font.bold = True
    dl.font.color.rgb = DARK_TEAL
    dl.number_format = num_fmt


def build_slide_1(prs: Presentation) -> None:
    """Slide 1: Title only (blind-judging safe)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, LIGHT_BLUE_BG)

    add_rect(slide, 0.0, 0.0, 0.28, 7.5, fill_color=STEEL_BLUE)
    add_rect(slide, 0.28, 0.0, 0.12, 7.5, fill_color=SAGE_GREEN)
    add_rect(slide, 0.90, 0.56, 11.80, 0.03, fill_color=MINT_ACCENT)

    add_textbox(slide, 0.90, 0.92, 11.0, 0.48, "AAVISHKAR CONVENTION – 2026", font_size=22, color=SAGE_GREEN, bold=True)
    add_textbox(
        slide, 0.90, 1.68, 11.75, 1.85,
        "PREDICTIVE URBAN HYDROLOGY &\nMICRO-DRAINAGE CONTROL",
        font_size=42, color=DARK_TEAL, bold=True,
    )
    add_textbox(
        slide, 0.90, 3.62, 11.20, 0.95,
        "SWMM hydraulic modelling of rule-based and predictive control for a Mumbai-inspired urban drainage network, with an offline graph-network forecaster",
        font_size=20, color=MID_SLATE, italic=True,
    )

    add_rect(slide, 0.90, 4.85, 11.40, 0.025, fill_color=MINT_ACCENT)
    add_textbox(
        slide, 0.90, 5.10, 11.40, 0.50,
        "Category: Engineering and Technology     |     Level: UG",
        font_size=20, color=DARK_TEAL, bold=True,
    )
    add_textbox(
        slide, 0.90, 5.75, 11.40, 0.50,
        "Slot No.: ______________          Team / Project Code: ______________",
        font_size=20, color=DARK_TEAL,
    )

    set_notes(
        slide,
        "Good morning. Our project looks at a practical drainage question for flood-prone Mumbai wards: "
        "during heavy monsoon rain, can controlled diversion into nearby drains that still have spare capacity reduce street waterlogging, "
        "and where does gate control reach its physical limit?"
    )


def build_slide_2(prs: Presentation) -> None:
    """Slide 2: Problem + Solution (<=12-word bullets) + Action Scene + Native Diversion Diagram + USP."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shell(slide, "Problem statement and our solution", 2)

    add_rect(slide, 0.48, 1.12, 5.75, 0.40, fill_color=STEEL_BLUE, rounded=True)
    add_textbox(slide, 0.48, 1.12, 5.75, 0.40, "THE PROBLEM", font_size=16, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        slide, 0.48, 1.60, 5.75, 1.85,
        [
            "Monsoon rain overloads junctions and floods low-lying roads.",
            "Connected drains hold spare capacity unused by gravity flow.",
            "High creek levels slow drainage; repeated SWMM runs are slow.",
        ],
        font_size=16.5, space_after=8.0,
    )

    add_rect(slide, 0.48, 3.60, 5.75, 0.40, fill_color=SAGE_GREEN, rounded=True)
    add_textbox(slide, 0.48, 3.60, 5.75, 0.40, "OUR SOLUTION", font_size=16, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        slide, 0.48, 4.08, 5.75, 1.95,
        [
            "Model drains in EPA SWMM 5.2 and divert excess flow.",
            "Compare rules against 15-minute lookahead predictive control.",
            "Evaluate a separate GCN + GRU forecaster on storms.",
        ],
        font_size=16.5, space_after=8.0,
    )

    # Action Scene (control room engineer + rainy Mumbai street window)
    add_picture_fit(slide, ASSETS_DIR / "s02_control_room_engineer.jpg", 6.50, 1.12, 3.70, 2.74, border_color=MINT_ACCENT)
    add_textbox(
        slide, 6.50, 3.88, 3.70, 0.34,
        "Municipal drainage control room",
        font_size=16, color=MUTED_TEXT, italic=True, align=PP_ALIGN.CENTER, margin_tb=0.0,
    )

    # Native gate diversion diagram next to the scene
    add_rect(slide, 10.35, 1.12, 2.50, 4.92, fill_color=WHITE, line_color=MINT_ACCENT, line_pt=1.5, rounded=True)
    add_textbox(slide, 10.42, 1.22, 2.36, 0.38, "Diversion logic", font_size=16, color=DARK_TEAL, bold=True, align=PP_ALIGN.CENTER)

    full_c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.95), Inches(1.76), Inches(1.30), Inches(1.08))
    clear_shadow(full_c)
    full_c.fill.solid(); full_c.fill.fore_color.rgb = DARK_TEAL; full_c.line.fill.background()
    add_textbox(slide, 10.95, 2.02, 1.30, 0.56, "Full drain", font_size=16, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_arrow(slide, 11.60, 2.86, 11.60, 3.36, color=SAGE_GREEN, width_pt=2.5)
    add_rect(slide, 10.92, 3.38, 1.36, 0.52, fill_color=LIGHT_BLUE_BG, line_color=STEEL_BLUE, line_pt=1.75, rounded=True)
    add_textbox(slide, 10.92, 3.38, 1.36, 0.52, "Gate", font_size=16, color=DARK_TEAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_arrow(slide, 11.60, 3.92, 11.60, 4.44, color=SAGE_GREEN, width_pt=2.5)

    spare_c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.88), Inches(4.46), Inches(1.44), Inches(1.16))
    clear_shadow(spare_c)
    spare_c.fill.solid(); spare_c.fill.fore_color.rgb = MINT_ACCENT
    spare_c.line.color.rgb = SAGE_GREEN; spare_c.line.width = Pt(2.0)
    add_textbox(slide, 10.88, 4.74, 1.44, 0.60, "Spare room", font_size=16, color=DARK_TEAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Compact differentiators card under scene image
    add_rect(slide, 6.50, 4.28, 3.70, 1.76, fill_color=LIGHT_BLUE_BG, line_color=STEEL_BLUE, line_pt=1.25, rounded=True)
    add_textbox(slide, 6.60, 4.34, 3.50, 0.34, "WHAT MAKES IT DIFFERENT", font_size=16, color=DARK_TEAL, bold=True)
    add_bullets(
        slide, 6.56, 4.68, 3.58, 1.32,
        [
            "Moderate & cloudburst regimes.",
            "Overflow defect found & fixed.",
            "Forecaster kept offline.",
        ],
        font_size=16, space_after=3.0,
    )

    # Visible USP line across bottom
    add_rect(slide, 0.48, 6.18, 12.37, 0.78, fill_color=PASTEL_MINT, line_color=SAGE_GREEN, line_pt=1.75, rounded=True)
    add_textbox(
        slide, 0.62, 6.22, 12.10, 0.70,
        "USP: Capacity-aware diversion with a 90% basin cutoff and 95% receiving-node guard across tides, faults and cloudbursts.",
        font_size=16.5, color=DARK_TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        "During heavy Mumbai rain, some road drains overflow while nearby drains still have empty room. "
        "Gravity alone does not balance that load, and high creek water slows drainage out to sea. "
        "In EPA SWMM 5.2, we placed controllable gates between overloaded junctions and drains with spare capacity, "
        "comparing simple threshold rules against a 15-minute predictive controller while keeping a neural forecaster offline. "
        "Strict 90% storage limits stop diverted water from spilling elsewhere, and we show both gains and physical limits."
    )


def build_slide_3(prs: Presentation) -> None:
    """Slide 3: Technical Approach with dual-branch flow diagrams + 3-frame visual storyboard."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shell(slide, "Technical approach", 3)

    # --- CONTROL BRANCH (Solid) ---
    add_rect(slide, 0.48, 0.94, 12.37, 2.18, fill_color=WHITE, line_color=SAGE_GREEN, line_pt=1.75, rounded=True)
    add_textbox(slide, 0.64, 0.98, 8.20, 0.34, "CONTROL BRANCH — SWMM closed loop", font_size=17, color=SAGE_GREEN, bold=True)
    add_textbox(slide, 9.20, 0.98, 3.50, 0.34, "Active control loop (60 s step)", font_size=16, color=MID_SLATE, italic=True, align=PP_ALIGN.RIGHT)

    ctrl_nodes = [
        ("Inputs\nRain + creek level", DARK_TEAL, WHITE, 0.64),
        ("SWMM Network\n10 nodes, 63 ha\ndynamic wave", STEEL_BLUE, WHITE, 3.09),
        ("Controller\nRules (>55%) or\nMPC (90% cap)", SAGE_GREEN, WHITE, 5.54),
        ("Gates & Basin\n2,640 / 3,600 m³\n& outlet gate", STEEL_BLUE, WHITE, 7.99),
        ("Outputs\nReduced street\nflood volume", PASTEL_MINT, DARK_TEAL, 10.44),
    ]
    for i, (txt, bg, fg, x) in enumerate(ctrl_nodes):
        add_rect(slide, x, 1.38, 2.22, 1.24, fill_color=bg, line_color=SAGE_GREEN if bg == PASTEL_MINT else None, rounded=True)
        add_textbox(slide, x + 0.04, 1.40, 2.14, 1.20, txt, font_size=16, color=fg, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < len(ctrl_nodes) - 1:
            add_arrow(slide, x + 2.23, 2.00, x + 2.44, 2.00, color=DARK_TEAL, width_pt=2.5)

    add_arrow(slide, 4.20, 2.68, 6.65, 2.68, color=MID_SLATE, width_pt=2.0)
    add_textbox(slide, 2.50, 2.74, 5.80, 0.36, "Depth & outfall flow feedback (60 s)", font_size=16, color=MID_SLATE, italic=True, align=PP_ALIGN.CENTER, margin_tb=0.0)

    # --- FORECAST BRANCH (Clearly separate and dashed) ---
    add_rect(slide, 0.48, 3.22, 12.37, 1.64, fill_color=LIGHT_BLUE_BG, line_color=STEEL_BLUE, line_pt=1.75, rounded=True, dashed=True)
    add_textbox(slide, 0.64, 3.26, 8.00, 0.34, "FORECAST BRANCH — separate, not in control loop", font_size=17, color=STEEL_BLUE, bold=True)
    add_textbox(slide, 9.20, 3.26, 3.50, 0.34, "Offline benchmark branch", font_size=16, color=MID_SLATE, italic=True, align=PP_ALIGN.RIGHT)

    fc_nodes = [
        ("100 Storms\n80 train / 20 split", WHITE, STEEL_BLUE, True, 0.64),
        ("GCN + GRU\nGraph + time steps", WHITE, STEEL_BLUE, True, 3.68),
        ("15-Min Forecast\nLevels (R² = 0.90)", WHITE, STEEL_BLUE, True, 6.72),
        ("Future Integration\nSurrogate-driven control", WHITE, DARK_TEAL, True, 9.76),
    ]
    for i, (txt, bg, border, is_dash, x) in enumerate(fc_nodes):
        add_rect(slide, x, 3.68, 2.72, 1.04, fill_color=bg, line_color=border, line_pt=1.75, rounded=True, dashed=is_dash)
        add_textbox(slide, x + 0.04, 3.70, 2.64, 1.00, txt, font_size=16, color=DARK_TEAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < len(fc_nodes) - 1:
            add_arrow(slide, x + 2.74, 4.20, x + 3.02, 4.20, color=STEEL_BLUE, width_pt=2.5, dashed=True)

    # --- 3-FRAME VISUAL STORYBOARD ---
    storyboard = [
        ("s03_rain_creek_inflow.jpg", "1. Rain & creek stage inflow"),
        ("s03_sluice_gate_basin.jpg", "2. Gates & detention basin"),
        ("s03_esp32_controller_bench.jpg", "3. Controller & ESP32 bench"),
    ]
    card_w = 3.96
    gap = 0.245
    for idx, (fname, cap) in enumerate(storyboard):
        x = 0.48 + idx * (card_w + gap)
        add_picture_fit(slide, ASSETS_DIR / fname, x, 4.98, card_w, 1.66, border_color=MINT_ACCENT)
        add_textbox(
            slide, x, 6.66, card_w, 0.36, cap,
            font_size=16, color=MID_SLATE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_tb=0.0,
        )

    set_notes(
        slide,
        "The architecture has two clearly separated branches. "
        "At the top is the solid hydraulic control loop: rainfall and creek levels drive the ten-node dynamic-wave SWMM network. "
        "Every 60 seconds, junction depths feed either simple rules or predictive MPC, which adjusts two diversion gates and the detention outlet. "
        "At the bottom, shown dashed, is our offline forecast branch: a graph-plus-sequence neural network trained on 100 synthetic storms to predict levels 15 minutes ahead "
        "with R-squared 0.90. Connecting it directly to drive the gates is left for future work."
    )


def build_slide_4(prs: Presentation) -> None:
    """Slide 4: Two native charts (linear moderate storms + cloudburst % change), callout, and status table."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shell(slide, "Feasibility and viability", 4)

    # --- Chart A: Moderate storms (linear scale, m3) ---
    add_rect(slide, 0.48, 1.08, 7.00, 2.92, fill_color=WHITE, line_color=MINT_ACCENT, line_pt=1.25, rounded=True)
    chart_a_data = CategoryChartData()
    chart_a_data.categories = ["Design (grav)", "Design (pump)", "July 2024 (grav)", "July 2024 (pump)"]
    chart_a_data.add_series("No control", (3126, 3127, 1765, 1765))
    chart_a_data.add_series("Rule-based", (1890, 1814, 354, 196))
    chart_a_data.add_series("MPC", (1810, 1756, 276, 303))

    frame_a = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.54), Inches(1.12), Inches(6.88), Inches(2.84), chart_a_data
    )
    ca = frame_a.chart
    ca.has_title = True
    ca.chart_title.text_frame.text = "Moderate storms: flood volume (m³, linear scale)"
    ca.chart_title.text_frame.paragraphs[0].font.name = FONT_NAME
    ca.chart_title.text_frame.paragraphs[0].font.size = Pt(16)
    ca.chart_title.text_frame.paragraphs[0].font.bold = True
    ca.chart_title.text_frame.paragraphs[0].font.color.rgb = DARK_TEAL
    ca.has_legend = True
    ca.legend.position = XL_LEGEND_POSITION.BOTTOM
    ca.legend.include_in_layout = False
    ca.legend.font.name = FONT_NAME
    ca.legend.font.size = Pt(11.5)
    ca.value_axis.maximum_scale = 3800
    ca.value_axis.minimum_scale = 0
    ca.value_axis.tick_labels.font.name = FONT_NAME
    ca.value_axis.tick_labels.font.size = Pt(10.5)
    ca.category_axis.tick_labels.font.name = FONT_NAME
    ca.category_axis.tick_labels.font.size = Pt(11)

    enable_value_labels(ca.plots[0], 9.5, "#,##0")
    for s_idx, ser in enumerate(ca.series):
        ser.invert_if_negative = False
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = [MINT_ACCENT, STEEL_BLUE, DARK_TEAL][s_idx]

    # --- Chart B: Cloudburst % change vs No control ---
    add_rect(slide, 0.48, 4.10, 7.00, 2.90, fill_color=WHITE, line_color=MINT_ACCENT, line_pt=1.25, rounded=True)
    chart_b_data = CategoryChartData()
    chart_b_data.categories = ["Early peak", "Center peak", "Late peak", "Center, 3.15 m tide"]
    chart_b_data.add_series("Rule-based", (1.7, 1.1, 0.7, 1.1))
    chart_b_data.add_series("MPC", (-2.6, -2.5, -2.5, -2.5))

    frame_b = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.54), Inches(4.14), Inches(6.88), Inches(2.82), chart_b_data
    )
    cb = frame_b.chart
    cb.has_title = True
    cb.chart_title.text_frame.text = "198 mm cloudburst (gravity): % change vs No control"
    cb.chart_title.text_frame.paragraphs[0].font.name = FONT_NAME
    cb.chart_title.text_frame.paragraphs[0].font.size = Pt(16)
    cb.chart_title.text_frame.paragraphs[0].font.bold = True
    cb.chart_title.text_frame.paragraphs[0].font.color.rgb = DARK_TEAL
    cb.has_legend = True
    cb.legend.position = XL_LEGEND_POSITION.BOTTOM
    cb.legend.include_in_layout = False
    cb.legend.font.name = FONT_NAME
    cb.legend.font.size = Pt(11.5)
    cb.value_axis.minimum_scale = -4.0
    cb.value_axis.maximum_scale = 3.0
    cb.value_axis.tick_labels.font.name = FONT_NAME
    cb.value_axis.tick_labels.font.size = Pt(10.5)
    cb.value_axis.tick_labels.number_format = '+0.0"%";-0.0"%";0"%"'
    cb.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    cb.category_axis.tick_labels.font.name = FONT_NAME
    cb.category_axis.tick_labels.font.size = Pt(11)

    enable_value_labels(cb.plots[0], 10.0, '+0.0"%";-0.0"%";0"%"')
    for s_idx, ser in enumerate(cb.series):
        ser.invert_if_negative = False
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = [STEEL_BLUE, SAGE_GREEN][s_idx]

    # --- Right column: Concrete Engineering Readiness Table ---
    tbl_shape = slide.shapes.add_table(6, 2, Inches(7.68), Inches(1.08), Inches(5.17), Inches(2.88))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.77)
    tbl.columns[1].width = Inches(2.40)
    rows_data = [
        ("Component", "Current Scope"),
        ("SWMM, rules & MPC", "22 paired runs + faults"),
        ("July 2024 ERA5 replay", "118 mm hourly rain"),
        ("GCN + GRU forecaster", "Offline (R² = 0.90)"),
        ("Wokwi ESP32 link", "Virtual hardware loop"),
        ("Field gauges & calibration", "Next phase"),
    ]
    for r_idx, (c0, c1) in enumerate(rows_data):
        tbl.rows[r_idx].height = Inches(0.46)
        hdr = r_idx == 0
        bg = DARK_TEAL if hdr else (WHITE if r_idx % 2 == 1 else LIGHT_BLUE_BG)
        fg = WHITE if hdr else DARK_TEAL
        style_table_cell(tbl.cell(r_idx, 0), c0, font_size=16, bold=hdr, color=fg, fill_color=bg)
        style_table_cell(tbl.cell(r_idx, 1), c1, font_size=16, bold=hdr, color=fg, fill_color=bg)
    set_cell_borders(tbl, "A8D8C8")

    # Explicit non-superiority callout cleanly below table
    add_rect(slide, 7.68, 4.18, 5.17, 1.38, fill_color=WARM_CREAM, line_color=WARM_BORDER, line_pt=1.75, rounded=True)
    add_rect(slide, 7.68, 4.18, 0.14, 1.38, fill_color=WARM_BORDER)
    add_textbox(
        slide, 7.90, 4.24, 4.88, 1.26,
        "MPC is not best everywhere: rules beat MPC on the pumped July 2024 replay (196 vs 303 m³).",
        font_size=16, color=DARK_TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )

    # Bottom viability summary
    add_rect(slide, 7.68, 5.72, 5.17, 1.28, fill_color=PASTEL_MINT, line_color=SAGE_GREEN, line_pt=1.25, rounded=True)
    add_textbox(
        slide, 7.80, 5.78, 4.94, 1.16,
        "Effective where spare room exists; basin volume limits cloudburst gains. 59 unit checks pass; field calibration next.",
        font_size=16, color=DARK_TEAL, valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        "On the top left, using a linear scale for moderate storms, controlled diversion cuts flood volume "
        "from 3,126 to 1,810 cubic metres in the design storm, and from 1,765 down to 276 in the July 2024 gravity replay. "
        "Importantly, MPC is not best everywhere: on the pumped July replay, simple rules beat MPC, 196 versus 303 cubic metres. "
        "Below that, in a severe 198-millimetre cloudburst, rules slightly worsen flooding by about 1%, while MPC trims only about 2.5% because the basin fills up. "
        "The table summarizes the scope of each module, from SWMM control runs to the next field-calibration step."
    )


def build_slide_5(prs: Presentation) -> None:
    """Slide 5: Left action scene + Right stakeholder horizontal strips + Bottom 4 KPI cards."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shell(slide, "Impacts and benefits", 5)

    add_picture_fit(slide, ASSETS_DIR / "s05_monsoon_flooded_road.jpg", 0.48, 1.12, 4.85, 3.42, border_color=MINT_ACCENT)
    add_rect(slide, 0.48, 4.58, 4.85, 0.56, fill_color=LIGHT_BLUE_BG, line_color=MINT_ACCENT, line_pt=1.0, rounded=True)
    add_textbox(
        slide, 0.54, 4.60, 4.73, 0.52,
        "Monsoon road flooding and drain clearing",
        font_size=16, color=MID_SLATE, italic=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_tb=0.0,
    )

    stakeholders = [
        ("Drain operators", STEEL_BLUE, "Reasoned gate actions, sensor-fault fallback, and stress checks across tides and faults."),
        ("Planners", SAGE_GREEN, "Quantifies how far spare capacity helps before excavation; pinpoints pipe and basin limits."),
        ("Residents (potential)", DARK_TEAL, "Potential relief during moderate monsoon rain; extreme cloudbursts still need larger drains."),
    ]
    for idx, (head, hcol, body) in enumerate(stakeholders):
        y = 1.12 + idx * 1.38
        add_rect(slide, 5.58, y, 7.27, 1.24, fill_color=WHITE, line_color=hcol, line_pt=1.25, rounded=True)
        add_rect(slide, 5.58, y, 2.25, 1.24, fill_color=hcol)
        add_textbox(slide, 5.64, y + 0.08, 2.13, 1.08, head, font_size=17, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, 7.95, y + 0.08, 4.80, 1.08, body, font_size=16, color=DARK_TEAL, valign=MSO_ANCHOR.MIDDLE)

    kpis = [
        ("−40 to −44%", "Design storm flood volume"),
        ("−80 to −89%", "July 2024 ERA5 replay"),
        ("−2 to −4%", "198 mm cloudburst"),
        ("0.00 m³", "Basin overflow (MPC)"),
    ]
    card_w = 2.92
    gap = 0.23
    for idx, (val, sub) in enumerate(kpis):
        x = 0.48 + idx * (card_w + gap)
        add_rect(slide, x, 5.30, card_w, 1.32, fill_color=PASTEL_MINT, line_color=SAGE_GREEN, line_pt=1.5, rounded=True)
        add_textbox(slide, x + 0.06, 5.36, card_w - 0.12, 0.56, val, font_size=26, color=DARK_TEAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.08, 5.92, card_w - 0.16, 0.64, sub, font_size=16, color=MID_SLATE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.TOP)

    add_textbox(
        slide, 0.48, 6.68, 12.37, 0.36,
        "Modelled values from EPA SWMM 5.2 runs; field calibration with municipal records is needed before public claims.",
        font_size=16, color=MUTED_TEXT, italic=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_tb=0.0,
    )

    set_notes(
        slide,
        "Here is how the results map to people on the ground. "
        "Drain operators get transparent gate decisions and an automatic fallback to rules when sensors fail. "
        "Planners get a quantitative benchmark showing how much spare drain capacity can help before digging, and exactly where storage upgrades are needed. "
        "For residents, this points to potential flood relief in moderate storms, alongside an honest warning that extreme cloudbursts still require larger physical drains. "
        "Across our SWMM runs, flood volume drops 40 to 44% in the design storm, 80 to 89% in the July replay, 2 to 4% in the cloudburst, with zero basin overflow."
    )


def build_slide_6(prs: Presentation) -> None:
    """Slide 6: Top split (Current vs Proposed table + workers desilting scene), Bottom 10 references >= 12pt."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shell(slide, "Research, references and how we differ", 6)

    tbl_shape = slide.shapes.add_table(6, 3, Inches(0.48), Inches(1.08), Inches(8.32), Inches(2.76))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(1.42)
    tbl.columns[1].width = Inches(3.05)
    tbl.columns[2].width = Inches(3.85)
    rows_data = [
        ("Aspect", "Current approach", "Our approach"),
        ("Warning", "iFLOWS-Mumbai (6–72 h)", "Junction-level overload study"),
        ("Operation", "Passive gravity flow", "Rule or MPC into spare room"),
        ("Forecast", "Repeated SWMM runs", "GCN + GRU, 15 min (~75× fast)"),
        ("Safety", "Not applicable", "Basin guard, fault fallback, tide"),
        ("Evidence", "Field-calibrated models", "SWMM bench; field calibration next"),
    ]
    for r_idx, (c0, c1, c2) in enumerate(rows_data):
        tbl.rows[r_idx].height = Inches(0.44)
        hdr = r_idx == 0
        bg = DARK_TEAL if hdr else (WHITE if r_idx % 2 == 1 else LIGHT_BLUE_BG)
        fg = WHITE if hdr else DARK_TEAL
        style_table_cell(tbl.cell(r_idx, 0), c0, font_size=16, bold=True, color=fg, fill_color=bg)
        style_table_cell(tbl.cell(r_idx, 1), c1, font_size=16, bold=hdr, color=fg, fill_color=bg)
        style_table_cell(tbl.cell(r_idx, 2), c2, font_size=16, bold=hdr, color=fg, fill_color=bg)
    set_cell_borders(tbl, "A8D8C8")

    # Top-right: 3rd action scene (workers desilting a roadside catch basin)
    add_picture_fit(slide, ASSETS_DIR / "s06_workers_desilting_basin.jpg", 9.00, 1.08, 3.85, 2.58, border_color=MINT_ACCENT)
    add_textbox(
        slide, 9.00, 3.68, 3.85, 0.38,
        "Roadside catch-basin desilting",
        font_size=16, color=MUTED_TEXT, italic=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_tb=0.0,
    )

    # Bottom: References (>= 12 pt)
    add_rect(slide, 0.48, 4.12, 12.37, 2.90, fill_color=WHITE, line_color=MINT_ACCENT, line_pt=1.25, rounded=True)
    add_textbox(slide, 0.60, 4.16, 4.00, 0.34, "References", font_size=16, color=SAGE_GREEN, bold=True, margin_tb=0.0)

    refs_left = (
        "[1] Rossman & Simon (2022). SWMM User's Manual v5.2. US EPA.\n"
        "[2] Zhang et al. (2024). GNN surrogate for urban drainage. Water Res. 263, 122142.\n"
        "[3] Garzón et al. (2024). Metamodeling nodal depths with GNNs. Water Res. 266, 122396.\n"
        "[4] Sun et al. (2020). MPC-enabled SWMM, Astlingen RTC. Water 12(4), 1034.\n"
        "[5] Ministry of Earth Sciences (2020). iFLOWS-Mumbai. Govt. of India."
    )
    refs_right = (
        "[6] Dantzer & Kerkez (2024). Linear feedback control of drainage. Water Sci. Technol. 89(11).\n"
        "[7] Kipf & Welling (2017). Graph Convolutional Networks. ICLR.\n"
        "[8] Cho et al. (2014). GRU encoder–decoder. Proc. EMNLP, 1724–1734.\n"
        "[9] Muñoz-Sabater et al. (2021). ERA5-Land. Earth Syst. Sci. Data 13(9), 4349–4383.\n"
        "[10] The Indian Express (2024, July 8). Mumbai rain, BMC AWS totals (220.2 & 176.3 mm)."
    )
    add_textbox(slide, 0.60, 4.52, 5.98, 2.42, refs_left, font_size=12, color=MID_SLATE, margin_tb=0.02)
    add_rect(slide, 6.66, 4.56, 0.015, 2.30, fill_color=MINT_ACCENT)
    add_textbox(slide, 6.76, 4.52, 5.98, 2.42, refs_right, font_size=12, color=MID_SLATE, margin_tb=0.02)

    set_notes(
        slide,
        "To place our work in context, iFLOWS-Mumbai warns the city 6 to 72 hours ahead of heavy rain. "
        "Our study complements that early warning by evaluating junction-level gate diversion inside the drains, "
        "using simple rules or predictive MPC alongside safety guards for basin overflow and sensor faults. "
        "As the field photo shows, clearing silt from roadside catch basins remains essential alongside any automated gate control. "
        "All ten references for the hydraulic model, neural architecture, and Mumbai rainfall data are listed below, and field calibration is our next step."
    )


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)

    build_slide_1(prs)
    build_slide_2(prs)
    build_slide_3(prs)
    build_slide_4(prs)
    build_slide_5(prs)
    build_slide_6(prs)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"Saved polished deck: {OUT_PPTX}")


if __name__ == "__main__":
    main()
