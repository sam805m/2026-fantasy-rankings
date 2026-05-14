import json
import os
import sys
from collections import Counter

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QHBoxLayout, QStackedWidget, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPalette, QColor

from core.session import Session
from core.sleeper_api import read_sync_meta
from ui.start_screen import StartScreen
from ui.position_select_screen import PositionSelectScreen
from ui.matchup_screen import MatchupScreen
from ui.rankings_panel import RankingsPanel
from ui.results_screen import ResultsScreen
from ui.sync_worker import SyncWorker
from export.export_csv import export_csv
from export.export_excel import export_excel
from export.export_pdf import export_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLAYERS_PATH = os.path.join(BASE_DIR, "data", "players.json")

# Stack indices
IDX_START = 0
IDX_POS_SELECT = 1
IDX_MATCHUP = 2
IDX_RESULTS = 3


def load_players() -> list[dict]:
    with open(PLAYERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fantasy Football Ranker")
        self.resize(1100, 720)
        self.setMinimumSize(800, 560)

        self.all_players = load_players()
        self.session = Session.load(self.all_players)
        self._sync_worker: SyncWorker | None = None

        self._pos_counts = dict(Counter(p["position"] for p in self.all_players))

        self._build_ui()
        self._go_to_start()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setSpacing(0)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()

        self.start_screen = StartScreen()
        self.pos_select_screen = PositionSelectScreen(self._pos_counts)
        self.matchup_screen = MatchupScreen()
        self.results_screen = ResultsScreen()

        self.stack.addWidget(self.start_screen)       # IDX_START      = 0
        self.stack.addWidget(self.pos_select_screen)  # IDX_POS_SELECT = 1
        self.stack.addWidget(self.matchup_screen)     # IDX_MATCHUP    = 2
        self.stack.addWidget(self.results_screen)     # IDX_RESULTS    = 3

        self.rankings_panel = RankingsPanel(max_visible=20)
        self.rankings_panel.hide()

        root_layout.addWidget(self.stack, 1)
        root_layout.addWidget(self.rankings_panel)

        # Signal wiring
        self.start_screen.start_new.connect(self._on_start_new)
        self.start_screen.resume_session.connect(self._on_resume)
        self.start_screen.sync_requested.connect(self._on_sync_requested)

        self.pos_select_screen.back_requested.connect(self._go_to_start)
        self.pos_select_screen.start_requested.connect(self._on_positions_selected)

        self.matchup_screen.pick_made.connect(self._on_pick)
        self.matchup_screen.undo_requested.connect(self._on_undo)

        self.results_screen.new_session_requested.connect(self._on_new_session_from_results)
        self.results_screen.export_requested.connect(self._on_export)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _go_to_start(self):
        self.rankings_panel.hide()
        meta = read_sync_meta()
        self.start_screen.refresh(self.session, meta=meta)
        self.stack.setCurrentIndex(IDX_START)

    def _on_start_new(self):
        self.pos_select_screen.reset_to_all()
        self.stack.setCurrentIndex(IDX_POS_SELECT)

    def _on_resume(self):
        self.rankings_panel.show()
        self._refresh_rankings_panel()
        self._load_next_matchup()

    def _on_positions_selected(self, positions: list[str]):
        self.session.reset(positions=positions)
        self.rankings_panel.show()
        self._refresh_rankings_panel()
        self._load_next_matchup()

    def _load_next_matchup(self):
        pair = self.session.next_matchup()
        if pair is None:
            self._show_results()
            return

        player_a, player_b = pair
        is_spot = self.session.is_spot_check(player_a["id"], player_b["id"])
        self.matchup_screen.set_matchup(player_a, player_b, is_spot_check=is_spot)

        progress = self.session.progress()
        self.matchup_screen.set_progress(progress["done"], progress["total"])
        self.matchup_screen.set_undo_enabled(self.session.can_undo)
        self.stack.setCurrentIndex(IDX_MATCHUP)
        self.matchup_screen.setFocus()

    def _on_pick(self, winner_id: int, loser_id: int):
        is_spot = self.session.is_spot_check(winner_id, loser_id)
        result = self.session.record_pick(winner_id, loser_id, is_spot_check=is_spot)

        if result.get("rankings_updated"):
            self._refresh_rankings_panel()

        if result.get("upset_detected"):
            self.statusBar().showMessage("⚡ Upset detected — rankings adjusted", 3000)

        if result.get("is_complete"):
            self._show_results()
        else:
            self._load_next_matchup()

    def _on_undo(self):
        if not self.session.can_undo:
            return

        undone = self.session.undo()
        if undone:
            player_map = {p["id"]: p for p in self.session.players}
            w, l = undone
            w_name = player_map.get(w, {}).get("name", "?")
            l_name = player_map.get(l, {}).get("name", "?")
            self.statusBar().showMessage(f"↩ Undid: {w_name} over {l_name}", 3000)

        self._refresh_rankings_panel()
        self._load_next_matchup()

    def _refresh_rankings_panel(self):
        rankings = self.session.get_rankings_with_trends()
        if rankings:
            self.rankings_panel.update_rankings(rankings)

    def _show_results(self):
        rankings = self.session.get_rankings_with_trends()
        self.results_screen.set_rankings(rankings)
        self.stack.setCurrentIndex(IDX_RESULTS)

    def _on_new_session_from_results(self):
        reply = QMessageBox.question(
            self,
            "New Session",
            "Start a new session? Your trend history will be preserved but comparisons will reset.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.rankings_panel.hide()
            self._go_to_start()

    # ------------------------------------------------------------------
    # Sleeper sync
    # ------------------------------------------------------------------

    def _on_sync_requested(self):
        if self._sync_worker and self._sync_worker.isRunning():
            return

        self.start_screen.set_syncing(True, "Connecting to Sleeper…")

        self._sync_worker = SyncWorker(season=2024)
        self._sync_worker.progress.connect(self._on_sync_progress)
        self._sync_worker.finished.connect(self._on_sync_finished)
        self._sync_worker.error.connect(self._on_sync_error)
        self._sync_worker.start()

    def _on_sync_progress(self, message: str):
        self.start_screen.set_sync_status(message)

    def _on_sync_finished(self, new_players: list[dict]):
        self.start_screen.set_syncing(False)

        # Hot-reload players and reset session with new data
        self.all_players = new_players
        self._pos_counts = dict(Counter(p["position"] for p in self.all_players))

        # Update position select screen with new counts
        self.pos_select_screen.deleteLater()
        self.pos_select_screen = PositionSelectScreen(self._pos_counts)
        self.stack.insertWidget(IDX_POS_SELECT, self.pos_select_screen)
        self.pos_select_screen.back_requested.connect(self._go_to_start)
        self.pos_select_screen.start_requested.connect(self._on_positions_selected)

        # Reload session — preserve trend history, new player pool
        old_trends = self.session.trend_history[:]
        self.session = Session(self.all_players)
        self.session.trend_history = old_trends

        meta = read_sync_meta()
        self.start_screen.refresh(self.session, meta=meta)
        self.statusBar().showMessage(
            f"✓ Synced {len(new_players)} players from Sleeper", 5000
        )

    def _on_sync_error(self, error_msg: str):
        self.start_screen.set_syncing(False)
        QMessageBox.critical(
            self,
            "Sync Failed",
            f"Could not sync from Sleeper:\n\n{error_msg}\n\n"
            "Check your internet connection and try again.",
        )

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _on_export(self, fmt: str):
        filters = {
            "csv": ("CSV Files (*.csv)", ".csv"),
            "excel": ("Excel Files (*.xlsx)", ".xlsx"),
            "pdf": ("PDF Files (*.pdf)", ".pdf"),
        }
        label, ext = filters.get(fmt, ("All Files (*)", ""))
        path, _ = QFileDialog.getSaveFileName(self, "Export Rankings", f"rankings{ext}", label)
        if not path:
            return
        if not path.endswith(ext):
            path += ext

        rankings = self.session.get_rankings_with_trends()
        try:
            if fmt == "csv":
                export_csv(rankings, path)
            elif fmt == "excel":
                export_excel(rankings, path)
            elif fmt == "pdf":
                export_pdf(rankings, path)
            QMessageBox.information(self, "Export Complete", f"Rankings exported to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))


# ------------------------------------------------------------------
# App styling
# ------------------------------------------------------------------

def apply_dark_palette(app: QApplication):
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#1a1a1a"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#141414"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#1e1e1e"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#2a2a2a"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#3498db"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    apply_dark_palette(app)

    sys.path.insert(0, BASE_DIR)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
