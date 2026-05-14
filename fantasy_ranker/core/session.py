import json
import os
from datetime import datetime

from core.comparison_graph import ComparisonGraph
from core.ranker import compute_rankings

SESSION_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "session.json")


class Session:
    """
    Manages all persistent state: graph, rankings, trend history, pick counter.
    Auto-saves after every pick.
    """

    RANKINGS_UPDATE_INTERVAL = 10

    def __init__(self, players: list[dict], positions: list[str] | None = None):
        """
        players     : full 150-player list
        positions   : optional list of positions to include e.g. ["QB","RB","WR","TE"]
                      If None, all players are used.
        """
        self.all_players = players
        self.positions = sorted(positions) if positions else None

        # Filter to selected positions
        self.players = self._filter_players(players, self.positions)

        player_ids = [p["id"] for p in self.players]
        self.graph = ComparisonGraph(player_ids)
        self.current_rankings: list[dict] = []
        self.trend_history: list[dict] = []
        self.picks_since_last_update = 0
        self.session_start = datetime.now().isoformat()
        self.completed = False

        # Undo history: list of (graph_snapshot_dict, rankings_snapshot, last_pair)
        self._undo_stack: list[tuple[dict, list[dict], tuple[int, int]]] = []
        self.MAX_UNDO = 20

    @staticmethod
    def _filter_players(players: list[dict], positions: list[str] | None) -> list[dict]:
        if not positions:
            return players
        pos_set = set(positions)
        return [p for p in players if p["position"] in pos_set]

    # ------------------------------------------------------------------
    # Pick handling
    # ------------------------------------------------------------------

    def record_pick(self, winner_id: int, loser_id: int, is_spot_check: bool = False) -> dict:
        result = {"rankings_updated": False, "upset_detected": False, "is_complete": False}

        # Snapshot before the pick for undo
        snapshot = (
            self.graph.to_dict(),
            list(self.current_rankings),
            (winner_id, loser_id),
        )
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > self.MAX_UNDO:
            self._undo_stack.pop(0)

        if is_spot_check:
            consistent = self.graph.record_spot_check(winner_id, loser_id)
            result["upset_detected"] = not consistent
        else:
            self.graph.record(winner_id, loser_id)

        # Refresh rankings after every pick
        self._refresh_rankings()
        result["rankings_updated"] = True

        if self.graph.is_complete():
            result["is_complete"] = True
            self.completed = True
            self._save_trend_snapshot()

        self._save()
        return result

    def next_matchup(self) -> tuple[dict, dict] | None:
        pair = self.graph.pop_next_pair()
        if pair is None:
            return None
        a_id, b_id = pair
        player_map = {p["id"]: p for p in self.players}
        return player_map[a_id], player_map[b_id]

    def is_spot_check(self, a_id: int, b_id: int) -> bool:
        key = frozenset({a_id, b_id})
        return key in self.graph.spot_checks

    # ------------------------------------------------------------------
    # Undo
    # ------------------------------------------------------------------

    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def undo(self) -> tuple[int, int] | None:
        """
        Revert the last pick. Restores the graph and rankings to pre-pick state.
        Returns the (winner_id, loser_id) pair that was undone, or None.
        """
        if not self._undo_stack:
            return None

        graph_snapshot, rankings_snapshot, last_pair = self._undo_stack.pop()
        self.graph = ComparisonGraph.from_dict(graph_snapshot)
        self.current_rankings = rankings_snapshot
        self.completed = False

        self._save()
        return last_pair

    # ------------------------------------------------------------------
    # Rankings
    # ------------------------------------------------------------------

    def _refresh_rankings(self) -> None:
        self.current_rankings = compute_rankings(self.graph, self.players)

    def get_rankings(self) -> list[dict]:
        if not self.current_rankings:
            self._refresh_rankings()
        return self.current_rankings

    def get_rankings_with_trends(self) -> list[dict]:
        rankings = self.get_rankings()
        if not self.trend_history:
            for p in rankings:
                p["trend"] = "→"
            return rankings

        prev = {entry["id"]: entry["rank"] for entry in self.trend_history[-1]["rankings"]}
        for p in rankings:
            pid = p["id"]
            if pid not in prev:
                p["trend"] = "→"
            else:
                diff = prev[pid] - p["rank"]
                p["trend"] = "↑" if diff > 0 else ("↓" if diff < 0 else "→")
        return rankings

    def _save_trend_snapshot(self) -> None:
        snapshot = {
            "date": datetime.now().isoformat(),
            "rankings": [{"id": p["id"], "rank": p["rank"]} for p in self.current_rankings],
        }
        self.trend_history.append(snapshot)

    # ------------------------------------------------------------------
    # Progress
    # ------------------------------------------------------------------

    def progress(self) -> dict:
        done = self.graph.comparisons_done()
        total = self.graph.total_needed()
        return {"done": done, "total": total, "pct": done / total if total else 0}

    # ------------------------------------------------------------------
    # Save / Load
    # ------------------------------------------------------------------

    def _save(self) -> None:
        data = {
            "positions": self.positions,
            "graph": self.graph.to_dict(),
            "current_rankings": self.current_rankings,
            "trend_history": self.trend_history,
            "picks_since_last_update": self.picks_since_last_update,
            "session_start": self.session_start,
            "completed": self.completed,
        }
        path = os.path.abspath(SESSION_PATH)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, all_players: list[dict]) -> "Session":
        """Load existing session or return a fresh default session."""
        path = os.path.abspath(SESSION_PATH)
        if not os.path.exists(path):
            return cls(all_players)

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            session = cls.__new__(cls)
            session.all_players = all_players
            session.positions = data.get("positions", None)
            session.players = cls._filter_players(all_players, session.positions)
            session.graph = ComparisonGraph.from_dict(data["graph"])
            session.current_rankings = data.get("current_rankings", [])
            session.trend_history = data.get("trend_history", [])
            session.picks_since_last_update = data.get("picks_since_last_update", 0)
            session.session_start = data.get("session_start", datetime.now().isoformat())
            session.completed = data.get("completed", False)
            session._undo_stack = []
            session.MAX_UNDO = 20
            return session
        except (json.JSONDecodeError, KeyError):
            return cls(all_players)

    def reset(self, positions: list[str] | None = None) -> None:
        """
        Reset comparison state but preserve trend_history.
        Optionally change the position filter for the new session.
        """
        old_trend_history = self.trend_history[:]

        path = os.path.abspath(SESSION_PATH)
        if os.path.exists(path):
            os.remove(path)

        use_positions = positions if positions is not None else self.positions
        self.__init__(self.all_players, use_positions)
        self.trend_history = old_trend_history
