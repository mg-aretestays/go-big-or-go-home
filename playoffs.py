"""Playoffs Overview for the dashboard.

Pure logic with no network access. export_site_data.py hands in the same Sleeper winners bracket, traded picks and
playoff scores as for draft_order.py, and writes the result to docs/data.json as `playoffs`: every bracket game with
its teams and scores, where the playoffs stand, and for each owner a root-for guide.
Design: specs/2026-12-22-playoffs-overview-design.md
"""
from draft_order import PLAYOFF_TEAMS, build_draft, pick_number, resolve_games

GAME_NAMES = {1: "Championship", 3: "Third-place game", 5: "Fifth-place game"}


def build_playoffs(teams, bracket, traded_picks, *, season, reg_weeks, scored_weeks, rounds, scores=None):
    """Return the `playoffs` block for data.json, or None when the bracket cannot be shown yet.

    The arguments are build_draft's. A game is "final" once it has a winner, recorded or decided by scores,
    "next" when both teams are known but it is not decided, and "later" while a team is still unknown.
    """
    scores = scores or {}
    args = {"season": season, "reg_weeks": reg_weeks, "scored_weeks": scored_weeks, "rounds": rounds}
    draft = build_draft(teams, bracket, traded_picks, scores=scores, **args)
    if draft is None:
        return None

    place = {t["rid"]: t["place"] for t in teams}
    n = len(teams) - PLAYOFF_TEAMS  # teams that missed the playoffs and pick first
    games = []
    for g in resolve_games(bracket, scores):
        points = scores.get(g["r"], {})  # a game's scores come from its own round's week, never an earlier one
        known = all(side["rid"] is not None for side in g["sides"])
        games.append({
            "m": g["m"], "r": g["r"], "week": reg_weeks + g["r"], "p": g["p"],
            "name": GAME_NAMES.get(g["p"], f"Round {g['r']}"),
            "sides": [{"rid": s["rid"], "seed": place.get(s["rid"]), "pts": points.get(s["rid"]), "from": s["from"]}
                      for s in g["sides"]],
            "winner": g["w"],
            "state": "final" if g["w"] is not None else "next" if known else "later",
            "stake": {"winner": pick_number(g["p"], n), "loser": pick_number(g["p"] + 1, n)} if g["p"] else None,
        })

    waiting = min((g for g in games if g["state"] != "final"), key=lambda g: g["r"], default=None)
    upcoming = {"round": waiting["r"], "week": waiting["week"]} if waiting else None
    champion = next((g["winner"] for g in games if g["p"] == 1), None)

    return {"games": games, "next": upcoming, "champion": champion,
            "guide": _guide(teams, bracket, traded_picks, scores, args, draft, games)}


def _guide(teams, bracket, traded_picks, scores, args, draft, games):
    """{owner roster id: {"holds", "games"}}: the playoff picks each owner holds, and for each game still to be
    played who to root for and what each result does to those picks.

    Pick numbers for each result come from the draft projection itself: the game is given that result and
    build_draft projects the rest as usual. A game only moves the picks of the two teams playing in it: another
    team's slot is set by its own games, and any shift in it here would come from other projected results.
    Earlier draft rounds count first when an owner's picks conflict.
    """
    pick_of = {p["rid"]: p for p in draft["picks"]}
    holds = {t["rid"]: [] for t in teams}
    for row in draft["teams"]:
        for rnd, owner in enumerate(pick_of[row["rid"]]["owners"], 1):
            holds[owner].append({"round": rnd, "from": row["rid"], "pick": row["pick"],
                                 "status": row["pickStatus"], "possible": row["possible"]})
    for held in holds.values():
        held.sort(key=lambda h: (h["round"], h["pick"]))

    def pick_numbers(game, winner, loser):
        points = {**scores.get(game["r"], {}), winner: 1.0, loser: 0.0}
        alt = build_draft(teams, bracket, traded_picks, scores={**scores, game["r"]: points}, **args)
        return {row["rid"]: row["pick"] for row in alt["teams"]}

    upcoming = []
    for g in (g for g in games if g["state"] == "next"):
        a, b = (side["rid"] for side in g["sides"])
        upcoming.append((g["m"], (a, pick_numbers(g, a, b)), (b, pick_numbers(g, b, a))))

    guide = {}
    for owner, held in holds.items():
        rows = []
        for m, (a, picks_a), (b, picks_b) in upcoming:
            affected = [h for h in held if h["from"] in (a, b) and picks_a[h["from"]] != picks_b[h["from"]]]

            def cost(picks):  # lower is better, and a 1st-round pick outweighs any later round
                return [sum(picks[h["from"]] for h in affected if h["round"] == rnd) for rnd in range(1, args["rounds"] + 1)]

            root = a if cost(picks_a) < cost(picks_b) else b if cost(picks_b) < cost(picks_a) else None
            rows.append({"m": m, "root": root, "outcomes": [
                {"winner": winner, "picks": [{"round": h["round"], "from": h["from"], "pick": picks[h["from"]]} for h in affected]}
                for winner, picks in ((a, picks_a), (b, picks_b))]})
        guide[owner] = {"holds": held, "games": rows}
    return guide
