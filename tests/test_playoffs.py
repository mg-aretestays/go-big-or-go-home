"""Tests for playoffs.py: the Playoffs Overview block (bracket games and the root-for guide)."""
import unittest

from playoffs import build_playoffs
from tests.test_draft_order import WEEK_15_2026, load, teams_2025

ARGS = {"season": "2027", "reg_weeks": 14, "scored_weeks": 14, "rounds": 3}


def pick(season_round, roster_id, owner_id):
    """A traded pick as Sleeper lists it: roster_id is the team whose slot it is, owner_id the holder."""
    return {"season": "2027", "round": season_round, "roster_id": roster_id, "owner_id": owner_id, "previous_owner_id": roster_id}


def this_season(traded=(), scores=WEEK_15_2026):
    return build_playoffs(load("teams_2026_12_15.json"), load("bracket_2026_week15.json"), list(traded), scores=scores, **ARGS)


def games_of(block):
    return {g["m"]: g for g in block["games"]}


class Games(unittest.TestCase):
    def setUp(self):
        self.block = this_season()
        self.games = games_of(self.block)

    def test_round_1_is_final_with_scores_and_standings_seeds(self):
        g1, g2 = self.games[1], self.games[2]
        self.assertEqual((g1["state"], g1["winner"], g1["week"], g1["name"], g1["r"]), ("final", 5, 15, "Round 1", 1))
        self.assertEqual([(s["rid"], s["seed"], s["pts"]) for s in g1["sides"]], [(5, 4, 155.12), (4, 5, 120.64)])
        self.assertEqual((g2["state"], g2["winner"]), ("final", 10))
        self.assertEqual([(s["rid"], s["seed"], s["pts"]) for s in g2["sides"]], [(10, 6, 113.04), (6, 3, 94.88)])

    def test_games_with_both_teams_known_are_next_and_have_no_scores(self):
        for m, teams, name in ((3, [9, 5], "Round 2"), (4, [2, 10], "Round 2"), (5, [4, 6], "Fifth-place game")):
            g = self.games[m]
            self.assertEqual((g["state"], g["winner"], g["week"], g["name"]), ("next", None, 16, name))
            self.assertEqual([s["rid"] for s in g["sides"]], teams)
            self.assertEqual([s["pts"] for s in g["sides"]], [None, None])

    def test_bye_teams_week_15_scores_do_not_show_on_their_round_2_game(self):
        self.assertEqual([s["pts"] for s in self.games[3]["sides"]], [None, None])  # roster 9 scored 175.0 in week 15

    def test_games_waiting_on_earlier_games_say_which(self):
        g6, g7 = self.games[6], self.games[7]
        self.assertEqual((g6["state"], g6["name"], g6["week"]), ("later", "Championship", 17))
        self.assertEqual((g7["state"], g7["name"], g7["week"]), ("later", "Third-place game", 17))
        self.assertEqual([s["rid"] for s in g6["sides"]], [None, None])
        self.assertEqual([s["from"] for s in g6["sides"]], [{"kind": "w", "m": 3}, {"kind": "w", "m": 4}])
        self.assertEqual([s["from"] for s in g7["sides"]], [{"kind": "l", "m": 3}, {"kind": "l", "m": 4}])

    def test_placement_games_say_which_picks_are_at_stake(self):
        self.assertEqual({m: self.games[m]["stake"] for m in range(1, 8)},
                         {1: None, 2: None, 3: None, 4: None,
                          5: {"winner": 7, "loser": 8}, 6: {"winner": 12, "loser": 11}, 7: {"winner": 10, "loser": 9}})

    def test_where_the_playoffs_stand(self):
        self.assertEqual((self.block["next"], self.block["champion"]), ({"round": 2, "week": 16}, None))

    def test_a_finished_bracket_has_a_champion_and_nothing_next(self):
        block = build_playoffs(teams_2025(), load("bracket_2025_final.json"), [], **ARGS)
        self.assertEqual({g["state"] for g in block["games"]}, {"final"})
        self.assertEqual((block["next"], block["champion"]), (None, 5))

    def test_nothing_to_show_while_the_regular_season_is_still_on(self):
        self.assertIsNone(build_playoffs(teams_2025(), load("bracket_2025_final.json"), [], **{**ARGS, "scored_weeks": 13}))


