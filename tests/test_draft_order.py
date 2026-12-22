"""Tests for draft_order.py. Run from the repo root: python -m unittest discover -v"""
import json
import unittest
from pathlib import Path

from draft_order import BracketShapeError, build_draft, pick_number, resolve_games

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


def scores_from(bracket, rounds):
    """Final scores that agree with a bracket's recorded results: {round: {roster id: points}}. Winner 120, loser 90."""
    out = {}
    for game in bracket:
        if game["r"] <= rounds:
            out.setdefault(game["r"], {}).update({game["w"]: 120.0, game["l"]: 90.0})
    return out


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
            7: (8, "locked"), 8: (7, "locked"), 9: (1, "locked"),
            10: (2, "locked"), 11: (9, "locked"), 12: (5, "locked")})

    def test_before_week_15_every_playoff_pick_is_projected_from_max_pf(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 0))
        self.assertEqual(playoff_picks(draft), {
            7: (1, "projected"), 8: (8, "projected"), 9: (7, "projected"),
            10: (5, "projected"), 11: (9, "projected"), 12: (2, "projected")})

    def test_after_round_1_the_two_losers_hold_picks_7_and_8(self):
        # The higher Max PF of the two wins the fifth-place game, and the winner takes pick 7.
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 1))
        self.assertEqual(playoff_picks(draft), {
            7: (7, "projected"), 8: (8, "projected"), 9: (1, "projected"),
            10: (5, "projected"), 11: (9, "projected"), 12: (2, "projected")})

    def test_after_week_16_picks_7_and_8_lock_and_the_rest_follow_the_bracket(self):
        draft = build(teams_2025(), cut_after(load("bracket_2025_final.json"), 2))
        self.assertEqual(playoff_picks(draft), {
            7: (8, "locked"), 8: (7, "locked"), 9: (1, "projected"),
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
            7: (7, "projected"), 8: (8, "projected"), 9: (1, "locked"),
            10: (2, "locked"), 11: (9, "locked"), 12: (5, "locked")})

    def test_fifth_place_winner_takes_the_earlier_pick_but_third_place_loser_does(self):
        # Fifth-place game: the winner takes pick 7 and the loser pick 8.
        # Third-place game: the loser takes pick 9 and the winner pick 10.
        for winner, loser in ((8, 7), (7, 8)):
            bracket = load("bracket_2025_final.json")
            for game in bracket:
                if game["m"] == 5:
                    game["w"], game["l"] = winner, loser
            picks = playoff_picks(build(teams_2025(), bracket))
            self.assertEqual((picks[7][0], picks[8][0]), (winner, loser))
            self.assertEqual((picks[9][0], picks[10][0]), (1, 2))  # roster 2 won the third-place game

    def test_this_seasons_bracket_follows_the_bracket_not_a_plain_sort(self):
        # A plain sort by Max PF would give picks 7 and 8 to rosters 10 and 6 and pick 9 to roster 4.
        # But rosters 10 and 6 meet in round 1, so only one of them can be a round 1 loser.
        draft = build(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"))
        self.assertEqual({k: v[0] for k, v in playoff_picks(draft).items()},
                         {7: 4, 8: 10, 9: 6, 10: 5, 11: 9, 12: 2})
        self.assertEqual({v[1] for v in playoff_picks(draft).values()}, {"projected"})


class ScoredResults(unittest.TestCase):
    """Sleeper records a playoff game's winner a day after its scores are final. Until then the scores decide it."""

    def setUp(self):
        self.final = load("bracket_2025_final.json")
        self.teams = teams_2025()
        self.nothing_played = build(self.teams, cut_after(self.final, 0))

    def test_round_1_scores_give_the_same_draft_as_recorded_round_1_results(self):
        from_scores = build(self.teams, cut_after(self.final, 0), scores=scores_from(self.final, 1))
        self.assertEqual(from_scores, build(self.teams, cut_after(self.final, 1)))
        self.assertNotEqual(from_scores, self.nothing_played)

    def test_round_2_scores_lock_picks_7_and_8_like_a_recorded_result(self):
        from_scores = build(self.teams, cut_after(self.final, 0), scores=scores_from(self.final, 2))
        self.assertEqual(from_scores, build(self.teams, cut_after(self.final, 2)))
        picks = playoff_picks(from_scores)
        self.assertEqual((picks[7], picks[8]), ((8, "locked"), (7, "locked")))

    def test_scores_for_every_round_give_the_finished_draft(self):
        from_scores = build(self.teams, cut_after(self.final, 0), scores=scores_from(self.final, 3))
        self.assertEqual(from_scores, build(self.teams, self.final))

    def test_a_recorded_result_beats_the_scores(self):
        upside_down = {r: {rid: 210.0 - pts for rid, pts in games.items()} for r, games in scores_from(self.final, 1).items()}
        recorded = build(self.teams, cut_after(self.final, 1))
        self.assertEqual(build(self.teams, cut_after(self.final, 1), scores=upside_down), recorded)

    def test_a_tied_game_waits_for_sleeper(self):
        tied = {1: {rid: 100.0 for rid in scores_from(self.final, 1)[1]}}
        self.assertEqual(build(self.teams, cut_after(self.final, 0), scores=tied), self.nothing_played)

    def test_a_round_is_not_decided_while_the_round_before_it_is_missing(self):
        later_rounds = {r: games for r, games in scores_from(self.final, 3).items() if r > 1}
        self.assertEqual(build(self.teams, cut_after(self.final, 0), scores=later_rounds), self.nothing_played)

    def test_week_15_scores_of_the_bye_teams_do_not_decide_round_2(self):
        # Real week 15 scores, 2026-12-22. Rosters 9 and 2 had byes but still have a week 15 score, and roster 9
        # (175.0) beat roster 5 (155.12) on it. Their round 2 games are played in week 16, so that must not count.
        week_15 = {1: {5: 155.12, 4: 120.64, 10: 113.04, 6: 94.88, 9: 175.0, 2: 131.32}}
        draft = build(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"), scores=week_15)
        self.assertEqual({k: v[0] for k, v in playoff_picks(draft).items()}, {7: 4, 8: 6, 9: 10, 10: 5, 11: 9, 12: 2})
        self.assertEqual({v[1] for v in playoff_picks(draft).values()}, {"projected"})
        rows = {t["rid"]: t for t in draft["teams"]}
        self.assertEqual({rid: rows[rid]["label"] for rid in (5, 10, 4, 6, 9, 2)},
                         {5: "Won round 1", 10: "Won round 1", 4: "Lost round 1", 6: "Lost round 1",
                          9: "Round 1 bye", 2: "Round 1 bye"})
        self.assertEqual((rows[4]["possible"], rows[6]["possible"]), ([7, 8], [7, 8]))
        self.assertEqual((rows[5]["possible"], rows[10]["possible"]), ([9, 10, 11, 12], [9, 10, 11, 12]))


# Real week 15 scores, 2026-12-22. Rosters 9 and 2 had byes but still have a week 15 score.
WEEK_15_2026 = {1: {5: 155.12, 4: 120.64, 10: 113.04, 6: 94.88, 9: 175.0, 2: 131.32}}


class PickNumber(unittest.TestCase):
    def test_every_finish_with_six_non_playoff_teams(self):
        # champion 12, runner-up 11, third 10, fourth 9, then the fifth-place game: winner 7, loser 8
        self.assertEqual([pick_number(place, 6) for place in range(1, 7)], [12, 11, 10, 9, 7, 8])


class ResolveGames(unittest.TestCase):
    def test_scores_decide_round_1_and_open_the_next_games(self):
        games = {g["m"]: g for g in resolve_games(load("bracket_2026_week15.json"), WEEK_15_2026)}
        self.assertEqual([(games[m]["w"], games[m]["l"], games[m]["via"]) for m in (1, 2)], [(5, 4, "scores"), (10, 6, "scores")])
        teams = lambda m: [side["rid"] for side in games[m]["sides"]]
        self.assertEqual([teams(3), teams(4), teams(5)], [[9, 5], [2, 10], [4, 6]])
        self.assertEqual([games[m]["via"] for m in (3, 4, 5, 6, 7)], [None] * 5)

    def test_a_game_waiting_on_an_earlier_game_has_no_team_yet(self):
        games = {g["m"]: g for g in resolve_games(load("bracket_2026_week15.json"), WEEK_15_2026)}
        self.assertEqual([side["rid"] for side in games[6]["sides"]], [None, None])
        self.assertEqual([side["from"] for side in games[6]["sides"]], [{"kind": "w", "m": 3}, {"kind": "w", "m": 4}])
        self.assertEqual([side["from"] for side in games[7]["sides"]], [{"kind": "l", "m": 3}, {"kind": "l", "m": 4}])
        self.assertEqual([side["from"] for side in games[1]["sides"]], [None, None])

    def test_recorded_results_are_marked_as_sleeper_results(self):
        games = resolve_games(load("bracket_2025_final.json"), {})
        self.assertEqual({g["via"] for g in games}, {"sleeper"})
        self.assertEqual([g["m"] for g in games], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual([[s["rid"] for s in g["sides"]] for g in games[5:]], [[9, 5], [1, 2]])  # championship, third place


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
        self.assertEqual((rows[1]["pick"], rows[1]["pickStatus"]), (7, "projected"))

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
            7: ("Sixth place", [8]), 8: ("Fifth place", [7]),
            1: ("Lost round 2", [9, 10]), 2: ("Lost round 2", [9, 10]),
            9: ("Won round 2", [11, 12]), 5: ("Won round 2", [11, 12])})

    def test_finished_bracket(self):
        draft = build(teams_2025(), load("bracket_2025_final.json"))
        self.assertEqual(draft["through"], 17)
        self.assertEqual({r: (t["label"], t["pick"], t["possible"], t["pickStatus"])
                          for r, t in team_rows(draft).items()}, {
            5: ("Champion", 12, [12], "locked"), 9: ("Runner-up", 11, [11], "locked"),
            2: ("Third place", 10, [10], "locked"), 1: ("Fourth place", 9, [9], "locked"),
            8: ("Fifth place", 7, [7], "locked"), 7: ("Sixth place", 8, [8], "locked")})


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
