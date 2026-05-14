from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from ui.rankings_panel import POSITION_COLORS


POSITION_META = {
    "QB": {
        "label": "Quarterbacks",
        "desc": "Signal callers only",
        "icon": "🎯",
    },
    "RB": {
        "label": "Running Backs",
        "desc": "Rushers & pass-catchers",
        "icon": "💨",
    },
    "WR": {
        "label": "Wide Receivers",
        "desc": "Pass catchers downfield",
        "icon": "⚡",
    },
    "TE": {
        "label": "Tight Ends",
        "desc": "Hybrid pass/block threats",
        "icon": "🔒",
    },
}

POSITION_ORDER = ["QB", "RB", "WR", "TE"]


class PositionCard(QFrame):
    """Toggleable card for a single position."""

    toggled = pyqtSignal(str, bool)  # position, selected

    def __init__(self, pos: str, count: int, selected: bool = True, parent=None):
        super().__init__(parent)
        self.pos = pos
        self.selected = selected
        self.count = count
        self.setObjectName("posCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(200, 160)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        meta = POSITION_META.get(pos, {})
        color = POSITION_COLORS.get(pos, "#888")

        icon_lbl = QLabel(meta.get("icon", ""))
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 28px;")

        pos_lbl = QLabel(pos)
        pos_font = QFont()
        pos_font.setPointSize(20)
        pos_font.setBold(True)
        pos_lbl.setFont(pos_font)
        pos_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_lbl = QLabel(meta.get("label", pos))
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet("font-size: 12px;")

        count_lbl = QLabel(f"{count} players")
        count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count_lbl.setStyleSheet("font-size: 11px;")

        # Checkmark overlay
        self.check_lbl = QLabel("✓")
        self.check_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.check_lbl.setFixedHeight(20)
        self.check_lbl.setStyleSheet(f"color: {color}; font-size: 14px; font-weight: bold;")

        layout.addWidget(icon_lbl)
        layout.addWidget(pos_lbl)
        layout.addWidget(name_lbl)
        layout.addWidget(count_lbl)
        layout.addWidget(self.check_lbl)

        self._color = color
        self._pos_lbl = pos_lbl
        self._name_lbl = name_lbl
        self._count_lbl = count_lbl
        self._apply_style()

    def _apply_style(self):
        color = self._color
        if self.selected:
            self.setStyleSheet(
                f"#posCard {{ background: #1e1e1e; border: 2px solid {color};"
                f"border-radius: 12px; }}"
            )
            self._pos_lbl.setStyleSheet(f"color: {color}; font-size: 20px;")
            self._name_lbl.setStyleSheet("color: #ccc; font-size: 12px;")
            self._count_lbl.setStyleSheet("color: #666; font-size: 11px;")
            self.check_lbl.show()
        else:
            self.setStyleSheet(
                "#posCard { background: #161616; border: 2px solid #2a2a2a;"
                "border-radius: 12px; }"
            )
            self._pos_lbl.setStyleSheet("color: #444; font-size: 20px;")
            self._name_lbl.setStyleSheet("color: #444; font-size: 12px;")
            self._count_lbl.setStyleSheet("color: #333; font-size: 11px;")
            self.check_lbl.hide()

    def mousePressEvent(self, event):
        self.selected = not self.selected
        self._apply_style()
        self.toggled.emit(self.pos, self.selected)

    def enterEvent(self, event):
        if not self.selected:
            self.setStyleSheet(
                "#posCard { background: #1a1a1a; border: 2px solid #3a3a3a;"
                "border-radius: 12px; }"
            )

    def leaveEvent(self, event):
        self._apply_style()

    def set_selected(self, val: bool):
        self.selected = val
        self._apply_style()


class PositionSelectScreen(QWidget):
    back_requested = pyqtSignal()
    start_requested = pyqtSignal(list)  # list of selected position strings

    def __init__(self, player_counts: dict[str, int], parent=None):
        super().__init__(parent)
        self._player_counts = player_counts
        self._selected: set[str] = set(POSITION_ORDER)
        self._cards: dict[str, PositionCard] = {}
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Top bar with back button
        top_bar = QWidget()
        top_bar.setFixedHeight(56)
        top_bar.setStyleSheet("background: #111; border-bottom: 1px solid #1e1e1e;")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(24, 0, 32, 0)

        btn_back = QPushButton("← Back")
        btn_back.setFixedHeight(32)
        btn_back.setFixedWidth(80)
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.setStyleSheet(
            "QPushButton { background: transparent; color: #888; border: none; font-size: 13px; }"
            "QPushButton:hover { color: #ccc; }"
        )
        btn_back.clicked.connect(self.back_requested.emit)

        app_name = QLabel("🏈  Fantasy Football Ranker")
        app_font = QFont()
        app_font.setPointSize(13)
        app_font.setBold(True)
        app_name.setFont(app_font)
        app_name.setStyleSheet("color: #aaa;")

        top_layout.addWidget(btn_back)
        top_layout.addStretch()
        top_layout.addWidget(app_name)
        top_layout.addStretch()
        top_layout.addSpacing(80)  # balance the back button

        # Content
        content = QWidget()
        content.setStyleSheet("background: #161616;")
        content_layout = QVBoxLayout(content)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(32)
        content_layout.setContentsMargins(48, 48, 48, 48)

        # Heading
        heading = QLabel("Choose Positions to Rank")
        heading_font = QFont()
        heading_font.setPointSize(22)
        heading_font.setBold(True)
        heading.setFont(heading_font)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("color: #fff;")

        sub = QLabel("Select which positions you want included. All are on by default.")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #666; font-size: 13px;")

        # Cards row
        cards_row = QWidget()
        cards_layout = QHBoxLayout(cards_row)
        cards_layout.setSpacing(20)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        for pos in POSITION_ORDER:
            count = self._player_counts.get(pos, 0)
            card = PositionCard(pos, count, selected=True)
            card.toggled.connect(self._on_toggle)
            self._cards[pos] = card
            cards_layout.addWidget(card)

        # Player count summary
        self.summary_label = QLabel("")
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary_label.setStyleSheet("color: #777; font-size: 13px;")
        self._update_summary()

        # Start button
        self.btn_start = QPushButton("Start Ranking →")
        self.btn_start.setFixedSize(240, 52)
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.setStyleSheet(
            "QPushButton { background: #3498db; color: white; border-radius: 10px;"
            "font-size: 16px; font-weight: bold; }"
            "QPushButton:hover { background: #2980b9; }"
            "QPushButton:disabled { background: #2a2a2a; color: #444; }"
        )
        self.btn_start.clicked.connect(self._on_start)

        content_layout.addWidget(heading)
        content_layout.addWidget(sub)
        content_layout.addSpacing(8)
        content_layout.addWidget(cards_row)
        content_layout.addWidget(self.summary_label)
        content_layout.addSpacing(8)
        content_layout.addWidget(self.btn_start, alignment=Qt.AlignmentFlag.AlignCenter)

        outer.addWidget(top_bar)
        outer.addWidget(content, 1)

    def _on_toggle(self, pos: str, selected: bool):
        if selected:
            self._selected.add(pos)
        else:
            self._selected.discard(pos)

        self.btn_start.setEnabled(len(self._selected) > 0)
        self._update_summary()

    def _update_summary(self):
        total = sum(self._player_counts.get(p, 0) for p in self._selected)
        if not self._selected:
            self.summary_label.setText("Select at least one position to continue")
            self.summary_label.setStyleSheet("color: #e74c3c; font-size: 13px;")
        else:
            pos_str = " · ".join(p for p in POSITION_ORDER if p in self._selected)
            self.summary_label.setText(f"{total} players  ·  {pos_str}")
            self.summary_label.setStyleSheet("color: #777; font-size: 13px;")

    def _on_start(self):
        if self._selected:
            self.start_requested.emit(sorted(self._selected))

    def reset_to_all(self):
        """Reset all cards to selected (called when entering from Start New)."""
        self._selected = set(POSITION_ORDER)
        for card in self._cards.values():
            card.set_selected(True)
        self.btn_start.setEnabled(True)
        self._update_summary()
