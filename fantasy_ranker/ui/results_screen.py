from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from ui.rankings_panel import POSITION_COLORS, TREND_COLORS

POSITION_NAMES = {
    "QB": "Quarterbacks",
    "RB": "Running Backs",
    "WR": "Wide Receivers",
    "TE": "Tight Ends",
}


class PositionGroupHeader(QFrame):
    def __init__(self, pos: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(32)
        color = POSITION_COLORS.get(pos, "#555")
        self.setStyleSheet(
            f"background: #141414; border-left: 4px solid {color}; border-bottom: 1px solid #2a2a2a;"
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 14, 0)

        lbl = QLabel(POSITION_NAMES.get(pos, pos))
        lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: bold; letter-spacing: 1px;")
        layout.addWidget(lbl)
        layout.addStretch()


class ResultRow(QFrame):
    def __init__(self, player: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("resultRow")
        self.setFixedHeight(42)

        is_even = player.get("pos_rank", player.get("rank", 0)) % 2 == 0
        bg = "#1a1a1a" if is_even else "#1e1e1e"
        self.setStyleSheet(f"#resultRow {{ background: {bg}; border-bottom: 1px solid #252525; }}")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(12)

        pos_rank = player.get("pos_rank", player.get("rank", ""))
        rank_label = QLabel(str(pos_rank))
        rank_label.setFixedWidth(32)
        rank_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bold = QFont()
        bold.setBold(True)
        bold.setPointSize(12)
        rank_label.setFont(bold)
        rank_label.setStyleSheet("color: #aaa;")

        trend = player.get("trend", "→")
        trend_label = QLabel(trend)
        trend_label.setFixedWidth(20)
        trend_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        trend_label.setStyleSheet(f"color: {TREND_COLORS.get(trend, '#888')}; font-size: 15px;")

        name_label = QLabel(player.get("name", ""))
        name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        name_font = QFont()
        name_font.setPointSize(12)
        name_label.setFont(name_font)
        name_label.setStyleSheet("color: #eee;")

        team_label = QLabel(player.get("team", ""))
        team_label.setFixedWidth(36)
        team_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        team_label.setStyleSheet("color: #666; font-size: 12px;")

        age_label = QLabel(f"Age {player.get('age', '')}")
        age_label.setFixedWidth(52)
        age_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        age_label.setStyleSheet("color: #666; font-size: 12px;")

        pts_label = QLabel(f"{player.get('ppr_points', 0)} pts")
        pts_label.setFixedWidth(68)
        pts_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        pts_label.setStyleSheet("color: #f0c040; font-size: 12px; font-weight: bold;")

        layout.addWidget(rank_label)
        layout.addWidget(trend_label)
        layout.addWidget(name_label)
        layout.addWidget(team_label)
        layout.addWidget(age_label)
        layout.addWidget(pts_label)


class ResultsScreen(QWidget):
    new_session_requested = pyqtSignal()
    export_requested = pyqtSignal(str)  # format: "csv", "excel", "pdf"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QWidget()
        header.setFixedHeight(64)
        header.setStyleSheet("background: #111; border-bottom: 1px solid #2a2a2a;")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 12, 24, 12)

        title = QLabel("Your Fantasy Football Rankings")
        title_font = QFont()
        title_font.setPointSize(17)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #fff;")
        header_layout.addWidget(title)

        # Column headers
        col_header = QWidget()
        col_header.setFixedHeight(28)
        col_header.setStyleSheet("background: #141414; border-bottom: 1px solid #2a2a2a;")
        col_layout = QHBoxLayout(col_header)
        col_layout.setContentsMargins(16, 0, 16, 0)
        col_layout.setSpacing(12)

        for text, width, align in [
            ("#", 32, Qt.AlignmentFlag.AlignRight),
            ("", 20, Qt.AlignmentFlag.AlignCenter),
            ("Player", None, Qt.AlignmentFlag.AlignLeft),
            ("Team", 36, Qt.AlignmentFlag.AlignCenter),
            ("Age", 52, Qt.AlignmentFlag.AlignCenter),
            ("PPR Pts", 68, Qt.AlignmentFlag.AlignRight),
        ]:
            lbl = QLabel(text)
            lbl.setAlignment(align | Qt.AlignmentFlag.AlignVCenter)
            lbl.setStyleSheet("color: #555; font-size: 10px; font-weight: bold;")
            if width:
                lbl.setFixedWidth(width)
            else:
                lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            col_layout.addWidget(lbl)

        # Scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            "QScrollArea { border: none; background: #1a1a1a; }"
            "QScrollBar:vertical { background: #1a1a1a; width: 6px; }"
            "QScrollBar::handle:vertical { background: #333; border-radius: 3px; }"
        )

        self.list_widget = QWidget()
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setSpacing(0)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_widget)

        # Export toolbar
        toolbar = QWidget()
        toolbar.setFixedHeight(56)
        toolbar.setStyleSheet("background: #111; border-top: 1px solid #2a2a2a;")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(24, 8, 24, 8)
        toolbar_layout.setSpacing(10)

        export_label = QLabel("Export:")
        export_label.setStyleSheet("color: #888; font-size: 13px;")

        btn_csv = self._make_export_btn("CSV", "csv", "#27ae60")
        btn_excel = self._make_export_btn("Excel", "excel", "#2980b9")
        btn_pdf = self._make_export_btn("PDF", "pdf", "#c0392b")

        btn_new = QPushButton("New Session")
        btn_new.setFixedHeight(34)
        btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_new.setStyleSheet(
            "QPushButton { background: #333; color: #ccc; border-radius: 6px;"
            "font-size: 13px; padding: 0 16px; }"
            "QPushButton:hover { background: #444; }"
        )
        btn_new.clicked.connect(self.new_session_requested.emit)

        toolbar_layout.addWidget(export_label)
        toolbar_layout.addWidget(btn_csv)
        toolbar_layout.addWidget(btn_excel)
        toolbar_layout.addWidget(btn_pdf)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(btn_new)

        layout.addWidget(header)
        layout.addWidget(col_header)
        layout.addWidget(self.scroll, 1)
        layout.addWidget(toolbar)

    def _make_export_btn(self, label: str, fmt: str, color: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setFixedHeight(34)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"QPushButton {{ background: {color}; color: white; border-radius: 6px;"
            f"font-size: 13px; font-weight: bold; padding: 0 16px; }}"
            f"QPushButton:hover {{ background: {color}cc; }}"
        )
        btn.clicked.connect(lambda: self.export_requested.emit(fmt))
        return btn

    def set_rankings(self, rankings: list[dict]) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        current_pos = None
        for player in rankings:
            pos = player.get("position", "")
            if pos != current_pos:
                group_header = PositionGroupHeader(pos)
                self.list_layout.insertWidget(self.list_layout.count() - 1, group_header)
                current_pos = pos
            row = ResultRow(player)
            self.list_layout.insertWidget(self.list_layout.count() - 1, row)
