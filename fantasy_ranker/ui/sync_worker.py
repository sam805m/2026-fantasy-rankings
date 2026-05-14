from PyQt6.QtCore import QThread, pyqtSignal
from core.sleeper_api import sync_and_save


class SyncWorker(QThread):
    """
    Runs the Sleeper sync in a background thread so the UI stays responsive.

    Signals:
        progress(str)   — status message to display
        finished(list)  — new player list on success
        error(str)      — error message on failure
    """

    progress = pyqtSignal(str)
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, season: int = 2024, parent=None):
        super().__init__(parent)
        self.season = season

    def run(self):
        try:
            players = sync_and_save(
                season=self.season,
                progress_cb=lambda msg: self.progress.emit(msg),
            )
            self.finished.emit(players)
        except Exception as e:
            self.error.emit(str(e))
