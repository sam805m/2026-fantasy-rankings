from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSizePolicy, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from ui.rankings_panel import POSITION_COLORS, TREND_COLORS


class MiniRankRow(QFrame):
    """Compact row used in the recent rankings preview."""

    def __init__(self, player: dict, parent=None):
        super().__init__(parent)
        self.setFixedHeight(32)
        self.setObjectName("miniRow")
        self.setStyleSheet("#miniRow { border-bottom: 1px solid #222; }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)

        rank_lbl = QLabel(str(player.get("rank", "")))
        rank_lbl.setFixedWidth(24)
        rank_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        rank_lbl.setStyleSheet("color: #666; font-size: 11px;")

        trend = player.get("trend", "→")
        trend_lbl = QLabel(trend)
        trend_lbl.setFixedWidth(14)
        trend_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        trend_lbl.setStyleSheet(f"color: {TREND_COLORS.get(trend, '#888')}; font-size: 12px;")

        name_lbl = QLabel(player.get("name", ""))
        name_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        name_lbl.setStyleSheet("color: #ddd; font-size: 12px;")

        pos = player.get("position", "")
        pos_lbl = QLabel(pos)
        pos_lbl.setFixedWidth(28)
        pos_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pos_lbl.setStyleSheet(
            f"color: {POSITION_COLORS.get(pos, '#888')}; font-size: 10px; font-weight: bold;"
        )

        layout.addWidget(rank_lbl)
        layout.addWidget(trend_lbl)
        layout.addWidget(name_lbl)
        layout.addWidget(pos_lbl)


class RecentRankingsCard(QFrame):
    """Card showing last session's top rankings."""

    def __init__(self, rankings: list[dict], parent=None):
        super().__init__(parent)
        self.setObjectName("recentCard")
        self.setStyleSheet(
            "#recentCard { background: #1e1e1e; border: 1px solid #2a2a2a; border-radius: 10px; }"
        )

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        card_header = QWidget()
        card_header.setFixedHeight(36)
        card_header.setStyleSheet(
            "background: #161616; border-radius: 10px 10px 0 0;"
            "border-bottom: 1px solid #2a2a2a;"
        )
        header_layout = QHBoxLayout(card_header)
        header_layout.setContentsMargins(12, 0, 12, 0)
        title = QLabel("Last Session Rankings")
        title.setStyleSheet("color: #888; font-size: 11px; font-weight: bold;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        rows_widget = QWidget()
        rows_layout = QVBoxLayout(rows_widget)
        rows_layout.setSpacing(0)
        rows_layout.setContentsMargins(0, 0, 0, 0)

        for player in rankings[:15]:
            rows_layout.addWidget(MiniRankRow(player))
        rows_layout.addStretch()
        scroll.setWidget(rows_widget)

        layout.addWidget(card_header)
        layout.addWidget(scroll)


class StartScreen(QWidget):
    start_new = pyqtSignal()
    resume_session = pyqtSignal()
    sync_requested = pyqtSignal()   # emitted when user clicks Sync Players

    def __init__(self, parent=None):
        super().__init__(parent)
        self._syncing = False
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Top bar ──────────────────────────────────────────────────────────
        top_bar = QWidget()
        top_bar.setFixedHeight(56)
        top_bar.setStyleSheet("background: #111; border-bottom: 1px solid #1e1e1e;")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(32, 0, 32, 0)

        app_name = QLabel("🏈  Fantasy Football Ranker")
        app_font = QFont()
        app_font.setPointSize(14)
        app_font.setBold(True)
        app_name.setFont(app_font)
        app_name.setStyleSheet("color: #fff;")
        top_layout.addWidget(app_name)
        top_layout.addStretch()

        # Sync button + last-updated label in top bar
        self.last_sync_lbl = QLabel("")
        self.last_sync_lbl.setStyleSheet("color: #555; font-size: 11px;")

        self.btn_sync = QPushButton("⟳  Sync Players")
        self.btn_sync.setFixedHeight(30)
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.setStyleSheet(
            "QPushButton { background: #1e1e1e; color: #aaa; border: 1px solid #333;"
            "border-radius: 6px; font-size: 12px; padding: 0 12px; }"
            "QPushButton:hover { background: #2a2a2a; color: #fff; }"
            "QPushButton:disabled { color: #444; border-color: #2a2a2a; }"
        )
        self.btn_sync.clicked.connect(self.sync_requested.emit)

        top_layout.addWidget(self.last_sync_lbl)
        top_layout.addSpacing(8)
        top_layout.addWidget(self.btn_sync)

        outer.addWidget(top_bar)

        # ── Sync status bar (hidden until syncing) ───────────────────────────
        self.sync_bar = QWidget()
        self.sync_bar.setFixedHeight(32)
        self.sync_bar.setStyleSheet("background: #0d2137; border-bottom: 1px solid #1a3a5c;")
        sync_bar_layout = QHBoxLayout(self.sync_bar)
        sync_bar_layout.setContentsMargins(32, 0, 32, 0)

        self.sync_status_lbl = QLabel("Connecting to Sleeper…")
        self.sync_status_lbl.setStyleSheet("color: #5dade2; font-size: 12px;")

        sync_bar_layout.addWidget(self.sync_status_lbl)
        sync_bar_layout.addStretch()

        self.sync_bar.hide()
        outer.addWidget(self.sync_bar)

        # ── Main content ─────────────────────────────────────────────────────
        content = QWidget()
        content.setStyleSheet("background: #161616;")
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(48, 48, 48, 48)
        content_layout.setSpacing(40)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Left column
        left = QWidget()
        left.setFixedWidth(360)
        left_layout = QVBoxLayout(left)
        left_layout.setSpacing(20)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        hero_title = QLabel("Your Personal\nDraft Rankings")
        hero_font = QFont()
        hero_font.setPointSize(26)
        hero_font.setBold(True)
        hero_title.setFont(hero_font)
        hero_title.setStyleSheet("color: #fff;")

        hero_sub = QLabel(
            "Pick your preferred player from 1v1 matchups.\n"
            "The app builds your personalized rankings\n"
            "through every comparison."
        )
        hero_sub.setStyleSheet("color: #777; font-size: 13px;")
        hero_sub.setWordWrap(True)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #2a2a2a;")

        self.btn_new = QPushButton("Start New Session")
        self.btn_new.setFixedHeight(48)
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.setStyleSheet(
            "QPushButton { background: #3498db; color: white; border-radius: 8px;"
            "font-size: 15px; font-weight: bold; }"
            "QPushButton:hover { background: #2980b9; }"
        )
        self.btn_new.clicked.connect(self.start_new.emit)

        self.btn_resume = QPushButton("Resume Session")
        self.btn_resume.setFixedHeight(44)
        self.btn_resume.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_resume.setStyleSheet(
            "QPushButton { background: #2a2a2a; color: #ccc; border-radius: 8px;"
            "font-size: 14px; border: 1px solid #3a3a3a; }"
            "QPushButton:hover { background: #333; }"
        )
        self.btn_resume.clicked.connect(self.resume_session.emit)
        self.btn_resume.hide()

        self.progress_info = QLabel("")
        self.progress_info.setStyleSheet("color: #555; font-size: 12px;")
        self.progress_info.setAlignment(Qt.AlignmentFlag.AlignCenter)

        left_layout.addWidget(hero_title)
        left_layout.addWidget(hero_sub)
        left_layout.addSpacing(8)
        left_layout.addWidget(divider)
        left_layout.addSpacing(4)
        left_layout.addWidget(self.btn_new)
        left_layout.addWidget(self.btn_resume)
        left_layout.addWidget(self.progress_info)
        left_layout.addStretch()

        # Right column
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.no_history_label = QLabel(
            "No previous rankings yet.\nComplete a session to see your rankings here."
        )
        self.no_history_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_history_label.setStyleSheet(
            "color: #333; font-size: 13px; border: 1px dashed #2a2a2a;"
            "border-radius: 10px; padding: 40px;"
        )

        self.rankings_card = None
        right_layout.addWidget(self.no_history_label)
        right_layout.addStretch()
        self._right_layout = right_layout

        content_layout.addWidget(left)
        content_layout.addWidget(right, 1)

        outer.addWidget(content, 1)

    # ------------------------------------------------------------------
    # Sync UI state
    # ------------------------------------------------------------------

    def set_syncing(self, syncing: bool, message: str = ""):
        """Toggle the sync status bar and disable buttons during sync."""
        self._syncing = syncing
        self.btn_sync.setDisabled(syncing)
        self.btn_new.setDisabled(syncing)
        self.btn_resume.setDisabled(syncing)

        if syncing:
            self.sync_bar.show()
            self.sync_status_lbl.setText(message or "Syncing…")
            self.btn_sync.setText("Syncing…")
        else:
            self.sync_bar.hide()
            self.btn_sync.setText("⟳  Sync Players")

    def set_sync_status(self, message: str):
        """Update the status message mid-sync."""
        self.sync_status_lbl.setText(message)

    def set_last_sync(self, meta: dict | None):
        """Update the 'Last synced' label from metadata dict."""
        if not meta:
            self.last_sync_lbl.setText("Data: built-in (not synced)")
            return
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(meta["last_sync"])
            formatted = dt.strftime("%b %d, %Y %I:%M %p")
            season = meta.get("season", "")
            count = meta.get("player_count", "")
            self.last_sync_lbl.setText(
                f"Sleeper data: {season} season · {count} players · synced {formatted}"
            )
        except Exception:
            self.last_sync_lbl.setText("Sleeper data synced")

    # ------------------------------------------------------------------
    # Session state refresh
    # ------------------------------------------------------------------

    def refresh(self, session, meta: dict | None = None) -> None:
        """Called every time this screen is shown."""
        self.set_last_sync(meta)

        if not session.completed and session.graph.comparisons_done() > 0:
            done = session.graph.comparisons_done()
            total = session.graph.total_needed()
            self.btn_resume.show()
            self.progress_info.setText(f"{done} of {total} comparisons done")
        else:
            self.btn_resume.hide()
            self.progress_info.setText("")

        if self.rankings_card:
            self.rankings_card.deleteLater()
            self.rankings_card = None

        if session.trend_history:
            last = session.trend_history[-1]["rankings"]
            id_to_rank = {entry["id"]: entry["rank"] for entry in last}
            current = session.get_rankings_with_trends()
            ordered = sorted(current, key=lambda p: id_to_rank.get(p["id"], 9999))

            self.no_history_label.hide()
            self.rankings_card = RecentRankingsCard(ordered)
            self._right_layout.insertWidget(0, self.rankings_card, 1)
        else:
            self.no_history_label.show()
