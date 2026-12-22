# Rookie Draft Order Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a "Rookie draft order" section (picks, playoff teams, who holds what) as the last section of the dashboard's Overview tab. On the Guidelines tab, correct the playoff count to 6 teams and add Amendment #4, the picks 7 to 12 rule.

**Architecture:** A new pure-Python module, `draft_order.py`, turns the Sleeper winners bracket, traded picks and the dashboard's team rows into a `draft` block. `export_site_data.py` fetches the two Sleeper endpoints and writes the block into `docs/data.json`. `docs/app.js` only draws it. Picks the bracket has not settled are projected by playing the unplayed games with the higher regular-season Max PF.

**Tech Stack:** Python 3.11 standard library (`unittest`), vanilla JavaScript, static HTML on GitHub Pages. No new dependencies.

**Spec:** `specs/2026-12-15-rookie-draft-order-design.md`. Read it first. Rules and wording there are the source of truth.

**Note, after launch:** this plan was executed as written, which put the section at the end of the Overview tab. It was later moved to its own "Draft Picks" tab, the note under the tables was removed, and on 2026-12-22 the fifth-place game rule changed so its winner takes pick 7. The spec describes the current layout and rules, and the tests in the repo are current. The Overview steps below are kept as the record of what was built first.

---

## Conventions

- Run every command from the repository root.
- Do not put plan, spec or test files under `docs/`. GitHub Pages serves `docs/` and the repository is public.
- The exact steps below are written so each code block is either **Create** (a whole file) or **Edit** (find text that must occur exactly once, replaced by new text). Copy the blocks exactly.
- Commit at the end of each task, on branch `claude/wonderful-lovelace-be1qgk`. Add the attribution lines your environment requires to every commit message.

## File structure

| File | Responsibility |
|---|---|
| `draft_order.py` (new) | Pure logic. `build_draft(...)` returns the `draft` block or `None`. No network, no printing. |
| `tests/__init__.py` (new, empty) | Makes `python -m unittest discover` find the tests. |
| `tests/test_draft_order.py` (new) | Unit tests for `draft_order.py`. |
| `tests/fixtures/bracket_2025_final.json` (new) | Last season's finished winners bracket, as Sleeper returned it. |
| `tests/fixtures/bracket_2026_week15.json` (new) | This season's bracket before any playoff game, as Sleeper returned it on 2026-12-15. |
| `tests/fixtures/teams_2026_12_15.json` (new) | This season's team rows (rid, place, maxPf, pf) on 2026-12-15. |
| `export_site_data.py` | Add `draft_block()` and write `draft` into `data.json`. |
| `docs/index.html` | Section markup, two CSS rules, the Guidelines fix, the new Amendment #4 card, and the `app.js` version bump. |
| `docs/app.js` | `renderDraft()` and its helpers. |
| `README.md` | One bullet and one command. |
| `specs/2026-12-15-rookie-draft-order-design.md` | Two small wording amendments found while planning. |

## Task 1: Test scaffolding and fixtures

**Files:**
- Create: `tests/__init__.py`, `tests/fixtures/bracket_2025_final.json`, `tests/fixtures/bracket_2026_week15.json`, `tests/fixtures/teams_2026_12_15.json`

- [ ] **Step 1: Create the tests package and fixtures folder**

Run:

```bash
mkdir -p tests/fixtures && touch tests/__init__.py
```

- [ ] **Step 2: Create the finished 2025 bracket fixture**

**Create** `tests/fixtures/bracket_2025_final.json`:

```json
[
  {"m": 1, "r": 1, "t1": 1, "t2": 7, "w": 1, "l": 7},
  {"m": 2, "r": 1, "t1": 8, "t2": 5, "w": 5, "l": 8},
  {"m": 3, "r": 2, "t1": 9, "t2": 1, "t2_from": {"w": 1}, "w": 9, "l": 1},
  {"m": 4, "r": 2, "t1": 2, "t2": 5, "t2_from": {"w": 2}, "w": 5, "l": 2},
  {"m": 5, "r": 2, "p": 5, "t1": 7, "t2": 8, "t1_from": {"l": 1}, "t2_from": {"l": 2}, "w": 8, "l": 7},
  {"m": 6, "r": 3, "p": 1, "t1": 9, "t2": 5, "t1_from": {"w": 3}, "t2_from": {"w": 4}, "w": 5, "l": 9},
  {"m": 7, "r": 3, "p": 3, "t1": 1, "t2": 2, "t1_from": {"l": 3}, "t2_from": {"l": 4}, "w": 2, "l": 1}
]
```

- [ ] **Step 3: Create this season's pre-playoff bracket fixture**

**Create** `tests/fixtures/bracket_2026_week15.json`:

```json
[
  {"m": 1, "r": 1, "t1": 5, "t2": 4, "w": null, "l": null},
  {"m": 2, "r": 1, "t1": 10, "t2": 6, "w": null, "l": null},
  {"m": 3, "r": 2, "t1": 9, "t2": null, "t2_from": {"w": 1}, "w": null, "l": null},
  {"m": 4, "r": 2, "t1": 2, "t2": null, "t2_from": {"w": 2}, "w": null, "l": null},
  {"m": 5, "r": 2, "p": 5, "t1": null, "t2": null, "t1_from": {"l": 1}, "t2_from": {"l": 2}, "w": null, "l": null},
  {"m": 6, "r": 3, "p": 1, "t1": null, "t2": null, "t1_from": {"w": 3}, "t2_from": {"w": 4}, "w": null, "l": null},
  {"m": 7, "r": 3, "p": 3, "t1": null, "t2": null, "t1_from": {"l": 3}, "t2_from": {"l": 4}, "w": null, "l": null}
]
```

- [ ] **Step 4: Create this season's team rows fixture**

**Create** `tests/fixtures/teams_2026_12_15.json`:

```json
[
  {"rid": 9, "handle": "@jmgardner36", "place": 1, "maxPf": 2332.96, "pf": 1974.34},
  {"rid": 2, "handle": "@HK141", "place": 2, "maxPf": 2396.5, "pf": 1913.46},
  {"rid": 6, "handle": "@NickGrunewald", "place": 3, "maxPf": 2055.26, "pf": 1785.24},
  {"rid": 5, "handle": "@BC237", "place": 4, "maxPf": 2214.7, "pf": 1905.52},
  {"rid": 4, "handle": "@jklein18", "place": 5, "maxPf": 2056.96, "pf": 1738.14},
  {"rid": 10, "handle": "@mkoncelik03", "place": 6, "maxPf": 1673.02, "pf": 1426.76},
  {"rid": 1, "handle": "@MGardner6", "place": 7, "maxPf": 1962.06, "pf": 1611.54},
  {"rid": 8, "handle": "@jgrunewald", "place": 8, "maxPf": 1808.2, "pf": 1519.14},
  {"rid": 12, "handle": "@lfshore3", "place": 9, "maxPf": 1504.44, "pf": 1283.18},
  {"rid": 3, "handle": "@Nguard14", "place": 10, "maxPf": 1433.48, "pf": 1187.02},
  {"rid": 7, "handle": "@bpgardner", "place": 11, "maxPf": 1207.72, "pf": 1023.44},
  {"rid": 11, "handle": "@lechandrew", "place": 12, "maxPf": 1010.68, "pf": 822.96}
]
```

