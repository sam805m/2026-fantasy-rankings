from core.comparison_graph import ComparisonGraph


def compute_rankings(graph: ComparisonGraph, players: list[dict]) -> list[dict]:
    """
    Derive a ranked list of players from the comparison graph.

    Strategy:
      1. Sort by win count (descending) as the primary signal.
      2. Break ties by head-to-head result if available.
      3. Fall back to PPR points for remaining ties.

    Returns a list of player dicts with an added 'rank' key.
    """
    player_map = {p["id"]: p for p in players}
    ids = graph.player_ids

    win_counts = {pid: len(graph.wins.get(pid, set())) for pid in ids}

    def sort_key(pid):
        return -win_counts[pid]

    sorted_ids = sorted(ids, key=sort_key)

    # Stable tie-breaking: within same win count, use head-to-head, then PPR
    ranked = _stable_sort(sorted_ids, win_counts, graph, player_map)

    result = []
    for rank, pid in enumerate(ranked, start=1):
        player = dict(player_map[pid])
        player["rank"] = rank
        player["wins"] = win_counts[pid]
        result.append(player)

    return result


def _stable_sort(ids, win_counts, graph, player_map):
    """
    Group players by win count, then within each group sort by:
      1. Head-to-head dominance (number of players in same group they beat)
      2. PPR points
    """
    from collections import defaultdict

    groups: dict[int, list] = defaultdict(list)
    for pid in ids:
        groups[win_counts[pid]].append(pid)

    result = []
    for count in sorted(groups.keys(), reverse=True):
        group = groups[count]
        if len(group) == 1:
            result.extend(group)
            continue

        group_set = set(group)

        def group_key(pid):
            ingroup_wins = sum(
                1 for other in group_set
                if other != pid and other in graph.wins.get(pid, set())
            )
            ppr = player_map[pid].get("ppr_points", 0)
            return (-ingroup_wins, -ppr)

        result.extend(sorted(group, key=group_key))

    return result
