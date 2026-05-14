from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER


POS_COLORS_RGB = {
    "QB": colors.HexColor("#E74C3C"),
    "RB": colors.HexColor("#2ECC71"),
    "WR": colors.HexColor("#3498DB"),
    "TE": colors.HexColor("#F39C12"),
}


def export_pdf(rankings: list[dict], path: str) -> None:
    doc = SimpleDocTemplate(
        path,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "title",
        parent=styles["Normal"],
        fontSize=18,
        fontName="Helvetica-Bold",
        alignment=TA_CENTER,
        spaceAfter=16,
    )

    elements = [
        Paragraph("Fantasy Football Rankings", title_style),
        Spacer(1, 0.1 * inch),
    ]

    headers = ["Rank", "Trend", "Pos", "Player", "Team", "Age", "PPR Pts"]
    col_widths = [0.5 * inch, 0.4 * inch, 0.5 * inch, 2.4 * inch, 0.6 * inch, 0.5 * inch, 0.7 * inch]

    data = [headers]
    for player in rankings:
        data.append([
            str(player.get("rank", "")),
            player.get("trend", "→"),
            player.get("position", ""),
            player.get("name", ""),
            player.get("team", ""),
            str(player.get("age", "")),
            str(player.get("ppr_points", "")),
        ])

    table = Table(data, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111111")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#AAAAAA")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#1E1E1E"), colors.HexColor("#1A1A1A")]),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#EEEEEE")),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ALIGN", (3, 1), (3, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#2A2A2A")),
        ("ROWHEIGHT", (0, 0), (-1, -1), 18),
    ]

    # Color position cells
    for i, player in enumerate(rankings, start=1):
        pos = player.get("position", "")
        col = POS_COLORS_RGB.get(pos, colors.HexColor("#555555"))
        style_cmds.append(("BACKGROUND", (2, i), (2, i), col))
        style_cmds.append(("TEXTCOLOR", (2, i), (2, i), colors.white))
        style_cmds.append(("FONTNAME", (2, i), (2, i), "Helvetica-Bold"))

        # Trend color
        trend = player.get("trend", "→")
        if trend == "↑":
            style_cmds.append(("TEXTCOLOR", (1, i), (1, i), colors.HexColor("#2ECC71")))
        elif trend == "↓":
            style_cmds.append(("TEXTCOLOR", (1, i), (1, i), colors.HexColor("#E74C3C")))

        # PPR pts gold
        style_cmds.append(("TEXTCOLOR", (6, i), (6, i), colors.HexColor("#F0C040")))
        style_cmds.append(("FONTNAME", (6, i), (6, i), "Helvetica-Bold"))

    table.setStyle(TableStyle(style_cmds))
    elements.append(table)

    doc.build(elements)