- [ ] **Step 5: Commit**

```bash
git add tests
git commit -m "Add draft order test fixtures"
```

## Task 2: Bracket resolution and the 12 picks

**Files:**
- Create: `tests/test_draft_order.py`, `draft_order.py`

This task builds picks 1 to 12 with Locked and Projected statuses. Later tasks add team rows and ownership.

- [ ] **Step 1: Write the failing tests**

**Create** `tests/test_draft_order.py`:

```python
"""Tests for draft_order.py. Run from the repo root: python -m unittest discover -v"""
import json
import unittest
from pathlib import Path

from draft_order import BracketShapeError, build_draft

FIXTURES = Path(__file__).with_name("fixtures")


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def cut_after(bracket, rounds):
    """The bracket as Sleeper shows it when only the first `rounds` rounds have been played."""
    out = []
    for game in bracket:
        game = dict(game)
        if game["r"] > rounds:
            game["w"] = game["l"] = None
            for side in ("t1", "t2"):
                if game.get(side + "_from"):
                    game[side] = None
        out.append(game)
    return out


# Last season's league: rosters 9 and 2 had byes. The Max PF values are made up for these tests,
# with roster 7 set above roster 1 so that a projection and the real round 1 result disagree.
MAX_PF_2025 = {1: 2000.0, 2: 2300.0, 3: 1500.0, 4: 1400.0, 5: 2100.0, 6: 1300.0,
               7: 2050.0, 8: 1900.0, 9: 2200.0, 10: 1200.0, 11: 1100.0, 12: 1600.0}
PLACE_2025 = {9: 1, 2: 2, 1: 3, 8: 4, 5: 5, 7: 6, 3: 7, 4: 8, 6: 9, 10: 10, 11: 11, 12: 12}


def teams_2025(max_pf=None, pf=None):
    max_pf = {**MAX_PF_2025, **(max_pf or {})}
    pf = {**{rid: 1000.0 + rid for rid in PLACE_2025}, **(pf or {})}
    return [{"rid": rid, "place": PLACE_2025[rid], "maxPf": max_pf[rid], "pf": pf[rid]}
            for rid in sorted(PLACE_2025)]


def build(teams, bracket, traded=(), **overrides):
    args = {"season": "2027", "reg_weeks": 14, "scored_weeks": 14, "rounds": 3}
    args.update(overrides)
    return build_draft(teams, bracket, list(traded), **args)


def picks_of(draft):
    """{pick: (roster id, status)}"""
    return {p["pick"]: (p["rid"], p["status"]) for p in draft["picks"]}


def playoff_picks(draft):
    return {k: v for k, v in picks_of(draft).items() if k >= 7}


class PlayoffPicks(unittest.TestCase):
    def test_finished_bracket_locks_every_playoff_pick(self):
        draft = build(teams_2025(), load("bracket_2025_final.json"))
        self.assertEqual(playoff_picks(draft), {
            7: (7, "locked"), 8: (8, "locked"), 9: (1, "locked"),
            10: (2, "locked"), 11: (9, "locked"), 12: (5, "locked")})

    def test_before_week_15_every_playoff_pick_is_projected_from_max_pf(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 0))
        self.assertEqual(playoff_picks(draft), {
            7: (8, "projected"), 8: (1, "projected"), 9: (7, "projected"),
            10: (5, "projected"), 11: (9, "projected"), 12: (2, "projected")})

    def test_after_round_1_the_two_losers_hold_picks_7_and_8(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 1))
        self.assertEqual(playoff_picks(draft), {
            7: (8, "projected"), 8: (7, "projected"), 9: (1, "projected"),
            10: (5, "projected"), 11: (9, "projected"), 12: (2, "projected")})

    def test_after_week_16_picks_7_and_8_lock_and_the_rest_follow_the_bracket(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 2))
        self.assertEqual(playoff_picks(draft), {
            7: (7, "locked"), 8: (8, "locked"), 9: (1, "projected"),
            10: (2, "projected"), 11: (5, "projected"), 12: (9, "projected")})

    def test_projected_picks_carry_max_pf_and_locked_playoff_picks_do_not(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 2))
        by_pick = {p["pick"]: p for p in draft["picks"]}
        self.assertNotIn("maxPf", by_pick[7])
        self.assertEqual(by_pick[9]["maxPf"], MAX_PF_2025[1])

    def test_game_with_no_recorded_winner_counts_as_not_played(self):
        bracket = load("bracket_2025_final.json")
        for game in bracket:
            if game["m"] == 5:  # the fifth-place game ended without a named winner
                game["w"] = game["l"] = None
        draft = build(teams_2025(), bracket)
        self.assertEqual(playoff_picks(draft), {
            7: (8, "projected"), 8: (7, "projected"), 9: (1, "locked"),
            10: (2, "locked"), 11: (9, "locked"), 12: (5, "locked")})

    def test_this_seasons_bracket_follows_the_bracket_not_a_plain_sort(self):
        # A plain sort by Max PF would put roster 6 at pick 8 and roster 4 at pick 9,
        # but rosters 6 and 10 meet in round 1, so only one of them can be a round 1 loser.
        draft = build(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"))
        self.assertEqual({k: v[0] for k, v in playoff_picks(draft).items()},
                         {7: 10, 8: 4, 9: 6, 10: 5, 11: 9, 12: 2})
        self.assertEqual({v[1] for v in playoff_picks(draft).values()}, {"projected"})


class NonPlayoffPicks(unittest.TestCase):
    def test_lowest_max_pf_picks_first_and_all_six_are_locked(self):
        draft = build(teams_2025(), load("bracket_2025_final.json"))
        self.assertEqual({k: v for k, v in picks_of(draft).items() if k <= 6}, {
            1: (11, "locked"), 2: (10, "locked"), 3: (6, "locked"),
            4: (4, "locked"), 5: (3, "locked"), 6: (12, "locked")})
        self.assertEqual(draft["picks"][0]["maxPf"], MAX_PF_2025[11])

    def test_equal_max_pf_goes_to_the_team_with_fewer_points_for(self):
        teams = teams_2025(max_pf={4: 1500.0}, pf={3: 900.0, 4: 1100.0})
        draft = build(teams, load("bracket_2025_final.json"))
        self.assertEqual([picks_of(draft)[4][0], picks_of(draft)[5][0]], [3, 4])

    def test_this_seasons_non_playoff_order(self):
        draft = build(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"))
        self.assertEqual([picks_of(draft)[k][0] for k in range(1, 7)], [11, 7, 3, 12, 8, 1])


class NotReady(unittest.TestCase):
    def test_regular_season_not_finished(self):
        self.assertIsNone(build(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"), scored_weeks=13))

    def test_empty_bracket(self):
        self.assertIsNone(build(teams_2025(), []))

    def test_round_1_not_seeded_yet(self):
        bracket = load("bracket_2026_week15.json")
        bracket[0]["t2"] = None
        self.assertIsNone(build(load("teams_2026_12_15.json"), bracket))


class WrongShape(unittest.TestCase):
    def test_missing_placement_game(self):
        bracket = [g for g in load("bracket_2025_final.json") if g["m"] != 7]
        with self.assertRaises(BracketShapeError):
            build(teams_2025(), bracket)

    def test_seven_playoff_teams(self):
        bracket = load("bracket_2025_final.json")
        bracket[0]["t1"] = 3
        with self.assertRaises(BracketShapeError):
            build(teams_2025(), bracket)

    def test_bracket_team_missing_from_standings(self):
        teams = [t for t in teams_2025() if t["rid"] != 9]
        with self.assertRaises(BracketShapeError):
            build(teams, load("bracket_2025_final.json"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and confirm they fail**

Run: `python3 -m unittest discover 2>&1 | tail -8`

Expected: `FAILED (errors=1)`, with `ModuleNotFoundError: No module named 'draft_order'` in the output.

- [ ] **Step 3: Write the module**

**Create** `draft_order.py`:

```python
"""Rookie draft order for the dashboard.

Pure logic with no network access. export_site_data.py hands in the Sleeper winners
bracket and traded picks, and writes the result to docs/data.json as `draft`.
Design: specs/2026-12-15-rookie-draft-order-design.md
"""

