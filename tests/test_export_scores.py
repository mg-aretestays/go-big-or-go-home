"""export_site_data.playoff_scores: which Sleeper weeks are read, and how they map to bracket rounds."""
import unittest
from unittest import mock

import export_site_data as ex


def run(reg_weeks, scored_leg):
    asked = []

    def api(path):
        asked.append(path)
        week = int(path.rsplit("/", 1)[1])
        return [{"roster_id": 1, "points": 100.0 + week},
                {"roster_id": 2, "points": 50.0 + week},
                {"roster_id": 3, "points": None}]  # no score yet

    with mock.patch.object(ex, "api", api):
        return ex.playoff_scores(reg_weeks, scored_leg), [int(p.rsplit("/", 1)[1]) for p in asked]


class PlayoffScores(unittest.TestCase):
    def test_nothing_is_read_until_a_playoff_week_is_scored(self):
        self.assertEqual(run(14, 14), ({}, []))

    def test_week_15_is_round_1(self):
        scores, weeks = run(14, 15)
        self.assertEqual(scores, {1: {1: 115.0, 2: 65.0}})
        self.assertEqual(weeks, [15])

    def test_each_scored_playoff_week_is_the_next_round(self):
        scores, weeks = run(14, 17)
        self.assertEqual(sorted(scores), [1, 2, 3])
        self.assertEqual(scores[3], {1: 117.0, 2: 67.0})
        self.assertEqual(weeks, [15, 16, 17])

    def test_weeks_after_the_last_scored_one_are_not_read(self):
        self.assertEqual(run(14, 16)[1], [15, 16])


if __name__ == "__main__":
    unittest.main()
