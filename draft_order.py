"""Rookie draft order for the dashboard.

Pure logic with no network access. export_site_data.py hands in the Sleeper winners
bracket and traded picks, and writes the result to docs/data.json as `draft`.
Design: specs/2026-12-15-rookie-draft-order-design.md
"""

PLAYOFF_TEAMS = 6
GAME_COUNT = 7
PLACEMENT_GAMES = [1, 3, 5]  # bracket `p` values: championship, third-place and fifth-place games
FINISH_LABELS = {1: "Champion", 2: "Runner-up", 3: "Third place", 4: "Fourth place", 5: "Fifth place", 6: "Sixth place"}
# Each placement game sets one pair of picks. In the games listed here the winner takes the earlier pick
# of the pair (the fifth-place game: winner pick 7, loser pick 8). In the others the loser takes it.
WINNER_TAKES_EARLIER = {5}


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


def _decided_by_scores(bracket, scores):
    """A copy of the bracket, in game order, with each game that has no recorded winner decided by its final scores.

    scores is {round: {roster id: points}} for the rounds whose week is fully scored. Sleeper records a game's
    winner a day after its scores are final, so this fills the gap until then. A game is decided only when both
    teams are known and have a score in its round, and the scores differ. A recorded result is never changed.
    """
    games = sorted((dict(g) for g in bracket), key=lambda g: (g["r"], g["m"]))
    results = {}
    for game in games:
        if _has_winner(game):
            results[game["m"]] = (game["w"], game["l"])
            continue
        refs = [game[key + "_from"] for key in ("t1", "t2") if game.get(key + "_from")]
        if any(m not in results for ref in refs for m in ref.values()):
            continue  # a game this one depends on is still undecided
        a, b = _sides(game, results)
        points = scores.get(game["r"], {})
        if a is None or b is None or points.get(a) is None or points.get(b) is None or points[a] == points[b]:
            continue  # a tie waits for Sleeper's own result
        winner, loser = (a, b) if points[a] > points[b] else (b, a)
        game["w"], game["l"], game["via"] = winner, loser, "scores"
        results[game["m"]] = (winner, loser)
    return games


def resolve_games(bracket, scores):
    """Every game of the bracket, in game order, with its teams and result as far as they are known.

    Returns [{"m", "r", "p", "sides", "w", "l", "via"}]. via is "sleeper" for a recorded result, "scores" for one
    decided by final scores (see _decided_by_scores) and None for a game still to be played. Each side is
    {"rid", "from"}: rid is the team, or None while the game it comes from is undecided, and from names that game
    as {"kind": "w" or "l", "m": game number} (None for a team seeded straight into the game).
    """
    results, out = {}, []
    for game in _decided_by_scores(bracket, scores):
        sides = []
        for key in ("t1", "t2"):
            ref = game.get(key + "_from")
            if ref:
                (kind, m), = ref.items()
                rid = results[m][0 if kind == "w" else 1] if m in results else game.get(key)
                sides.append({"rid": rid, "from": {"kind": kind, "m": m}})
            else:
                sides.append({"rid": game.get(key), "from": None})
        decided = _has_winner(game)
        if decided:
            results[game["m"]] = (game["w"], game["l"])
        out.append({"m": game["m"], "r": game["r"], "p": game.get("p"), "sides": sides,
                    "w": game["w"] if decided else None, "l": game["l"] if decided else None,
                    "via": (game.get("via") or "sleeper") if decided else None})
    return out


def pick_number(place, n):
    """The rookie draft pick for a final finish (1 to 6) when n teams missed the playoffs and pick first."""
    game = place if place % 2 else place - 1  # the placement game that decides this finish
    if game in WINNER_TAKES_EARLIER:
        place = 2 * game + 1 - place  # the two finishes of the pair trade picks
    return n + PLAYOFF_TEAMS + 1 - place


def _by_max_pf(rows):
    """A choose() that sends the higher Max PF through. Equal Max PF goes to the better seed."""
    def key(rid):
        return (rows[rid]["maxPf"], -rows[rid]["place"])

    def choose(a, b):
        return a if key(a) >= key(b) else b
    return choose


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


def build_draft(teams, bracket, traded_picks, *, season, reg_weeks, scored_weeks, rounds, scores=None):
    """Return the `draft` block for data.json, or None when the order cannot be shown yet.

    teams: dashboard team rows (rid, place, maxPf, pf). bracket: Sleeper's winners_bracket.
    traded_picks: Sleeper's traded_picks. Raises BracketShapeError for an unexpected bracket.
    scores: {round: {roster id: points}} for playoff rounds that are fully scored. They decide any game Sleeper
    has not recorded yet (see _decided_by_scores).
    """
    if scored_weeks < reg_weeks or not bracket:
        return None
    if any(g["r"] == 1 and (g.get("t1") is None or g.get("t2") is None) for g in bracket):
        return None
    rows = {t["rid"]: t for t in teams}
    games = _decided_by_scores(bracket, scores or {})
    playoff = _check_shape(games, rows)

    out_of_playoffs = sorted((t for t in teams if t["rid"] not in playoff), key=lambda t: (t["maxPf"], t["pf"]))
    n = len(out_of_playoffs)

    def pick_for(place):  # final finish 1 to 6 -> pick number
        return pick_number(place, n)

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

    traded = {(p["round"], p["roster_id"]): p["owner_id"] for p in traded_picks if p["season"] == season}
    for p in picks:
        p["owners"] = [traded.get((rnd, p["rid"]), p["rid"]) for rnd in range(1, rounds + 1)]

    holdings = {t["rid"]: [[] for _ in range(rounds)] for t in teams}
    for p in picks:  # picks are in pick order, so every list below is too
        for i, owner in enumerate(p["owners"]):
            holdings[owner][i].append({"pick": p["pick"], "from": p["rid"], "status": p["status"]})

    return {"season": season, "rounds": rounds, "through": through, "picks": picks, "teams": playoff_teams,
            "holdings": [{"rid": rid, "rounds": by_round} for rid, by_round in sorted(holdings.items())]}