PLAYOFF_TEAMS = 6
GAME_COUNT = 7
PLACEMENT_GAMES = [1, 3, 5]  # bracket `p` values: championship, third-place and fifth-place games


class BracketShapeError(ValueError):
    """The winners bracket is not the 6-team bracket with placement games this module expects."""


def _has_winner(game):
    return game.get("w") is not None and game.get("l") is not None


def _sides(game, results):
    """The two roster ids in a game, following winner/loser references to earlier games."""
    sides = []
    for key in ("t1", "t2"):
        ref = game.get(key + "_from")
        if ref:
            (kind, m), = ref.items()
            sides.append(results[m][0 if kind == "w" else 1])
        else:
            sides.append(game.get(key))
    return sides


def _play(games, choose):
    """Play the bracket in order. Recorded results stand; choose(a, b) picks every other winner.

    Returns {game number: (winner, loser)}.
    """
    results = {}
    for game in games:
        if _has_winner(game):
            results[game["m"]] = (game["w"], game["l"])
        else:
            a, b = _sides(game, results)
            winner = choose(a, b)
            results[game["m"]] = (winner, b if winner == a else a)
    return results


def _finishes(games, results):
    """{roster id: final finish, 1 to 6} from the placement games."""
    out = {}
    for game in games:
        if game.get("p"):
            winner, loser = results[game["m"]]
            out[winner], out[loser] = game["p"], game["p"] + 1
    return out


def _by_max_pf(rows):
    """A choose() that sends the higher Max PF through. Equal Max PF goes to the better seed."""
    def key(rid):
        return (rows[rid]["maxPf"], -rows[rid]["place"])

    def choose(a, b):
        return a if key(a) >= key(b) else b
    return choose


def _check_shape(games, rows):
    """Raise BracketShapeError unless the bracket is the expected 6-team shape. Returns the playoff roster ids."""
    if len(games) != GAME_COUNT or sorted(g["p"] for g in games if g.get("p")) != PLACEMENT_GAMES:
        raise BracketShapeError("expected 7 games including placement games p=1, p=3 and p=5")
    played_before = []
    for game in games:
        for key in ("t1", "t2"):
            ref = game.get(key + "_from")
            if ref and next(iter(ref.values())) not in played_before:
                raise BracketShapeError(f"game {game['m']} depends on a game that is not played before it")
        played_before.append(game["m"])
    playoff = {t for g in games for t in (g.get("t1"), g.get("t2")) if t is not None}
    if len(playoff) != PLAYOFF_TEAMS:
        raise BracketShapeError(f"expected {PLAYOFF_TEAMS} playoff teams, found {len(playoff)}")
    if not playoff <= set(rows):
        raise BracketShapeError("a bracket team is missing from the standings")
    return playoff


def build_draft(teams, bracket, traded_picks, *, season, reg_weeks, scored_weeks, rounds):
    """Return the `draft` block for data.json, or None when the order cannot be shown yet.

    teams: dashboard team rows (rid, place, maxPf, pf). bracket: Sleeper's winners_bracket.
    traded_picks: Sleeper's traded_picks. Raises BracketShapeError for an unexpected bracket.
    """
    if scored_weeks < reg_weeks or not bracket:
        return None
    if any(g["r"] == 1 and (g.get("t1") is None or g.get("t2") is None) for g in bracket):
        return None
    rows = {t["rid"]: t for t in teams}
    games = sorted(bracket, key=lambda g: (g["r"], g["m"]))
    playoff = _check_shape(games, rows)

    out_of_playoffs = sorted((t for t in teams if t["rid"] not in playoff), key=lambda t: (t["maxPf"], t["pf"]))
    n = len(out_of_playoffs)
    picks = [{"pick": i, "status": "locked", "rid": t["rid"], "maxPf": t["maxPf"]}
             for i, t in enumerate(out_of_playoffs, 1)]

    finish = _finishes(games, _play(games, _by_max_pf(rows)))
    played = {g["p"] for g in games if g.get("p") and _has_winner(g)}
    for rid, place in finish.items():
        locked = (place if place % 2 else place - 1) in played  # the placement game that fixes this finish
        pick = {"pick": n + PLAYOFF_TEAMS + 1 - place, "status": "locked" if locked else "projected", "rid": rid}
        if not locked:
            pick["maxPf"] = rows[rid]["maxPf"]
        picks.append(pick)
    picks.sort(key=lambda p: p["pick"])
    return {"picks": picks}
```

- [ ] **Step 4: Run the tests and confirm they pass**

Run: `python3 -m unittest discover 2>&1 | tail -4`

Expected: `Ran 16 tests` and `OK`.

- [ ] **Step 5: Commit**

```bash
git add draft_order.py tests/test_draft_order.py
git commit -m "Add draft_order: bracket resolution and Locked/Projected picks"
```

## Task 3: Playoff team rows (labels, possible picks, through)

**Files:**
- Modify: `tests/test_draft_order.py`, `draft_order.py`

- [ ] **Step 1: Write the failing tests**

**Edit** `tests/test_draft_order.py`, find:

```python
if __name__ == "__main__":
    unittest.main()
```

Replace with:

```python
def team_rows(draft):
    """{roster id: playoff team row}"""
    return {t["rid"]: t for t in draft["teams"]}


