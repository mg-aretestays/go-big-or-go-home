# Rookie draft order section (Overview tab)

Status: design approved, implementation plan not yet written.
Date: 2026-12-15

## Goal

Add a "Rookie draft order" section as the last section of the Overview tab on the dashboard. It shows where every pick in the 2027 rookie draft stands today, who owns it, and which picks are still open while the playoffs are played.

## Background

- The dashboard is a static page in `docs/`, served by GitHub Pages. `export_site_data.py` writes `docs/data.json`, and `docs/app.js` draws it.
- GitHub Actions refreshes the data Tuesday and Friday mornings (`.github/workflows/update-data.yml`). When only the timestamp would change, nothing is committed.
- `load_season()` in `build_gbgh_2026.py` only reads regular-season weeks (1 to 14). Nothing reads playoff weeks, the bracket, or traded picks today.
- League facts from the Sleeper API: 12 teams, 6 playoff teams, playoffs in weeks 15 to 17, 3 rookie-draft rounds, and the 2026 draft was `linear`.
- Last season's league (`1180203722250768384`) has the same format and a finished bracket. It is the real-data test case.

## Draft order rules

These are the league's rules as given by the commissioner. The section must implement exactly these.

**Which draft.** The 2027 rookie draft, the one this season's results set. In Sleeper's `traded_picks` data this is `season == "2027"`.

**Picks 1 to 6: non-playoff teams.** The six teams not in the playoff bracket, ordered by regular-season Max PF (the existing `maxPf` field). Lowest Max PF takes pick 1, highest takes pick 6. These are locked once the regular season ends.

**Picks 7 to 12: playoff teams, by final finish.** Pick = 13 minus final finish.

| Finish | Pick | Decided by |
|---|---|---|
| Champion | 12 | championship game (bracket game `p: 1`) |
| Runner-up | 11 | championship game |
| Third | 10 | third-place game (`p: 3`) |
| Fourth | 9 | third-place game |
| Fifth | 8 | fifth-place game (`p: 5`) |
| Sixth | 7 | fifth-place game |

Within each placement game, the loser takes the earlier pick of the pair.

**Provisional order.** Until a placement game is played, its pair is ordered by the score each team had in the game it lost to reach that placement game. The lower score takes the earlier pick. This applies to the fifth-place pair (round 1 losers, scores from week 15) and the third-place pair (round 2 losers, scores from week 16). Provisional picks are labelled as such. Once the placement game is played, the result replaces the score order.

**Round order.** Slot order repeats in rounds 2 and 3 (a linear draft, as in 2026). Slot 4 in round 2 belongs to the same team as slot 4 in round 1.

**Ownership.** Sleeper's `traded_picks` lists only picks that changed hands: `{round, season, roster_id, owner_id}`, where `roster_id` is the team the slot belongs to and `owner_id` is the current owner's roster id. A pick with no entry belongs to its original team.

## What happens at each stage

| After | Picks 1 to 6 | Picks 7, 8 | Picks 9, 10 | Picks 11, 12 |
|---|---|---|---|---|
| Regular season (today) | Locked | Open | Open | Open |
| Round 1 (week 15) | Locked | Provisional | Open | Open |
| Round 2 and fifth-place game (week 16) | Locked | Locked | Provisional | Open, two finalists named |
| Championship and third-place game (week 17) | Locked | Locked | Locked | Locked |

A pick is Open when its team is not known. The Team cell shows "TBD" when more than two teams could still land there, and "A or B" when two could.

## What the page shows

A heading, "Rookie draft order (2027 draft)", then two tables and a note. Both tables use the existing `card scroll` and `table` styles. The section goes after the "Points by week" card in `#view-overview`.

**Picks table (12 rows).** Columns: Pick, Team, Status, R1 owner, R2 owner, R3 owner.
- Status reads Locked, Provisional, or Open. Locked picks 1 to 6 also show the Max PF that set them.
- Owner cells show the current owner. An owner that differs from the slot's team is visually marked as a traded pick.
- Open picks leave the owner cells blank, because ownership follows the team and the team is not known yet.
- A row is tinted (`me`) when the highlighted team is the row's team. An owner cell is emphasised when it names the highlighted team.

**Playoff teams table (6 rows).** Columns: Seed, Team, Status, Possible picks, R1 owner, R2 owner, R3 owner.
- Status is a short label for the team's latest result: Round 1 bye, Won round 1, Lost round 1, Won round 2, Lost round 2, Champion, Runner-up, Third place, Fourth place, Fifth place, Sixth place.
- Possible picks is the set of picks the team can still finish with. Before week 15, the two bye teams show 9 to 12 and the other four show 7 to 12. The set narrows as games finish and ends as one pick.
- Owner cells always show, since ownership follows the team.

**Note under the tables.** The rules above in plain words, "playoff results through week N", and a line that the order is a projection until all placement games are played.

**Hidden state.** When `draft` is `null` (see below) the section is not rendered.

## Data contract

`export_site_data.py` adds a top-level `draft` object to `data.json`. The page does no bracket logic.

```json
"draft": {
  "season": "2027",
  "rounds": 3,
  "through": 14,
  "picks": [
    {"pick": 1, "status": "locked", "rid": 11, "maxPf": 1010.68, "owners": [11, 11, 11]},
    {"pick": 7, "status": "provisional", "rid": 4, "owners": [4, 4, 4]},
    {"pick": 11, "status": "open", "candidates": [2, 9], "owners": null}
  ],
  "teams": [
    {"rid": 9, "seed": 1, "label": "Round 1 bye", "possible": [9, 10, 11, 12], "owners": [7, 7, 7]}
  ]
}
```