class RootForGuide(unittest.TestCase):
    """This season's bracket after round 1. By Max PF the later games go: roster 9 beats 5, 2 beats 10, 4 beats 6,
    then 2 beats 9 for the title and 5 beats 10 for third. Pick numbers follow from that."""

    def guide(self, *traded, owner=1):
        return this_season(traded)["guide"][owner]

    def test_holds_are_the_playoff_picks_the_owner_has_with_their_projection(self):
        holds = self.guide(pick(1, 5, 1), pick(1, 6, 1))["holds"]
        self.assertEqual(holds, [
            {"round": 1, "from": 6, "pick": 8, "status": "projected", "possible": [7, 8]},
            {"round": 1, "from": 5, "pick": 10, "status": "projected", "possible": [9, 10, 11, 12]}])

    def test_a_team_owns_its_own_picks_unless_traded(self):
        holds = this_season()["guide"][9]["holds"]
        self.assertEqual([(h["round"], h["from"], h["pick"]) for h in holds], [(1, 9, 11), (2, 9, 11), (3, 9, 11)])

    def test_each_game_says_who_to_root_for_and_what_it_does_to_the_picks(self):
        games = {g["m"]: g for g in self.guide(pick(1, 5, 1), pick(1, 6, 1))["games"]}
        self.assertEqual(sorted(games), [3, 4, 5])
        # Roster 5's pick is better the earlier it lands: a loss in round 2 sends it to the third-place game.
        self.assertEqual(games[3], {"m": 3, "root": 9, "outcomes": [
            {"winner": 9, "picks": [{"round": 1, "from": 5, "pick": 10}]},
            {"winner": 5, "picks": [{"round": 1, "from": 5, "pick": 11}]}]})
        # Game 4 is roster 2 against roster 10. Roster 5 is in neither team's way until the third-place game, so
        # the result does not set its slot and the card leaves it out.
        self.assertEqual(games[4], {"m": 4, "root": None, "outcomes": [
            {"winner": 2, "picks": []}, {"winner": 10, "picks": []}]})
        # The fifth-place winner takes the earlier pick (7).
        self.assertEqual(games[5], {"m": 5, "root": 6, "outcomes": [
            {"winner": 4, "picks": [{"round": 1, "from": 6, "pick": 8}]},
            {"winner": 6, "picks": [{"round": 1, "from": 6, "pick": 7}]}]})

    def test_a_game_only_moves_the_picks_of_the_two_teams_playing_in_it(self):
        # Rosters 5 (BC237), 2 (HK141) and 10 (mkoncelik03): the real picks held by the commissioner's roster.
        # Game 4 is roster 2 against roster 10. Roster 5's slot depends on game 3 and the games after it, so
        # game 4 must not appear to move it, even though the loser of game 4 may be roster 5's next opponent.
        games = {g["m"]: g for g in self.guide(pick(1, 5, 1), pick(2, 2, 1), pick(3, 10, 1))["games"]}
        self.assertEqual(games[4], {"m": 4, "root": 10, "outcomes": [
            {"winner": 2, "picks": [{"round": 2, "from": 2, "pick": 12}, {"round": 3, "from": 10, "pick": 9}]},
            {"winner": 10, "picks": [{"round": 2, "from": 2, "pick": 10}, {"round": 3, "from": 10, "pick": 11}]}]})
        for outcome in games[4]["outcomes"]:
            self.assertNotIn(5, [p["from"] for p in outcome["picks"]])
        # Roster 5 plays in game 3, so game 3 does move it.
        self.assertEqual([p["from"] for o in games[3]["outcomes"] for p in o["picks"]], [5, 5])

    def test_an_owner_with_no_playoff_picks_has_nothing_to_root_for(self):
        guide = self.guide(owner=3)  # roster 3 missed the playoffs and holds none of their slots
        self.assertEqual(guide["holds"], [])
        self.assertEqual([(g["m"], g["root"], [o["picks"] for o in g["outcomes"]]) for g in guide["games"]],
                         [(3, None, [[], []]), (4, None, [[], []]), (5, None, [[], []])])

    def test_a_swap_between_two_picks_the_owner_holds_is_no_net_effect(self):
        games = {g["m"]: g for g in self.guide(pick(1, 4, 1), pick(1, 6, 1))["games"]}
        self.assertEqual(games[5], {"m": 5, "root": None, "outcomes": [
            {"winner": 4, "picks": [{"round": 1, "from": 4, "pick": 7}, {"round": 1, "from": 6, "pick": 8}]},
            {"winner": 6, "picks": [{"round": 1, "from": 4, "pick": 8}, {"round": 1, "from": 6, "pick": 7}]}]})

    def test_an_earlier_round_pick_decides_when_picks_conflict(self):
        # Roster 6 winning helps the 1st-round pick (8 to 7) and hurts the 2nd-round pick of roster 4 (7 to 8).
        games = {g["m"]: g for g in self.guide(pick(1, 6, 1), pick(2, 4, 1))["games"]}
        self.assertEqual(games[5]["root"], 6)

    def test_a_finished_bracket_has_no_games_to_root_for(self):
        block = build_playoffs(teams_2025(), load("bracket_2025_final.json"), [], **ARGS)
        self.assertEqual([g["games"] for g in block["guide"].values()], [[]] * 12)


if __name__ == "__main__":
    unittest.main()