class PlayoffTeams(unittest.TestCase):
    def test_before_week_15(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 0))
        rows = team_rows(draft)
        self.assertEqual(draft["through"], 14)
        self.assertEqual([t["rid"] for t in draft["teams"]], [9, 2, 1, 8, 5, 7])  # in seed order
        self.assertEqual((rows[9]["seed"], rows[9]["maxPf"]), (1, 2200.0))
        self.assertEqual((rows[9]["label"], rows[9]["possible"]), ("Round 1 bye", [9, 10, 11, 12]))
        self.assertEqual((rows[1]["label"], rows[1]["possible"]), ("Playing round 1", [7, 8, 9, 10, 11, 12]))
        self.assertEqual((rows[1]["pick"], rows[1]["pickStatus"]), (8, "projected"))

    def test_after_round_1(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 1))
        self.assertEqual(draft["through"], 15)
        self.assertEqual({r: (t["label"], t["possible"]) for r, t in team_rows(draft).items()}, {
            9: ("Round 1 bye", [9, 10, 11, 12]), 2: ("Round 1 bye", [9, 10, 11, 12]),
            1: ("Won round 1", [9, 10, 11, 12]), 5: ("Won round 1", [9, 10, 11, 12]),
            7: ("Lost round 1", [7, 8]), 8: ("Lost round 1", [7, 8])})

    def test_after_week_16(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 2))
        self.assertEqual(draft["through"], 16)
        self.assertEqual({r: (t["label"], t["possible"]) for r, t in team_rows(draft).items()}, {
            7: ("Sixth place", [7]), 8: ("Fifth place", [8]),
            1: ("Lost round 2", [9, 10]), 2: ("Lost round 2", [9, 10]),
            9: ("Won round 2", [11, 12]), 5: ("Won round 2", [11, 12])})

    def test_finished_bracket(self):
        draft = build(teams_2025(), load("bracket_2025_final.json"))
        self.assertEqual(draft["through"], 17)
        self.assertEqual({r: (t["label"], t["pick"], t["possible"], t["pickStatus"])
                          for r, t in team_rows(draft).items()}, {
            5: ("Champion", 12, [12], "locked"), 9: ("Runner-up", 11, [11], "locked"),
            2: ("Third place", 10, [10], "locked"), 1: ("Fourth place", 9, [9], "locked"),
            8: ("Fifth place", 8, [8], "locked"), 7: ("Sixth place", 7, [7], "locked")})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the new tests and confirm they fail**

Run: `python3 -m unittest tests.test_draft_order.PlayoffTeams 2>&1 | grep -E "^(KeyError|Ran|FAILED)"`

Expected: `KeyError: 'through'` and `KeyError: 'teams'` lines, then `Ran 4 tests` and `FAILED (errors=4)`.

- [ ] **Step 3: Add the finish labels**

**Edit** `draft_order.py`, find:

```python
PLACEMENT_GAMES = [1, 3, 5]  # bracket `p` values: championship, third-place and fifth-place games
```

Replace with:

```python
PLACEMENT_GAMES = [1, 3, 5]  # bracket `p` values: championship, third-place and fifth-place games
FINISH_LABELS = {1: "Champion", 2: "Runner-up", 3: "Third place", 4: "Fourth place", 5: "Fifth place", 6: "Sixth place"}
```

- [ ] **Step 4: Add the possible-picks and label helpers**

**Edit** `draft_order.py`, find:

```python
def _check_shape(games, rows):
```

Replace with:

```python
def _possible(games):
    """{roster id: set of finishes still reachable}, over every outcome of the games not yet played."""
    reach = {}

    def walk(i, results):
        if i == len(games):
            for rid, place in _finishes(games, results).items():
                reach.setdefault(rid, set()).add(place)
            return
        game = games[i]
        if _has_winner(game):
            walk(i + 1, {**results, game["m"]: (game["w"], game["l"])})
            return
        a, b = _sides(game, results)
        for winner, loser in ((a, b), (b, a)):
            walk(i + 1, {**results, game["m"]: (winner, loser)})

    walk(0, {})
    return reach


def _labels(games, playoff):
    """{roster id: short text for the team's latest recorded result}"""
    byes = {g[key] for g in games if g["r"] == 2 for key in ("t1", "t2")
            if g.get(key) is not None and not g.get(key + "_from")}
    label = {rid: "Round 1 bye" if rid in byes else "Playing round 1" for rid in playoff}
    for game in games:  # in round order, so a later game overwrites an earlier result
        if not _has_winner(game):
            continue
        if game.get("p"):
            won, lost = FINISH_LABELS[game["p"]], FINISH_LABELS[game["p"] + 1]
        else:
            won, lost = f"Won round {game['r']}", f"Lost round {game['r']}"
        label[game["w"]], label[game["l"]] = won, lost
    return label


def _check_shape(games, rows):
```

- [ ] **Step 5: Extend `build_draft` to return team rows and `through`**

**Edit** `draft_order.py`, find:

```python
    n = len(out_of_playoffs)
    picks = [{"pick": i, "status": "locked", "rid": t["rid"], "maxPf": t["maxPf"]}
             for i, t in enumerate(out_of_playoffs, 1)]

    finish = _finishes(games, _play(games, _by_max_pf(rows)))
    played = {g["p"] for g in games if g.get("p") and _has_winner(g)}
    for rid, place in finish.items():
        locked = (place if place % 2 else place - 1) in played  # the placement game that fixes this finish
        pick = {"pick": n + PLAYOFF_TEAMS + 1 - place, "status": "locked" if locked else "projected", "rid": rid}
        if not locked:
            pick["maxPf"] = rows[rid]["maxPf"]
        picks.append(pick)
    picks.sort(key=lambda p: p["pick"])
    return {"picks": picks}
```

Replace with:

```python
    n = len(out_of_playoffs)

    def pick_for(place):  # final finish 1 to 6 -> pick number
        return n + PLAYOFF_TEAMS + 1 - place

    picks = [{"pick": i, "status": "locked", "rid": t["rid"], "maxPf": t["maxPf"]}
             for i, t in enumerate(out_of_playoffs, 1)]
    finish = _finishes(games, _play(games, _by_max_pf(rows)))
    played = {g["p"] for g in games if g.get("p") and _has_winner(g)}
    for rid, place in finish.items():
        locked = (place if place % 2 else place - 1) in played  # the placement game that fixes this finish
        pick = {"pick": pick_for(place), "status": "locked" if locked else "projected", "rid": rid}
        if not locked:
            pick["maxPf"] = rows[rid]["maxPf"]
        picks.append(pick)
    picks.sort(key=lambda p: p["pick"])

    status = {p["pick"]: p["status"] for p in picks}
    reach, labels = _possible(games), _labels(games, playoff)
    playoff_teams = [
        {"rid": rid, "seed": rows[rid]["place"], "maxPf": rows[rid]["maxPf"], "label": labels[rid],
         "pick": pick_for(finish[rid]), "pickStatus": status[pick_for(finish[rid])],
         "possible": sorted(pick_for(place) for place in reach[rid])}
        for rid in sorted(playoff, key=lambda r: rows[r]["place"])]
    through = reg_weeks + max((g["r"] for g in games if _has_winner(g)), default=0)
    return {"season": season, "rounds": rounds, "through": through, "picks": picks, "teams": playoff_teams}
```

- [ ] **Step 6: Run all tests and confirm they pass**

