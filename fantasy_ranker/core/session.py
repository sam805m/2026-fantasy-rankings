import json
import os
from datetime import datetime

from core.comparison_graph import ComparisonGraph
from core.ranker import compute_rankings

SESSION_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "session.json")

# Canonical position order for display and iteration
POSITION_ORDER = ["QB", "RB", "WR", "TE"]


class Session:
    """
    Manages all persistent state.
    One ComparisonGraph per position group — players only compare within position.
    """

    MAX_UNDO = 20

    def __init__(self, players: list[dict], positions: list[str] | None = None):
        self.all_players = players
        self.positions = sorted(positions) if positions else None

        # Filter to selected positions
        self.players = self._filter_players(players, self.positions)

        # Group players by position
        self._players_by_pos: dict[str, list[dict]] = {}
        for p in self.players:
            self._players_by_pos.setdefault(p["position"], []).append(p)

        # One graph per position
        self._position_order = [pos for pos in POSITION_ORDER if pos in self._players_by_pos]
        self.graphs: dict[str, ComparisonGraph] = {}
        for pos, pos_players in self._players_by_pos.items():
            ids = [p["id"] for p in pos_players]
            self.graphs[pos] = ComparisonGraph(ids)

        # Fast lookup: player id → position
        self._id_to_pos: dict[int, str] = {p["id"]: p["position"] for p in self.players}

        # Track which position group we're working through
        self._current_pos_idx: int = 0

        self.current_rankings: list[dict] = []
        self.trend_history: list[dict] = []
        self.session_start = datetime.now().isoformat()
        self.completed = False

        # Undo: (pos, graph_snapshot, rankings_snapshot, pair)
        self._undo_stack: list[tuple[str, dict, list[dict], tuple[int, int]]] = []

    @staticmethod
    def _filter_players(players: list[dict], positions: list[str] | None) -> list[dict]:
        if not positions:
            return players
        pos_set = set(positions)
        return [p for p in players if p["position"] in pos_set]

    # ------------------------------------------------------------------
    # Graph lookup
    # ------------------------------------------------------------------

    def _graph_for(self, player_id: int) -> tuple[ComparisonGraph, str]:
        pos = self._id_to_pos[player_id]
        return self.graphs[pos], pos

    # ------------------------------------------------------------------
    # Pick handling
    # ------------------------------------------------------------------

    def record_pick(self, winner_id: int, loser_id: int, is_spot_check: bool = False) -> dict:
        result = {"rankings_updated": False, "upset_detected": False, "is_complete": False}

        graph, pos = self._graph_for(winner_id)

        # Snapshot for undo
        snapshot = (pos, graph.to_dict(), list(self.current_rankings), (winner_id, loser_id))
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > self.MAX_UNDO:
            self._undo_stack.pop(0)

        if is_spot_check:
            consistent = graph.record_spot_check(winner_id, loser_id)
            result["upset_detected"] = not consistent
        else:
            graph.record(winner_id, loser_id)

        # Refresh rankings after every pick
        self._refresh_rankings()
        result["rankings_updated"] = True

        # Check if ALL position groups are complete
        if all(g.is_complete() for g in self.graphs.values()):
            result["is_complete"] = True
            self.completed = True
            self._save_trend_snapshot()

        self._save()
        return result

    def next_matchup(self) -> tuple[dict, dict] | None:
        """
        Return the next pair to compare.
        Completes one position group before moving to the next.
        """
        player_map = {p["id"]: p for p in self.players}

        # Try from current position onwards
        for i in range(len(self._position_order)):
            idx = (self._current_pos_idx + i) % len(self._position_order)
            pos = self._position_order[idx]
            pair = self.graphs[pos].pop_next_pair()
            if pair is not None:
                self._current_pos_idx = idx
                a_id, b_id = pair
                return player_map[a_id], player_map[b_id]

        return None  # all positions complete

    def is_spot_check(self, a_id: int, b_id: int) -> bool:
        graph, _ = self._graph_for(a_id)
        return frozenset({a_id, b_id}) in graph.spot_checks

    def current_position(self) -> str | None:
        """Which position group is currently being ranked."""
        if self._current_pos_idx < len(self._position_order):
            return self._position_order[self._current_pos_idx]
        return None

    # ------------------------------------------------------------------
    # Undo
    # ------------------------------------------------------------------

    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def undo(self) -> tuple[int, int] | None:
        if not self._undo_stack:
            return None

        pos, graph_snapshot, rankings_snapshot, last_pair = self._undo_stack.pop()
        self.graphs[pos] = ComparisonGraph.from_dict(graph_snapshot)
        self.current_rankings = rankings_snapshot
        self.completed = False

        self._save()
        return last_pair

    # ------------------------------------------------------------------
    # Rankings
    # ------------------------------------------------------------------

    def _refresh_rankings(self) -> None:
        all_ranked = []
        for pos in self._position_order:
            pos_players = self._players_by_pos.get(pos, [])
            graph = self.graphs.get(pos)
            if not graph or not pos_players:
                continue
            ranked = compute_rankings(graph, pos_players)
            for p in ranked:
                p["pos_rank"] = p["rank"]  # rank within position group
            all_ranked.extend(ranked)

        # Overall rank is positional order concatenated
        for i, p in enumerate(all_ranked, start=1):
            p["rank"] = i

        self.current_rankings = all_ranked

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
        done = sum(g.comparisons_done() for g in self.graphs.values())
        total = sum(g.total_needed() for g in self.graphs.values())
        return {"done": done, "total": total, "pct": done / total if total else 0}

    def position_progress(self) -> dict[str, dict]:
        """Per-position progress breakdown."""
        result = {}
        for pos in self._position_order:
            g = self.graphs[pos]
            done = g.comparisons_done()
            total = g.total_needed()
            result[pos] = {
                "done": done,
                "total": total,
                "pct": done / total if total else 0,
                "complete": g.is_complete(),
            }
        return result

    # ------------------------------------------------------------------
    # Save / Load
    # ------------------------------------------------------------------

    def _save(self) -> None:
        data = {
            "positions": self.positions,
            "graphs": {pos: g.to_dict() for pos, g in self.graphs.items()},
            "current_pos_idx": self._current_pos_idx,
            "current_rankings": self.current_rankings,
            "trend_history": self.trend_history,
            "session_start": self.session_start,
            "completed": self.completed,
        }
        path = os.path.abspath(SESSION_PATH)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, all_players: list[dict]) -> "Session":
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

            # Rebuild position groupings
            session._players_by_pos = {}
            for p in session.players:
                session._players_by_pos.setdefault(p["position"], []).append(p)
            session._position_order = [pos for pos in POSITION_ORDER if pos in session._players_by_pos]
            session._id_to_pos = {p["id"]: p["position"] for p in session.players}

            # Load graphs per position
            graphs_data = data.get("graphs", {})
            session.graphs = {}
            for pos in session._position_order:
                if pos in graphs_data:
                    session.graphs[pos] = ComparisonGraph.from_dict(graphs_data[pos])
                else:
                    ids = [p["id"] for p in session._players_by_pos.get(pos, [])]
                    session.graphs[pos] = ComparisonGraph(ids)

            session._current_pos_idx = data.get("current_pos_idx", 0)
            session.current_rankings = data.get("current_rankings", [])
            session.trend_history = data.get("trend_history", [])
            session.session_start = data.get("session_start", datetime.now().isoformat())
            session.completed = data.get("completed", False)
            session._undo_stack = []
            session.MAX_UNDO = 20
            return session
        except (json.JSONDecodeError, KeyError):
            return cls(all_players)

    def reset(self, positions: list[str] | None = None) -> None:
        old_trend_history = self.trend_history[:]

        path = os.path.abspath(SESSION_PATH)
        if os.path.exists(path):
            os.remove(path)

        use_positions = positions if positions is not None else self.positions
        self.__init__(self.all_players, use_positions)
        self.trend_history = old_trend_history