- `rid` values are Sleeper roster ids, the same ids as `teams[].rid`.
- `owners` is indexed by round (index 0 is round 1) and holds current-owner roster ids.
- `through` is the last week with a finished playoff game, or the last regular-season week when none is finished.
- No timestamps inside `draft`, so the "nothing changed, commit nothing" check keeps working.

`draft` is `null` when any of these is true: the regular season has unscored weeks, the bracket's round 1 is not seeded yet, or the bracket is not the expected shape (6 teams with placement games `p: 1`, `p: 3`, `p: 5`). The last case also prints a warning to the run log. A bracket problem must not block the standings refresh.

## Computation

- **Playoff teams** are the rosters in the winners bracket. Seed is the team's `place` in the existing standings, which matches Sleeper's seeding (record, then points for). For this season, the bracket's six teams are the top six by `place`.
- **Non-playoff teams** are the other six rosters, sorted ascending by `maxPf`. A Max PF tie, which is not expected, is broken by lower `pf` taking the earlier pick.
- **Possible finishes per team.** The bracket has at most seven games. Enumerate every outcome of the games not yet decided (at most 128 combinations) and take the union of finishes each team reaches. This gives the exact Possible picks and the candidate teams for each pick, and it needs no per-stage special cases.
- **Provisional.** Only the fifth-place and third-place pairs can be provisional. Such a pair is provisional when its placement game is undecided and both teams are known. Order by the lost-game scores. Equal scores are broken by seed, with the worse seed taking the earlier pick. The championship pair is never provisional: once the finalists are known it stays Open ("A or B") until the game is played.
- **Placement game tie.** If a finished placement game has no winner in the bracket, the pair stays provisional until Sleeper names one.
- **Scores.** A bracket game in round `r` is played in week `playoff_week_start + r - 1`. A team's score is its `points` for that week in `matchups/{week}`.
- **Ownership.** Build a lookup from `traded_picks` for season `2027`, keyed by `(round, roster_id)`. The owner of a team's pick in a round is the lookup value, or the team itself when there is no entry.

## Files

| File | Change |
|---|---|
| `draft_order.py` (new) | Pure function that takes the bracket, playoff-week scores, traded picks and team rows, and returns the `draft` object. No network access. |
| `export_site_data.py` | Fetch `winners_bracket`, playoff-week matchups and `traded_picks`; call `draft_order`; write `draft`. Standings, heat map and FantasyPros loading are untouched. |
| `docs/index.html` | Section markup at the end of `#view-overview`. |
| `docs/app.js` | `renderDraft()`, called at boot and from `setTeam()`. |
| `tests/test_draft_order.py`, `tests/fixtures/` (new) | Unit tests and small JSON fixtures. Uses the standard library `unittest`, so `requirements.txt` does not change. |
| `README.md` | One line noting the draft section and its data sources. |

## Testing

No playoff game has been played this season, so the logic cannot be checked against live results until Tuesday, Dec 22. Tests use fixtures.

- **Finished bracket, real data.** Save last season's bracket and week 15 to 17 scores as a fixture. Expected final picks: 7 goes to roster 7, 8 to roster 8, 9 to roster 1, 10 to roster 2, 11 to roster 9, 12 to roster 5.
- **Truncated stages.** The same fixture cut after round 1, after week 16 and before week 15.
  - After round 1: pick 7 is provisional for roster 7 (week 15 score 111.84) and pick 8 for roster 8 (127.22). Picks 9 to 12 are open.
  - After week 16 with the third-place game unplayed: picks 7 and 8 are locked, pick 9 is provisional for roster 1 (121.68) and pick 10 for roster 2 (127.22). Picks 11 and 12 are open, with the two finalists named.
  - Before week 15: Possible picks are 9 to 12 for the two bye teams and 7 to 12 for the other four.
- **Picks 1 to 6.** Six non-playoff teams sort by `maxPf` ascending, including a tie.
- **Ownership.** Traded and untraded picks, all three rounds.
- **Placement game tie.** A finished game with no winner stays provisional.
- **Null cases.** Unscored regular-season weeks, an unseeded bracket, a bracket of the wrong shape.
- **Exporter.** The no-change check still skips the write when only the timestamp differs.
- **Manual check.** Run `python export_site_data.py` against the live API. Today's expected result: picks 1 to 6 locked, picks 7 to 12 open, byes showing 9 to 12.

## Out of scope

- Editing the Guidelines tab. It currently says 8 teams make the playoffs, but the league is configured for 6. The playoff-order rule for picks 7 to 12 is also not written there. Both are worth a separate change.
- The Excel workbook.
- A top-of-page tile for the highlighted team's picks.
- A per-owner "who holds what" view.
- Win probabilities or odds.
- Sleeper's consolation (losers) bracket. Non-playoff order uses Max PF only.

## Assumptions to revisit

- The 2027 rookie draft is linear with three rounds, like 2026. If the league changes the format, round 2 and 3 slot order changes.
- The tiebreaks above (Max PF tie, equal provisional scores) are unspecified by the league and chosen here to be deterministic.
- Because the placement-game loser takes the earlier pick, the fifth-place game rewards losing. The league chose this rule and the design implements it as given.
