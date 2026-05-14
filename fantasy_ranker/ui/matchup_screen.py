from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QFrame, QProgressBar, QSizePolicy, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QKeyEvent, QFont


POSITION_COLORS = {
    "QB": "#e74c3c",
    "RB": "#2ecc71",
    "WR": "#3498db",
    "TE": "#f39c12",
}

POSITION_LABELS = {
    "QB": "Ranking Quarterbacks",
    "RB": "Ranking Running Backs",
    "WR": "Ranking Wide Receivers",
    "TE": "Ranking Tight Ends",
}


class PlayerCard(QFrame):
    clicked = pyqtSignal()

    def __init__(self, side: str, parent=None):
        super().__init__(parent)
        self.player: dict = {}
        self.side = side
        self._locked = False  # ignore clicks briefly after a pick
        self._setup_ui()

    def _setup_ui(self):
        self.setObjectName("playerCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(280, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 28, 24, 28)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._pos_label = QLabel("")
        self._pos_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pos_label.setFixedHeight(32)

        self._name_label = QLabel("")
        name_font = QFont()
        name_font.setPointSize(22)
        name_font.setBold(True)
        self._name_label.setFont(name_font)
        self._name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._name_label.setWordWrap(True)

        self._team_label = QLabel("")
        self._team_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._team_label.setStyleSheet("color: #888; font-size: 16px;")

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #333;")

        self._age_label = QLabel("")
        self._age_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._age_label.setStyleSheet("font-size: 14px; color: #ccc;")

        self._pts_label = QLabel("")
        pts_font = QFont()
        pts_font.setPointSize(15)
        pts_font.setBold(True)
        self._pts_label.setFont(pts_font)
        self._pts_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pts_label.setStyleSheet("color: #f0c040;")

        hint = "← Left Arrow" if self.side == "left" else "Right Arrow →"
        hint_label = QLabel(hint)
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setStyleSheet("color: #555; font-size: 12px; margin-top: 8px;")

        layout.addWidget(self._pos_label)
        layout.addWidget(self._name_label)
        layout.addWidget(self._team_label)
        layout.addWidget(divider)
        layout.addWidget(self._age_label)
        layout.addWidget(self._pts_label)
        layout.addStretch()
        layout.addWidget(hint_label)

        self._apply_style("normal")

    def update_player(self, player: dict):
        self.player = player
        pos = player.get("position", "")
        color = POSITION_COLORS.get(pos, "#888")

        self._pos_label.setText(pos)
        self._pos_label.setStyleSheet(
            f"background-color: {color}; color: white; border-radius: 6px;"
            f"font-weight: bold; font-size: 14px; padding: 4px 12px;"
        )
        self._name_label.setText(player.get("name", ""))
        self._team_label.setText(player.get("team", ""))
        self._age_label.setText(f"Age: {player.get('age', '')}")
        self._pts_label.setText(f"{player.get('ppr_points', 0)} PPR pts")

    def flash_selected(self):
        """Briefly highlight as selected, then reset."""
        self._locked = True
        self._apply_style("selected")
        QTimer.singleShot(180, self._reset_style)

    def _reset_style(self):
        self._locked = False
        self._apply_style("normal")

    def _apply_style(self, state: str):
        if state == "selected":
            bg, border = "#1a3a1a", "#2ecc71"
        elif state == "hover":
            bg, border = "#333", "#aaa"
        else:
            bg, border = "#2a2a2a", "#444"
        self.setStyleSheet(
            f"#playerCard {{ background-color: {bg}; border: 2px solid {border};"
            f"border-radius: 12px; }}"
        )

    def mousePressEvent(self, event):
        if not self._locked:
            self.clicked.emit()

    def enterEvent(self, event):
        if not self._locked:
            self._apply_style("hover")

    def leaveEvent(self, event):
        if not self._locked:
            self._apply_style("normal")


class MatchupScreen(QWidget):
    pick_made = pyqtSignal(int, int)  # winner_id, loser_id
    undo_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._player_a: dict | None = None
        self._player_b: dict | None = None
        self._locked = False
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setSpacing(0)
        outer.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QWidget()
        header.setStyleSheet("background-color: #1a1a1a;")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 16, 24, 16)
        header_layout.setSpacing(4)

        title = QLabel("Who would you rather have?")
        title_font = QFont()
        title_font.setPointSize(14)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #ccc;")

        self._pos_group_label = QLabel("")
        self._pos_group_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pos_group_label.setStyleSheet("color: #555; font-size: 12px; font-weight: bold; letter-spacing: 1px;")

        self.spot_check_label = QLabel("⚡ Spot Check")
        self.spot_check_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spot_check_label.setStyleSheet(
            "color: #f39c12; font-size: 12px; font-weight: bold;"
        )
        self.spot_check_label.hide()

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%v / %m comparisons")
        self.progress_bar.setFixedHeight(18)
        self.progress_bar.setStyleSheet(
            "QProgressBar { background: #2a2a2a; border-radius: 4px; color: #aaa; font-size: 11px; }"
            "QProgressBar::chunk { background: #3498db; border-radius: 4px; }"
        )

        # Undo button row
        undo_row = QHBoxLayout()
        undo_row.setContentsMargins(0, 0, 0, 0)

        self.btn_undo = QPushButton("↩  Undo Last Pick")
        self.btn_undo.setFixedHeight(28)
        self.btn_undo.setFixedWidth(150)
        self.btn_undo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_undo.setStyleSheet(
            "QPushButton { background: transparent; color: #666; border: 1px solid #333;"
            "border-radius: 5px; font-size: 11px; }"
            "QPushButton:hover { color: #e74c3c; border-color: #e74c3c; }"
            "QPushButton:disabled { color: #333; border-color: #222; }"
        )
        self.btn_undo.clicked.connect(self.undo_requested.emit)
        self.btn_undo.setEnabled(False)

        undo_hint = QLabel("Ctrl+Z")
        undo_hint.setStyleSheet("color: #333; font-size: 10px;")

        undo_row.addStretch()
        undo_row.addWidget(self.btn_undo)
        undo_row.addWidget(undo_hint)
        undo_row.addStretch()

        header_layout.addWidget(title)
        header_layout.addWidget(self._pos_group_label)
        header_layout.addWidget(self.spot_check_label)
        header_layout.addLayout(undo_row)
        header_layout.addWidget(self.progress_bar)

        # Cards area
        cards_widget = QWidget()
        cards_layout = QHBoxLayout(cards_widget)
        cards_layout.setSpacing(24)
        cards_layout.setContentsMargins(32, 24, 32, 24)

        self.card_a = PlayerCard("left")
        self.card_b = PlayerCard("right")

        vs_label = QLabel("VS")
        vs_font = QFont()
        vs_font.setPointSize(20)
        vs_font.setBold(True)
        vs_label.setFont(vs_font)
        vs_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vs_label.setFixedWidth(60)
        vs_label.setStyleSheet("color: #555;")

        cards_layout.addWidget(self.card_a)
        cards_layout.addWidget(vs_label)
        cards_layout.addWidget(self.card_b)

        self.card_a.clicked.connect(lambda: self._on_pick(self._player_a, self._player_b))
        self.card_b.clicked.connect(lambda: self._on_pick(self._player_b, self._player_a))

        outer.addWidget(header)
        outer.addWidget(cards_widget, 1)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_matchup(self, player_a: dict, player_b: dict, is_spot_check: bool = False):
        self._player_a = player_a
        self._player_b = player_b
        self._locked = False
        self.card_a._locked = False
        self.card_b._locked = False
        self.card_a.update_player(player_a)
        self.card_b.update_player(player_b)
        self.spot_check_label.setVisible(is_spot_check)

        pos = player_a.get("position", "")
        self._pos_group_label.setText(POSITION_LABELS.get(pos, ""))

    def set_progress(self, done: int, total: int):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(done)

    def set_undo_enabled(self, enabled: bool):
        self.btn_undo.setEnabled(enabled)

    def _on_pick(self, winner: dict, loser: dict):
        if self._locked or not winner or not loser:
            return
        self._locked = True

        # Flash the winning card green, then emit
        winning_card = self.card_a if winner == self._player_a else self.card_b
        winning_card.flash_selected()
        QTimer.singleShot(200, lambda: self.pick_made.emit(winner["id"], loser["id"]))

    def keyPressEvent(self, event: QKeyEvent):
        # Ctrl+Z or Backspace → undo
        if event.key() == Qt.Key.Key_Z and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.undo_requested.emit()
            return
        if event.key() == Qt.Key.Key_Backspace:
            self.undo_requested.emit()
            return

        if not self._locked:
            if event.key() == Qt.Key.Key_Left:
                self._on_pick(self._player_a, self._player_b)
            elif event.key() == Qt.Key.Key_Right:
                self._on_pick(self._player_b, self._player_a)
            else:
                super().keyPressEvent(event)
