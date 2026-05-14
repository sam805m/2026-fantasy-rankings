# Fantasy Football Head-to-Head Ranker

A desktop app that builds personalized fantasy football draft rankings through repeated 1v1 player matchups. The user picks their preferred player from two options until a complete, preference-driven ranking list is produced.

---

## Core mechanic

- Present the user with two players at a time
- User picks which player they would rather have on their team
- **Round-robin** style: every player is eventually compared against every other player
- **Transitive inference** skips redundant comparisons — if A > B and B > C, skip A vs C
- **5% spot-check rate** on inferred results to catch upsets and verify ranking accuracy
- Comparisons and inferences are tracked in a graph/matrix so no redundant picks are shown

---

## Player pool

- **150 players** covering skill positions only: QB, RB, WR, TE
- Player data stored locally (JSON or SQLite)
- Each matchup card displays:
  - Name
  - Position
  - Team
  - Age
  - previous season fantasy points (PPR)

---

## Rankings & trends

- Live rankings list updates **every 10 picks** during a session
- **Rising/falling indicators** (↑ ↓ →) show movement compared to previous session
- Trend history is persisted across sessions so pre-draft movement is visible over time
- Final ranked list is displayed in full on session completion

---

## Session persistence

- Progress saves automatically after every pick
- User can close and reopen the app and resume exactly where they left off
- Save file stores:
  - All comparison results to date
  - Current inferred ranking
  - Trend history (ranking positions per session)
  - Spot-check history

---

## Export formats

On completion (or on demand), the user can export their rankings to:

| Format | Notes |
|--------|-------|
| CSV | Plain comma-separated, one row per player |
| Excel (.xlsx) | Formatted spreadsheet with rank, name, pos, team, age, proj pts, trend |
| PDF | Clean printable rankings sheet |
| Spreadsheet (.ods or .tsv) | Open-format alternative |

---

## UI

- **Framework**: PyQt6
- **Aesthetic**: Minimal, clean, fast — no heavy animations
- **Layout**:
  - Matchup screen: two large player cards side by side, click to pick
  - Live sidebar or panel: current top-N rankings updating every 10 picks
  - Progress bar: comparisons completed vs estimated total
  - Final screen: full ranked list with export buttons
- **Keyboard support**: left/right arrow keys to pick player A or B

---

## Tech stack

| Layer | Choice |
|-------|--------|
| UI | PyQt6 |
| Data | JSON flat file (or SQLite for larger datasets) |
| Export — Excel | `openpyxl` |
| Export — PDF | `reportlab` |
| Export — CSV | Python stdlib `csv` |
| Packaging | `pyinstaller` for standalone `.exe` / `.app` |

---

## Algorithm notes

- Comparison state stored as a directed graph (adjacency matrix or dict of sets)
- Ranking derived from topological sort + win-count weighting
- Transitive closure computed after each pick to mark skippable pairs
- Spot-checks: 5% of inferred (skipped) pairs are randomly re-inserted into the queue to validate consistency
- If a spot-check contradicts an inference, the affected region of the ranking is flagged and re-queued

---

## File structure (planned)

```
fantasy_ranker/
├── CLAUDE.md               # This file
├── main.py                 # App entry point
├── ui/
│   ├── matchup_screen.py   # 1v1 pick UI
│   ├── rankings_panel.py   # Live rankings sidebar
│   └── results_screen.py   # Final rankings + export
├── core/
│   ├── comparison_graph.py # Graph, transitive inference, spot-checks
│   ├── ranker.py           # Ranking algorithm
│   └── session.py          # Save/load session state
├── data/
│   ├── players.json        # Player pool (150 skill position players)
│   └── session.json        # Auto-saved session state
├── export/
│   ├── export_csv.py
│   ├── export_excel.py
│   └── export_pdf.py
└── requirements.txt
```

---

## Requirements

```
PyQt6
openpyxl
reportlab
```

---

## Open questions / future ideas

- Allow user to load a custom player list (CSV import)
- Add a "skip" button for players the user is unfamiliar with
- Support multiple saved ranking profiles (e.g. per league format: PPR vs standard)
- Web version using Flask or FastAPI + React
