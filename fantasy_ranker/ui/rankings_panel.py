from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea,
    QFrame, QHBoxLayout, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


POSITION_COLORS = {
    "QB": "#e74c3c",
    "RB": "#2ecc71",
    "WR": "#3498db",
    "TE": "#f39c12",
}

TREND_COLORS = {
    "↑": "#2ecc71",
    "↓": "#e74c3c",
    "→": "#888",
}


class PositionHeader(QFrame):
    def __init__(self, pos: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(24)
        color = POSITION_COLORS.get(pos, "#555")
        self.setStyleSheet(f"background: #111; border-left: 3px solid {color};")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)

        lbl = QLabel(pos)
        lbl.setStyleSheet(f"color: {color}; font-size: 10px; font-weight: bold; letter-spacing: 1px;")
        layout.addWidget(lbl)
        layout.addStretch()


class RankingRow(QFrame):
    def __init__(self, player: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("rankRow")
        self.setFixedHeight(38)
        self.setStyleSheet(
            "#rankRow { background: #1e1e1e; border-bottom: 1px solid #2a2a2a; }"
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        pos_rank = player.get("pos_rank", player.get("rank", ""))
        rank_label = QLabel(str(pos_rank))
        rank_label.setFixedWidth(24)
        rank_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        rank_label.setStyleSheet("color: #666; font-size: 11px;")

        trend = player.get("trend", "→")
        trend_label = QLabel(trend)
        trend_label.setFixedWidth(14)
        trend_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        trend_label.setStyleSheet(f"color: {TREND_COLORS.get(trend, '#888')}; font-size: 13px;")

        name_label = QLabel(player.get("name", ""))
        name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        name_label.setStyleSheet("color: #eee; font-size: 12px;")
        name_label.setTextFormat(Qt.TextFormat.PlainText)

        layout.addWidget(rank_label)
        layout.addWidget(trend_label)
        layout.addWidget(name_label)


class RankingsPanel(QWidget):
    def __init__(self, max_visible: int = 20, parent=None):
        super().__init__(parent)
        self.max_visible = max_visible
        self._setup_ui()

    def _setup_ui(self):
        self.setFixedWidth(220)
        self.setStyleSheet("background-color: #181818;")

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        header = QLabel("Live Rankings")
        header_font = QFont()
        header_font.setPointSize(11)
        header_font.setBold(True)
        header.setFont(header_font)
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setFixedHeight(40)
        header.setStyleSheet(
            "background-color: #111; color: #aaa; border-bottom: 1px solid #2a2a2a;"
        )

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            "QScrollArea { border: none; }"
            "QScrollBar:vertical { background: #181818; width: 6px; }"
            "QScrollBar::handle:vertical { background: #333; border-radius: 3px; }"
        )

        self.list_widget = QWidget()
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setSpacing(0)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.addStretch()

        self.scroll.setWidget(self.list_widget)

        self.pending_label = QLabel("Rankings update\nafter each pick")
        self.pending_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pending_label.setStyleSheet("color: #444; font-size: 12px; padding: 16px;")

        layout.addWidget(header)
        layout.addWidget(self.scroll)
        layout.addWidget(self.pending_label)
        self.pending_label.hide()

    def update_rankings(self, rankings: list[dict]) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not rankings:
            self.pending_label.show()
            return

        self.pending_label.hide()

        # Group by position, insert headers
        current_pos = None
        shown = 0
        for player in rankings:
            if shown >= self.max_visible:
                break
            pos = player.get("position", "")
            if pos != current_pos:
                header = PositionHeader(pos)
                self.list_layout.insertWidget(self.list_layout.count() - 1, header)
                current_pos = pos
            row = RankingRow(player)
            self.list_layout.insertWidget(self.list_layout.count() - 1, row)
            shown += 1
