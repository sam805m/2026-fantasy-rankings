import random
from collections import defaultdict


class ComparisonGraph:
    """
    Directed graph tracking head-to-head player comparisons.
    Edge A -> B means user preferred A over B.
    Tracks transitive inferences and queues spot-checks.
    """

    SPOT_CHECK_RATE = 0.05

    def __init__(self, player_ids: list[int]):
        self.player_ids = list(player_ids)
        # wins[a] = set of player ids that a has beaten (direct or inferred)
        self.wins: dict[int, set] = defaultdict(set)
        # direct comparisons only (subset of wins)
        self.direct: dict[int, set] = defaultdict(set)
        # pairs queued for spot-check: set of frozenset({a, b})
        self.spot_checks: set = set()
        # pairs that have been spot-checked: frozenset({a, b}) -> bool (consistent)
        self.spot_check_results: dict = {}

    # ------------------------------------------------------------------
    # Core recording
    # ------------------------------------------------------------------

    def record(self, winner: int, loser: int) -> None:
        """Record a direct comparison result and propagate transitive inferences."""
        self.direct[winner].add(loser)
        self.wins[winner].add(loser)
        self._propagate(winner, loser)

    def _propagate(self, winner: int, loser: int) -> None:
        """
        If winner > loser, then:
          - everyone winner beats also beats loser's subtree
          - winner's ancestors also beat loser
        """
        # anything loser beats, winner now transitively beats
        newly_inferred = []
        for downstream in list(self.wins.get(loser, set())):
            if downstream not in self.wins[winner] and downstream != winner:
                self.wins[winner].add(downstream)
                newly_inferred.append((winner, downstream))

        # anyone who beats winner now also beats loser transitively
        for player in self.player_ids:
            if winner in self.wins.get(player, set()) and player != loser:
                if loser not in self.wins[player]:
                    self.wins[player].add(loser)
                    newly_inferred.append((player, loser))
                    for downstream in list(self.wins.get(loser, set())):
                        if downstream not in self.wins[player] and downstream != player:
                            self.wins[player].add(downstream)
                            newly_inferred.append((player, downstream))

        # queue spot-checks for 5% of new inferences
        for pair in newly_inferred:
            if random.random() < self.SPOT_CHECK_RATE:
                key = frozenset(pair)
                if key not in self.spot_check_results:
                    self.spot_checks.add(key)

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def has_result(self, a: int, b: int) -> bool:
        """True if we already know who wins between a and b."""
        return b in self.wins.get(a, set()) or a in self.wins.get(b, set())

    def is_direct(self, a: int, b: int) -> bool:
        return b in self.direct.get(a, set()) or a in self.direct.get(b, set())

    def pending_pairs(self) -> list[tuple[int, int]]:
        """All pairs that still need a direct or spot-check comparison."""
        ids = self.player_ids
        pairs = []
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                key = frozenset({a, b})
                if not self.has_result(a, b):
                    pairs.append((a, b))
                elif key in self.spot_checks and key not in self.spot_check_results:
                    pairs.append((a, b))
        return pairs

    def total_needed(self) -> int:
        n = len(self.player_ids)
        return n * (n - 1) // 2

    def comparisons_done(self) -> int:
        return sum(len(v) for v in self.direct.values())

    def pop_next_pair(self) -> tuple[int, int] | None:
        """Return the next pair to compare: spot-checks first, then undecided."""
        ids = self.player_ids

        # spot-checks first
        for key in list(self.spot_checks):
            if key not in self.spot_check_results:
                a, b = tuple(key)
                return (a, b)

        # first undecided pair
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if not self.has_result(a, b):
                    return (a, b)

        return None

    def is_complete(self) -> bool:
        return self.pop_next_pair() is None

    # ------------------------------------------------------------------
    # Spot-check validation
    # ------------------------------------------------------------------

    def record_spot_check(self, winner: int, loser: int) -> bool:
        """
        Record a spot-check result. Returns True if consistent, False if upset.
        On upset, clears affected inferences so they get re-queued.
        """
        key = frozenset({winner, loser})
        expected_winner = None
        if loser in self.wins.get(winner, set()):
            expected_winner = winner
        elif winner in self.wins.get(loser, set()):
            expected_winner = loser

        consistent = (expected_winner == winner)
        self.spot_check_results[key] = consistent
        self.spot_checks.discard(key)

        if not consistent:
            self._handle_upset(winner, loser)

        return consistent

    def _handle_upset(self, actual_winner: int, actual_loser: int) -> None:
        """Remove stale inferences after an upset and re-record correctly."""
        # Remove the incorrect inference
        self.wins[actual_loser].discard(actual_winner)
        # Re-record the correct result
        self.record(actual_winner, actual_loser)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "player_ids": self.player_ids,
            "wins": {str(k): list(v) for k, v in self.wins.items()},
            "direct": {str(k): list(v) for k, v in self.direct.items()},
            "spot_checks": [list(s) for s in self.spot_checks],
            "spot_check_results": {
                str(list(k)): v for k, v in self.spot_check_results.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ComparisonGraph":
        g = cls(data["player_ids"])
        g.wins = defaultdict(set, {int(k): set(v) for k, v in data["wins"].items()})
        g.direct = defaultdict(set, {int(k): set(v) for k, v in data["direct"].items()})
        g.spot_checks = {frozenset(s) for s in data["spot_checks"]}
        g.spot_check_results = {
            frozenset(map(int, k.strip("[]").split(", "))): v
            for k, v in data["spot_check_results"].items()
        }
        return g
