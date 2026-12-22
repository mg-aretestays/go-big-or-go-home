"""Season numbers are frozen at the end of the regular season.

Playoff games feed the rookie draft projections (draft_order.py) and nothing else: no record,
points, Max PF, all-play, luck or seeding may change once the playoffs start. load_season is the
only place those numbers are built, so these tests run it on fake Sleeper data that already has
scores in the playoff weeks and check that none of them are read.
"""
import unittest
from unittest import mock

import build_gbgh_2026 as b

REG_WEEKS = 3          # playoffs start in week 4, so weeks 4 to 6 are playoff weeks
PLAYOFF_BONUS = 1000   # playoff scores are huge so any leak is impossible to miss


def fake_api(requested):
    league = {"settings": {"playoff_week_start": REG_WEEKS + 1, "last_scored_leg": 6},
              "roster_positions": ["QB", "BN"]}
    users = [{"user_id": "u1", "display_name": "one"}, {"user_id": "u2", "display_name": "two"}]
    rosters = [{"roster_id": 1, "owner_id": "u1"}, {"roster_id": 2, "owner_id": "u2"}]

    def matchups(week):
        extra = PLAYOFF_BONUS if week > REG_WEEKS else 0
        return [{"roster_id": 1, "matchup_id": 1, "points": 100 + week + extra, "players_points": {"p1": 100 + week + extra}},
                {"roster_id": 2, "matchup_id": 1, "points": 90 + week + extra, "players_points": {"p2": 90 + week + extra}}]

    def api(path):
        requested.append(path)
        if path.endswith("/users"):
            return users
        if path.endswith("/rosters"):
            return rosters
        if "/matchups/" in path:
            return matchups(int(path.rsplit("/", 1)[1]))
        return league
    return api


class SeasonLock(unittest.TestCase):
    def load(self, weeks_override=None):
        requested = []
        players = {"p1": {"position": "QB"}, "p2": {"position": "QB"}}
        with mock.patch.object(b, "api", fake_api(requested)), mock.patch.object(b, "nfl_players", lambda: players):
            return b.load_season(weeks_override), requested

    def test_playoff_weeks_are_never_read_even_though_they_are_scored(self):
        (_, weeks, reg_weeks, order, teams), requested = self.load()
        self.assertEqual((weeks, reg_weeks), ([1, 2, 3], REG_WEEKS))
        asked = sorted(int(p.rsplit("/", 1)[1]) for p in requested if "/matchups/" in p)
        self.assertEqual(asked, [1, 2, 3])

    def test_asking_for_a_playoff_week_does_not_lift_the_cap(self):
        (_, weeks, _, _, _), requested = self.load(weeks_override=6)
        self.assertEqual(weeks, [1, 2, 3])
        self.assertFalse([p for p in requested if p.endswith(("/4", "/5", "/6"))])

    def test_every_season_number_comes_from_the_regular_season_only(self):
        (_, _, _, order, teams), _ = self.load()
        one = teams[1]
        self.assertEqual(sorted(one["games"]), [1, 2, 3])
        self.assertEqual((one["w"], one["l"], one["t"]), (3, 0, 0))
        self.assertEqual(one["pf"], 101 + 102 + 103)
        self.assertEqual(one["pa"], 91 + 92 + 93)
        self.assertEqual(one["max_pf"], 101 + 102 + 103)
        self.assertEqual((one["ap_w"], one["ap_l"]), (3, 0))
        self.assertEqual([t["rid"] for t in order], [1, 2])


if __name__ == "__main__":
    unittest.main()
