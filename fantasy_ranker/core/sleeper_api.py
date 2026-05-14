"""
Sleeper API integration.
Fetches current NFL player roster and season PPR stats,
then writes players.json + sync_meta.json.
"""

import json
import os
import urllib.request
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLAYERS_PATH = os.path.join(BASE_DIR, "..", "data", "players.json")
META_PATH = os.path.join(BASE_DIR, "..", "data", "sync_meta.json")

SLEEPER_BASE = "https://api.sleeper.app/v1"
SKILL_POSITIONS = {"QB", "RB", "WR", "TE"}
ACTIVE_STATUSES = {"Active", "Injured Reserve", "PUP", "Questionable",
                   "Doubtful", "Out", "Probable"}

NFL_REGULAR_SEASON_WEEKS = 18
TOP_N = 150


# ---------------------------------------------------------------------------
# HTTP helper
# ---------------------------------------------------------------------------

def _get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "FantasyFootballRanker/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# Player roster
# ---------------------------------------------------------------------------

def fetch_all_players() -> dict:
    """
    Returns raw dict: player_id (str) -> player info dict.
    ~5 MB response — fetched once and filtered locally.
    """
    return _get(f"{SLEEPER_BASE}/players/nfl")


def _estimate_age(player: dict) -> int:
    """
    Sleeper doesn't expose birth_date. Estimate from years_exp.
    Average NFL debut age ≈ 22 years old.
    """
    years_exp = player.get("years_exp")
    if years_exp is None:
        return 0
    return 22 + int(years_exp)


# ---------------------------------------------------------------------------
# Season stats
# ---------------------------------------------------------------------------

def fetch_season_stats(season: int, progress_cb=None) -> dict:
    """
    Fetches weekly stats for all 18 regular-season weeks and sums pts_ppr.
    Returns dict: player_id (str) -> total PPR points (float).
    """
    totals: dict[str, float] = {}

    for week in range(1, NFL_REGULAR_SEASON_WEEKS + 1):
        if progress_cb:
            progress_cb(f"Fetching {season} season stats — week {week}/{NFL_REGULAR_SEASON_WEEKS}…")
        try:
            url = f"{SLEEPER_BASE}/stats/nfl/regular/{season}/{week}"
            week_data = _get(url)
            for pid, stats in week_data.items():
                if not stats or pid.startswith("TEAM_"):
                    continue
                pts = stats.get("pts_ppr") or _calc_ppr(stats)
                if pts:
                    totals[pid] = round(totals.get(pid, 0.0) + pts, 2)
        except Exception:
            pass  # silently skip failed weeks

    return totals


def _calc_ppr(stats: dict) -> float:
    """Fallback PPR calculation from raw stat fields."""
    pts = 0.0
    pts += stats.get("pass_yd", 0) / 25
    pts += stats.get("pass_td", 0) * 4
    pts -= stats.get("pass_int", 0) * 2
    pts += stats.get("rush_yd", 0) / 10
    pts += stats.get("rush_td", 0) * 6
    pts += stats.get("rec", 0) * 1       # 1 pt per reception (PPR)
    pts += stats.get("rec_yd", 0) / 10
    pts += stats.get("rec_td", 0) * 6
    return round(pts, 1)


# ---------------------------------------------------------------------------
# Build final player list
# ---------------------------------------------------------------------------

def build_player_list(
    all_players: dict,
    season_stats: dict,
    top_n: int = TOP_N,
) -> list[dict]:
    """
    Filters to active skill-position players, sorts by PPR stats + search_rank,
    returns top_n with sequential integer IDs.
    """
    candidates = []

    for pid, p in all_players.items():
        # Position check
        pos = p.get("position", "")
        if pos not in SKILL_POSITIONS:
            # Some players have position in fantasy_positions list
            fantasy = p.get("fantasy_positions") or []
            pos = next((fp for fp in fantasy if fp in SKILL_POSITIONS), None)
            if not pos:
                continue

        # Status check — skip retired / inactive
        status = p.get("status", "")
        if status and status not in ACTIVE_STATUSES:
            continue

        # Must have a team (skip free agents with no stats either)
        team = p.get("team") or "FA"
        ppr = round(season_stats.get(pid, 0.0), 1)
        if team == "FA" and ppr == 0.0:
            continue

        name = f"{p.get('first_name', '')} {p.get('last_name', '')}".strip()
        if not name:
            continue

        search_rank = p.get("search_rank") or 9999

        candidates.append({
            "_pid": pid,
            "name": name,
            "position": pos,
            "team": team,
            "age": _estimate_age(p),
            "ppr_points": ppr,
            "_search_rank": search_rank,
        })

    # Sort: players with real stats first (higher ppr), then search_rank
    candidates.sort(key=lambda x: (-x["ppr_points"], x["_search_rank"]))
    top = candidates[:top_n]

    # Assign clean sequential IDs, strip internal fields
    result = []
    for i, p in enumerate(top, start=1):
        result.append({
            "id": i,
            "name": p["name"],
            "position": p["position"],
            "team": p["team"],
            "age": p["age"],
            "ppr_points": p["ppr_points"],
            "sleeper_id": p["_pid"],
        })

    return result


# ---------------------------------------------------------------------------
# Main sync entry point
# ---------------------------------------------------------------------------

def sync_and_save(season: int = 2024, progress_cb=None) -> list[dict]:
    """
    Full sync pipeline:
      1. Fetch all NFL players from Sleeper
      2. Fetch season PPR stats (18 weekly calls)
      3. Filter + rank → top 150
      4. Write players.json + sync_meta.json

    Returns the new player list.
    """
    if progress_cb:
        progress_cb("Connecting to Sleeper — fetching player roster…")

    all_players = fetch_all_players()

    season_stats = fetch_season_stats(season, progress_cb=progress_cb)

    if progress_cb:
        progress_cb("Building player list…")

    players = build_player_list(all_players, season_stats, top_n=TOP_N)

    # Write players.json
    players_path = os.path.abspath(PLAYERS_PATH)
    os.makedirs(os.path.dirname(players_path), exist_ok=True)
    with open(players_path, "w", encoding="utf-8") as f:
        json.dump(players, f, indent=2)

    # Write sync metadata
    meta = {
        "last_sync": datetime.now().isoformat(),
        "season": season,
        "player_count": len(players),
    }
    meta_path = os.path.abspath(META_PATH)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return players


# ---------------------------------------------------------------------------
# Metadata reader (for UI)
# ---------------------------------------------------------------------------

def read_sync_meta() -> dict | None:
    """Returns the last sync metadata dict, or None if never synced."""
    path = os.path.abspath(META_PATH)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None
