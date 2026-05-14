from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


POS_COLORS = {
    "QB": "E74C3C",
    "RB": "2ECC71",
    "WR": "3498DB",
    "TE": "F39C12",
}

TREND_COLORS = {
    "↑": "2ECC71",
    "↓": "E74C3C",
    "→": "888888",
}


def export_excel(rankings: list[dict], path: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "My Rankings"

    # Title row
    ws.merge_cells("A1:G1")
    title_cell = ws["A1"]
    title_cell.value = "Fantasy Football Rankings"
    title_cell.font = Font(bold=True, size=14, color="FFFFFF")
    title_cell.fill = PatternFill("solid", fgColor="111111")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    # Header row
    headers = ["Rank", "Trend", "Position", "Player", "Team", "Age", "PPR Pts"]
    widths =  [6,      5,       9,          28,       7,      6,     9]

    for col, (header, width) in enumerate(zip(headers, widths), start=1):
        cell = ws.cell(row=2, column=col, value=header)
        cell.font = Font(bold=True, color="AAAAAA", size=10)
        cell.fill = PatternFill("solid", fgColor="1A1A1A")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col)].width = width

    ws.row_dimensions[2].height = 18

    thin = Side(style="thin", color="2A2A2A")
    border = Border(bottom=thin)

    for i, player in enumerate(rankings):
        row = i + 3
        bg = "1E1E1E" if i % 2 == 0 else "1A1A1A"
        fill = PatternFill("solid", fgColor=bg)

        pos = player.get("position", "")
        trend = player.get("trend", "→")

        values = [
            player.get("rank", ""),
            trend,
            pos,
            player.get("name", ""),
            player.get("team", ""),
            player.get("age", ""),
            player.get("ppr_points", ""),
        ]

        for col, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.fill = fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.font = Font(color="EEEEEE", size=11)

        # Color position cell
        pos_cell = ws.cell(row=row, column=3)
        pos_cell.font = Font(bold=True, color="FFFFFF", size=10)
        pos_cell.fill = PatternFill("solid", fgColor=POS_COLORS.get(pos, "555555"))

        # Color trend cell
        trend_cell = ws.cell(row=row, column=2)
        trend_cell.font = Font(color=TREND_COLORS.get(trend, "888888"), size=12)

        # PPR pts gold
        ws.cell(row=row, column=7).font = Font(color="F0C040", bold=True, size=11)

        ws.row_dimensions[row].height = 18

    ws.freeze_panes = "A3"
    wb.save(path)