Run: `python3 -m unittest discover 2>&1 | tail -4`

Expected: `Ran 20 tests` and `OK`.

- [ ] **Step 7: Commit**

```bash
git add draft_order.py tests/test_draft_order.py
git commit -m "Add playoff team rows: status labels, possible picks, through week"
```

## Task 4: Ownership and holdings

**Files:**
- Modify: `tests/test_draft_order.py`, `draft_order.py`

- [ ] **Step 1: Write the failing tests**

**Edit** `tests/test_draft_order.py`, find:

```python
if __name__ == "__main__":
    unittest.main()
```

Replace with:

```python
# Sleeper lists only picks that changed hands. roster_id is the team whose slot it is, owner_id the holder.
TRADED = [
    {"season": "2027", "round": 1, "roster_id": 6, "owner_id": 3, "previous_owner_id": 6},
    {"season": "2027", "round": 3, "roster_id": 6, "owner_id": 4, "previous_owner_id": 6},
    {"season": "2027", "round": 1, "roster_id": 2, "owner_id": 3, "previous_owner_id": 2},
    {"season": "2026", "round": 1, "roster_id": 11, "owner_id": 4, "previous_owner_id": 11},  # last year's draft
]


class Ownership(unittest.TestCase):
    def test_traded_and_untraded_picks(self):
        draft = build(teams_2025(), load("bracket_2025_final.json"), TRADED)
        owners = {p["pick"]: p["owners"] for p in draft["picks"]}
        self.assertEqual(owners[3], [3, 6, 4])     # roster 6's slot: rounds 1 and 3 were traded
        self.assertEqual(owners[10], [3, 2, 2])    # roster 2's slot: round 1 was traded
        self.assertEqual(owners[1], [11, 11, 11])  # a 2026 trade does not touch the 2027 draft

    def test_owners_exist_for_projected_picks_too(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 0), TRADED)
        self.assertTrue(all(len(p["owners"]) == 3 for p in draft["picks"]))


class Holdings(unittest.TestCase):
    def setUp(self):
        self.draft = build(teams_2025(), load("bracket_2025_final.json"), TRADED)
        self.by_owner = {h["rid"]: h["rounds"] for h in self.draft["holdings"]}

    def test_every_pick_appears_exactly_once(self):
        listed = [(rnd, item["pick"]) for rounds in self.by_owner.values()
                  for rnd, items in enumerate(rounds) for item in items]
        self.assertEqual(len(listed), 36)
        self.assertEqual(len(set(listed)), 36)
        self.assertEqual(sorted(self.by_owner), list(range(1, 13)))  # every team, even one with no picks

    def test_an_owner_holds_own_and_traded_in_picks_in_pick_order(self):
        self.assertEqual(self.by_owner[3][0], [
            {"pick": 3, "from": 6, "status": "locked"},
            {"pick": 5, "from": 3, "status": "locked"},
            {"pick": 10, "from": 2, "status": "locked"}])
        self.assertEqual(self.by_owner[4][2], [
            {"pick": 3, "from": 6, "status": "locked"},
            {"pick": 4, "from": 4, "status": "locked"}])

    def test_a_traded_away_pick_leaves_the_original_team(self):
        self.assertEqual([i["pick"] for i in self.by_owner[6][0]], [])
        self.assertEqual([i["pick"] for i in self.by_owner[6][1]], [3])
        self.assertEqual([i["pick"] for i in self.by_owner[6][2]], [])

    def test_projected_picks_are_marked_projected(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 0), TRADED)
        round_1 = {h["rid"]: h["rounds"][0] for h in draft["holdings"]}[3]
        self.assertEqual(round_1[-1], {"pick": 12, "from": 2, "status": "projected"})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the new tests and confirm they fail**

Run: `python3 -m unittest tests.test_draft_order.Ownership tests.test_draft_order.Holdings 2>&1 | grep -E "^(KeyError|Ran|FAILED)"`

Expected: `KeyError: 'owners'` and `KeyError: 'holdings'` lines, then `FAILED (errors=6)`.

- [ ] **Step 3: Add owners and holdings**

**Edit** `draft_order.py`, find:

```python
    through = reg_weeks + max((g["r"] for g in games if _has_winner(g)), default=0)
    return {"season": season, "rounds": rounds, "through": through, "picks": picks, "teams": playoff_teams}
```

Replace with:

```python
    through = reg_weeks + max((g["r"] for g in games if _has_winner(g)), default=0)

    traded = {(p["round"], p["roster_id"]): p["owner_id"] for p in traded_picks if p["season"] == season}
    for p in picks:
        p["owners"] = [traded.get((rnd, p["rid"]), p["rid"]) for rnd in range(1, rounds + 1)]

    holdings = {t["rid"]: [[] for _ in range(rounds)] for t in teams}
    for p in picks:  # picks are in pick order, so every list below is too
        for i, owner in enumerate(p["owners"]):
            holdings[owner][i].append({"pick": p["pick"], "from": p["rid"], "status": p["status"]})

    return {"season": season, "rounds": rounds, "through": through, "picks": picks, "teams": playoff_teams,
            "holdings": [{"rid": rid, "rounds": by_round} for rid, by_round in sorted(holdings.items())]}
```

- [ ] **Step 4: Run all tests and confirm they pass**

Run: `python3 -m unittest discover 2>&1 | tail -4`

Expected: `Ran 26 tests` and `OK`.

- [ ] **Step 5: Commit**

```bash
git add draft_order.py tests/test_draft_order.py
git commit -m "Add pick ownership and per-owner holdings to draft_order"
```

## Task 5: Exporter

**Files:**
- Modify: `export_site_data.py`

The exporter's other parts stay as they are. `draft_block()` is its own function so it can be checked against the live API without the slow FantasyPros crawl.

- [ ] **Step 1: Import what the new function needs**

**Edit** `export_site_data.py`, find:

```python
from build_gbgh_2026 import (FP_POSITIONS, FP_SCORING, FP_SCORING_LABEL, SEASON, load_fantasypros,
                             league_owners, load_season, player_totals)
```

Replace with:

```python
from build_gbgh_2026 import (FP_POSITIONS, FP_SCORING, FP_SCORING_LABEL, LEAGUE_ID, SEASON, api,
                             load_fantasypros, league_owners, load_season, player_totals)
from draft_order import BracketShapeError, build_draft
```

- [ ] **Step 2: Add `draft_block()`**

**Edit** `export_site_data.py`, find:

```python
OUT = Path(__file__).with_name("docs") / "data.json"
```

Replace with:

```python
OUT = Path(__file__).with_name("docs") / "data.json"


def draft_block(team_rows, reg_weeks, scored_weeks, rounds):
    """The `draft` section of data.json, or None while the order cannot be shown yet."""
    try:
        return build_draft(team_rows, api(f"league/{LEAGUE_ID}/winners_bracket"),
                           api(f"league/{LEAGUE_ID}/traded_picks"),
                           season=str(int(SEASON) + 1), reg_weeks=reg_weeks, scored_weeks=scored_weeks,
                           rounds=rounds)
    except BracketShapeError as e:  # a bracket problem must not block the standings refresh
        print(f"Draft order skipped: {e}")
        return None
