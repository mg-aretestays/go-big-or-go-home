"""export_site_data.playoff_scores: which Sleeper weeks are read, and how they map to bracket rounds."""
import unittest
from unittest import mock

import export_site_data as ex
from tests.test_draft_order import WEEK_15_2026, load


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


class PlayoffBlocks(unittest.TestCase):
    """playoff_blocks fetches the bracket, traded picks and scores once and builds both data.json sections."""

    def run_blocks(self, bracket):
        asked = []

        def api(path):
            asked.append(path.split("/", 2)[-1])  # drop "league/<id>/"
            if path.endswith("winners_bracket"):
                return bracket
            if path.endswith("traded_picks"):
                return []
            return [{"roster_id": rid, "points": pts} for rid, pts in WEEK_15_2026[1].items()]  # matchups/15

        with mock.patch.object(ex, "api", api):
            return ex.playoff_blocks(load("teams_2026_12_15.json"), 14, 14, 3, 15), asked

    def test_both_blocks_come_from_one_set_of_fetches(self):
        (draft, playoffs), asked = self.run_blocks(load("bracket_2026_week15.json"))
        self.assertEqual(draft["picks"][6]["rid"], 4)  # pick 7: the fifth-place game is roster 4 against roster 6
        self.assertEqual(playoffs["games"][0]["winner"], 5)
        self.assertEqual(sorted(asked), ["matchups/15", "traded_picks", "winners_bracket"])

    def test_an_unexpected_bracket_hides_both_sections_instead_of_failing_the_refresh(self):
        self.assertEqual(self.run_blocks(load("bracket_2026_week15.json")[:3])[0], (None, None))


if __name__ == "__main__":
    unittest.main()