```

- [ ] **Step 3: Write `draft` into the data**

**Edit** `export_site_data.py`, find:

```python
        "teams": team_rows,
        "players": players,
    }
```

Replace with:

```python
        "teams": team_rows,
        "players": players,
        "draft": draft_block(team_rows, reg_weeks, len(weeks), league["settings"]["draft_rounds"]),
    }
```

- [ ] **Step 4: Check it against the live Sleeper API**

This reuses the team rows already in `docs/data.json`, so it does not need FantasyPros.

Run:

```bash
python3 - <<'EOF'
import json
from export_site_data import draft_block
d = json.load(open("docs/data.json"))
args = (d["teams"], d["league"]["regWeeks"], len(d["league"]["weeks"]), 3)
first, second = draft_block(*args), draft_block(*args)
assert first == second and json.dumps(first) == json.dumps(second), "draft block is not stable between runs"
H = {t["rid"]: t["handle"] for t in d["teams"]}
print("through week", first["through"], "| holdings rows", len(first["holdings"]))
for p in first["picks"]:
    print(f'{p["pick"]:>2} {p["status"]:<9} {H[p["rid"]]}')
EOF
```

Expected on 2026-12-15 (before any playoff game; the order of 7 to 12 can change once games are played):

```
through week 14 | holdings rows 12
 1 locked    @lechandrew
 2 locked    @bpgardner
 3 locked    @Nguard14
 4 locked    @lfshore3
 5 locked    @jgrunewald
 6 locked    @MGardner6
 7 projected @mkoncelik03
 8 projected @jklein18
 9 projected @NickGrunewald
10 projected @BC237
11 projected @jmgardner36
12 projected @HK141
```

- [ ] **Step 5: Run the unit tests again, then commit**

Run: `python3 -m unittest discover 2>&1 | tail -3` (expect `OK`).

```bash
git add export_site_data.py
git commit -m "Export the rookie draft order into data.json"
```

## Task 6: Page markup, styles, scripts and the Guidelines changes

**Files:**
- Modify: `docs/index.html`, `docs/app.js`

- [ ] **Step 1: Add the section markup at the end of the Overview tab**

**Edit** `docs/index.html`, find:

```html
      <div class="scroll" id="trend-table" hidden></div>
    </div>
  </section>
```

Replace with:

```html
      <div class="scroll" id="trend-table" hidden></div>
    </div>

    <div id="draft" hidden>
      <h2 id="draft-title">Rookie draft order</h2>
      <div class="card scroll"><table id="draft-picks"></table></div>
      <h2>Playoff teams</h2>
      <div class="card scroll"><table id="draft-teams"></table></div>
      <h2>Who holds what</h2>
      <div class="card scroll"><table id="draft-holdings"></table></div>
      <p class="note" id="draft-note"></p>
    </div>
  </section>
```

- [ ] **Step 2: Add the styles**

**Edit** `docs/index.html`, find:

```css
footer { color: var(--muted);
```

Replace with:

```css
.pk.proj { font-style: italic; color: var(--ink-2); }
td.mine { background: var(--accent-wash); font-weight: 700; }
#draft-holdings td.l { white-space: normal; min-width: 150px; }
footer { color: var(--muted);
```

- [ ] **Step 3: Fix the Guidelines Playoffs card**

**Edit** `docs/index.html`, find:

```html
<li>8 teams make it</li>
```

Replace with:

```html
<li>6 teams make it</li>
```

- [ ] **Step 4: Add Amendment #4 to the Guidelines tab**

Amendment #3 already sets the non-playoff order, so #4 points back to it and adds the playoff half. The date in the note line is the commissioner's call: change it if a different effective date is wanted.

**Edit** `docs/index.html`, find:

```html
        <p>The rookie draft pick order for non-playoff teams will be determined by full-team season-long cumulative points.</p>
      </div>
```

Replace with:

```html
        <p>The rookie draft pick order for non-playoff teams will be determined by full-team season-long cumulative points.</p>
      </div>
      <div class="card">
        <h3>Amendment #4 - Rookie Draft Order for Playoff Teams</h3>
        <p class="note"><em>Added 12/15/2026; effective for the 2027 rookie draft</em></p>
        <p>The rookie draft pick order is set in two parts:</p>
        <ul>
          <li>Picks 1 to 6 go to the non-playoff teams, in the order set by Amendment #3. The team with the fewest points gets pick 1.</li>
          <li>Picks 7 to 12 go to the playoff teams by final playoff finish. The better the finish, the later the pick:
            <ul>
              <li>Champion: pick 12</li>
              <li>Runner-up: pick 11</li>
              <li>Third place: pick 10</li>
              <li>Fourth place: pick 9</li>
              <li>Fifth place: pick 8</li>
              <li>Sixth place: pick 7</li>
            </ul>
          </li>
          <li>The fifth-place game and the third-place game both count. The loser of each takes the earlier pick of the pair.</li>
        </ul>
      </div>
```

- [ ] **Step 5: Bump the script version**

This repo versions the script URL so browsers fetch a changed `app.js` right away (commit `a3ade73`). Without the bump, a visitor with the old script cached would get the new page and no draft section.

**Edit** `docs/index.html`, find:

```html
<script src="app.js?v=3"></script>
```

Replace with:

```html
<script src="app.js?v=4"></script>
```

- [ ] **Step 6: Add the holdings sort state**

**Edit** `docs/app.js`, find:

```js
  playerSort: { key: "fpts", dir: -1 },
};
```

Replace with:

```js
  playerSort: { key: "fpts", dir: -1 },
  holdSort: { key: "owner", dir: 1 },
};
```

- [ ] **Step 7: Redraw the section when the highlighted team changes**

**Edit** `docs/app.js`, find:

```js
  renderStandings(); renderTrend(); renderHeat(); renderWeekly(); renderPlayers();
}
```

Replace with:

```js
  renderStandings(); renderTrend(); renderHeat(); renderWeekly(); renderPlayers(); renderDraft();
}
```

- [ ] **Step 8: Add the drawing code**

**Edit** `docs/app.js`, find:

```js
/* ---------- boot ---------- */
```

Replace with:

```js
/* ---------- rookie draft order ---------- */
const slotLabel = (round, slot) => `${round}.${String(slot).padStart(2, "0")}`;
const bare = handle => handle.replace(/^@/, "");
const statusText = status => (status === "locked" ? "Locked" : "Projected");
const pickRange = picks => (picks.length === 1 ? String(picks[0])
  : picks.every((p, i) => i === 0 || p === picks[i - 1] + 1) ? `${picks[0]} to ${picks.at(-1)}` : picks.join(", "));

function ownerCell(ownerRid, slotRid) {
  return el("td", { class: "l" + (ownerRid === state.team ? " mine" : "") },
    el("div", { class: "team-cell" }, el("div", { class: "h" }, BY_RID[ownerRid].handle),
      ownerRid !== slotRid ? el("div", { class: "n" }, "traded") : null));
}

function renderDraftPicks(D) {
  const rounds = Array.from({ length: D.rounds }, (_, i) => i);
  const th = (label, left) => el("th", { class: left ? "l" : null, scope: "col" }, label);
  const head = el("tr", {}, th("Pick"), th("Team", true), th("Status", true), th("Max PF"),
    rounds.map(i => th(`R${i + 1} owner`, true)));
  const rows = D.picks.map(p => el("tr", { class: p.rid === state.team ? "me" : null },
    el("td", {}, String(p.pick)),
    el("td", { class: "l" }, teamCell(BY_RID[p.rid])),
    el("td", { class: "l" }, statusText(p.status)),
    el("td", {}, fmt(p.maxPf)),
    rounds.map(i => ownerCell(p.owners[i], p.rid))));
  $("#draft-picks").replaceChildren(el("thead", {}, head), el("tbody", {}, rows));
}

function renderDraftTeams(D) {
  const th = (label, left) => el("th", { class: left ? "l" : null, scope: "col" }, label);
  const head = el("tr", {}, th("Seed"), th("Team", true), th("Max PF"), th("Status", true), th("Pick", true), th("Possible picks", true));
  const rows = D.teams.map(t => el("tr", { class: t.rid === state.team ? "me" : null },
    el("td", {}, String(t.seed)),
    el("td", { class: "l" }, teamCell(BY_RID[t.rid])),
    el("td", {}, fmt(t.maxPf)),
    el("td", { class: "l" }, t.label),
    el("td", { class: "l" }, `${t.pick} · ${statusText(t.pickStatus)}`),
    el("td", { class: "l" }, pickRange(t.possible))));
  $("#draft-teams").replaceChildren(el("thead", {}, head), el("tbody", {}, rows));
}

function pickList(items, round, ownerRid) {
  if (!items.length) return "–";
  return items.flatMap((it, i) => [
    i ? ", " : null,
    el("span", { class: "pk" + (it.status === "projected" ? " proj" : "") },
      (it.status === "projected" ? "~" : "") + slotLabel(round, it.pick)
        + (it.from !== ownerRid ? ` (${bare(BY_RID[it.from].handle)})` : "")),
  ]);
}

function renderDraftHoldings(D) {
  const s = state.holdSort;
  const rows = D.holdings.map(h => ({ team: BY_RID[h.rid], rounds: h.rounds, total: h.rounds.reduce((n, items) => n + items.length, 0) }));
  const cols = [
    { key: "owner", label: "Owner", l: true, get: r => r.team.handle.toLowerCase(), render: r => teamCell(r.team) },
    ...Array.from({ length: D.rounds }, (_, i) => ({
      key: "r" + i, label: "R" + (i + 1), l: true, sortable: false, get: () => 0,
      render: r => pickList(r.rounds[i], i + 1, r.team.rid),
    })),
    { key: "total", label: "Total", get: r => r.total },
  ];
  sortableTable($("#draft-holdings"), cols, rows, s, key => {
    s.dir = s.key === key ? -s.dir : (key === "owner" ? 1 : -1);
    s.key = key;
    renderDraftHoldings(D);
  }, r => ({ class: r.team.rid === state.team ? "me" : null }));
}

function renderDraft() {
  const D = DATA.draft;
  $("#draft").hidden = !D;
  if (!D) return;
  $("#draft-title").textContent = `Rookie draft order (${D.season} draft)`;
  renderDraftPicks(D);
  renderDraftTeams(D);
  renderDraftHoldings(D);
  const through = D.through > DATA.league.regWeeks ? `Playoff results through week ${D.through}.` : "No playoff games have been played yet.";
  $("#draft-note").textContent = `${through} Picks 1 to 6 go to the six teams that missed the playoffs, lowest regular-season Max PF first. `
    + "Picks 7 to 12 follow the final playoff finish: the champion takes 12, the runner-up 11, third place 10, fourth 9, fifth 8 and sixth 7. "
    + "Locked picks are final. Projected picks (marked ~) assume every game not yet played goes to the team with the higher regular-season Max PF.";
}

/* ---------- boot ---------- */
```

- [ ] **Step 9: Draw the section when the page loads**

**Edit** `docs/app.js`, find:

```js
    renderPlayerControls(); renderPlayers();
    route();
```

Replace with:

```js
    renderPlayerControls(); renderPlayers(); renderDraft();
    route();
```

- [ ] **Step 10: Check the JavaScript parses**

Run: `node --check docs/app.js && echo syntax ok`

Expected: `syntax ok`.

- [ ] **Step 11: Commit**

```bash
git add docs/index.html docs/app.js
git commit -m "Add rookie draft order section to the Overview tab; Guidelines: 6 playoff teams, Amendment #4"
```

The section stays hidden until `data.json` has a `draft` block, so merging this before the next data refresh is safe. Task 8 checks that.

## Task 7: README and spec wording

**Files:**
- Modify: `README.md`, `specs/2026-12-15-rookie-draft-order-design.md`

Planning turned up two small differences from the spec text: a team that has not played yet needs a label, and a missing Max PF is drawn as a dash like every other missing value on the dashboard.

- [ ] **Step 1: Add the README bullet**

**Edit** `README.md`, find:

```
- **Updates:** `.github
```

Replace with:

```
- **Rookie draft order:** the last section of the Overview tab. `draft_order.py` turns the Sleeper playoff bracket and traded picks into locked and projected picks. Design: `specs/2026-12-15-rookie-draft-order-design.md`.
- **Updates:** `.github
```

- [ ] **Step 2: Add the test command to the README**

**Edit** `README.md`, find:

```
python build_gbgh_2026.py       # private Excel workbook (not committed)
```

Replace with:

```
python build_gbgh_2026.py       # private Excel workbook (not committed)
python -m unittest discover     # run the tests
```

- [ ] **Step 3: Amend the spec's label list**

**Edit** `specs/2026-12-15-rookie-draft-order-design.md`, find:

```
latest result: Round 1 bye,
```

Replace with:

```
latest result: Playing round 1 (no result yet), Round 1 bye,
```

- [ ] **Step 4: Amend the spec's Max PF wording**

**Edit** `specs/2026-12-15-rookie-draft-order-design.md`, find:

```
It is blank for a locked playoff pick
```

Replace with:

```
It shows a dash for a locked playoff pick
```

- [ ] **Step 5: Commit**

```bash
git add README.md specs/2026-12-15-rookie-draft-order-design.md
git commit -m "Document the draft order section; align spec wording with the build"
```

## Task 8: End-to-end check, push and hand-off

**Files:** none changed unless a check fails.

- [ ] **Step 1: Run the whole test suite**

Run: `python3 -m unittest discover -v 2>&1 | tail -5`

Expected: `Ran 26 tests` and `OK`.

- [ ] **Step 2: Build a throwaway site copy that carries the live draft block**

Run:

```bash
SITE=$(mktemp -d) && cp -r docs "$SITE/site" && python3 - "$SITE/site/data.json" <<'EOF'
import json, sys
from export_site_data import draft_block
path = sys.argv[1]
d = json.load(open(path))
d["draft"] = draft_block(d["teams"], d["league"]["regWeeks"], len(d["league"]["weeks"]), 3)
json.dump(d, open(path, "w"), separators=(",", ":"), ensure_ascii=False)
EOF
echo "$SITE" > /tmp/draft_site_dir && echo "site copy: $SITE/site"
```

Expected: a line `site copy: /tmp/tmp.XXXXXXXX/site`.

- [ ] **Step 3: Write the browser check**

Playwright and Chromium are already installed in this environment. Do not reinstall them.

**Create** `/tmp/draft_check.js`:

```js
const { chromium } = require("playwright");
const assert = require("assert");
(async () => {
  const browser = await chromium.launch();
  const errors = [];
  const open = async (opts = {}) => {
    const page = await browser.newPage(opts);
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", e => errors.push(String(e)));
    return page;
  };

  const page = await open({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  await page.goto("http://localhost:8765/#overview");
  await page.waitForSelector("#draft:not([hidden])");
  const count = sel => page.locator(sel).count();
  assert.equal(await count("#draft-picks tbody tr"), 12);
  assert.equal(await count("#draft-teams tbody tr"), 6);
  assert.equal(await count("#draft-holdings tbody tr"), 12);
  assert.match(await page.locator("#draft-title").textContent(), /Rookie draft order \(2027 draft\)/);

  const rowText = async (sel, i) => (await page.locator(`${sel} tbody tr`).nth(i).innerText()).replace(/\s+/g, " ");
  console.log("pick 1 :", await rowText("#draft-picks", 0));
  console.log("pick 7 :", await rowText("#draft-picks", 6));
  console.log("team   :", await rowText("#draft-teams", 0));
  const holdRow = name => page.locator("#draft-holdings tbody tr", { hasText: name }).first();
  const mine = (await holdRow("@MGardner6").innerText()).replace(/\s+/g, " ");
  console.log("holds  :", mine);
  assert.ok(mine.includes("1.05 (jgrunewald)") && mine.includes("~1.09 (NickGrunewald)") && mine.includes("~1.10 (BC237)"));
  assert.ok((await rowText("#draft-picks", 0)).includes("Locked") && (await rowText("#draft-picks", 6)).includes("Projected"));

  // the highlight follows the team picker
  await page.selectOption("#team-pick", "1");
  assert.equal(await count("#draft-picks tbody tr.me"), 1);
  assert.ok(await count("#draft-picks td.mine") >= 3);
  assert.equal(await count("#draft-holdings tbody tr.me"), 1);
  await page.locator("#draft").screenshot({ path: "/tmp/draft-desktop.png" });

  // sorting by Total puts the most picks first and all 36 picks are accounted for
  await page.locator("#draft-holdings th", { hasText: "Total" }).click();
  const totals = (await page.locator("#draft-holdings tbody tr td:last-child").allInnerTexts()).map(Number);
  assert.deepEqual(totals, [...totals].sort((a, b) => b - a));
  assert.equal(totals.reduce((a, b) => a + b, 0), 36);

  // Guidelines: playoff count fixed, Amendment #4 added after #3, nothing else added or removed
  const rules = await page.evaluate(() => document.querySelector("#view-guidelines").textContent);
  assert.ok(rules.includes("6 teams make it") && !rules.includes("8 teams make it"));
  assert.ok(rules.indexOf("Amendment #3") < rules.indexOf("Amendment #4"), "Amendment #4 should follow #3");
  for (const line of ["Champion: pick 12", "Runner-up: pick 11", "Third place: pick 10",
                      "Fourth place: pick 9", "Fifth place: pick 8", "Sixth place: pick 7"]) {
    assert.ok(rules.includes(line), "missing Amendment #4 line: " + line);
  }
  assert.ok(rules.includes("The fifth-place game and the third-place game both count."));
  assert.equal(await count("#view-guidelines .card"), 14, "10 rule cards plus 4 amendments");
  assert.ok(rules.includes("Amendment #1 - Rookie Draft") && rules.includes("Amendment #2 - Trading 1st Rounders"));
  const guide = await open({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  await guide.goto("http://localhost:8765/#guidelines");
  await guide.locator("#view-guidelines .card", { hasText: "Amendment #4" }).screenshot({ path: "/tmp/guidelines-amendment4.png" });

  // phone: the page itself must not scroll sideways
  const phone = await open({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2 });
  await phone.goto("http://localhost:8765/#overview");
  await phone.waitForSelector("#draft:not([hidden])");
  assert.ok(await phone.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), "page scrolls sideways on a phone");
  await phone.locator("#draft").screenshot({ path: "/tmp/draft-phone.png" });

  // draft: null, and an older data.json with no draft key, both hide the section
  for (const change of [body => { body.draft = null; }, body => { delete body.draft; }]) {
    const p = await open();
    await p.route("**/data.json", async route => {
      const body = await (await route.fetch()).json(); change(body);
      await route.fulfill({ json: body });
    });
    await p.goto("http://localhost:8765/#overview");
    await p.waitForSelector("#tiles .tile");
    assert.equal(await p.locator("#draft").isHidden(), true);
  }

  assert.deepEqual(errors, [], "console errors: " + errors.join(" | "));
  console.log("ALL CHECKS PASSED");
  await browser.close();
})().catch(e => { console.error("FAILED:", e.message); process.exit(1); });
```

- [ ] **Step 4: Run the browser check**

Run:

```bash
SITE=$(cat /tmp/draft_site_dir)
python3 -m http.server 8765 --directory "$SITE/site" >/dev/null 2>&1 &
SERVER=$!
sleep 1
NODE_PATH=$(npm root -g) node /tmp/draft_check.js; STATUS=$?
kill $SERVER
exit $STATUS
```

Expected: the printed rows, then `ALL CHECKS PASSED`. The pick 1 line starts `1 @lechandrew` and contains `Locked`. The `holds` line for `@MGardner6` contains `1.05 (jgrunewald), ~1.09 (NickGrunewald), ~1.10 (BC237)`.

- [ ] **Step 5: Look at the screenshots**

Open `/tmp/draft-desktop.png`, `/tmp/draft-phone.png` and `/tmp/guidelines-amendment4.png`. The last one should show the Amendment #4 card in the same style as Amendment #3, with the six finish lines indented as a sub-list. For the draft screenshots, confirm: three tables, the highlighted team's row tinted, projected picks in italics with a `~`, and no clipped text. The sticky tab bar can show up in the middle of an element screenshot. That is a screenshot artifact, not a bug.

- [ ] **Step 6: Push and update the pull request**

```bash
git push origin claude/wonderful-lovelace-be1qgk
```

Then update the description of the open pull request for this branch so it lists the code changes and the test and browser results. The page deploys when the pull request merges. The section stays hidden until the next data refresh writes `draft` into `data.json`. To show it sooner, run **Actions, Update league data, Run workflow**. Round 1 starts Thursday, Dec 17, and the scheduled refresh is Tuesday, Dec 22.
