# Rookie draft order (Draft Picks tab)

Status: design approved 2026-12-15. Implementation plan: `plans/2026-12-15-rookie-draft-order.md`.
Date: 2026-12-15

Revision, after launch: the section first shipped as the last section of the Overview tab. It now has its own "Draft Picks" tab, between "Weekly results" and "Players". The rules, data and tables are unchanged. The implementation plan still describes the original Overview placement.

Revision, 2026-12-22: the fifth-place game now gives the earlier pick to the winner (winner pick 7, loser pick 8). Before, the loser took the earlier pick in all three placement games. The third-place game and the championship game are unchanged.

Revision, 2026-12-22 (second): during the playoffs Sleeper records a game's winner and sets the next week's matchups on Wednesday morning, a day after the scores are final. A playoff game with no recorded winner is now decided by its final scores, so the picks and each team's next game are correct from the Tuesday refresh. Sleeper's own result replaces the score result as soon as it is recorded. The loser bowl (Sleeper's `losers_bracket`) decides nothing in the league and stays out of the dashboard.

## Goal

Add a "Draft Picks" tab to the dashboard, between "Weekly results" and "Players", with a "Rookie draft order" section. It shows where every pick in the 2027 rookie draft stands, whether the pick is locked or projected, who owns it, and what each owner holds. The same change also updates the Guidelines tab. It corrects "8 teams make it" to 6, and it adds Amendment #4, which writes the picks 7 to 12 rule into the league rules.

## Background

- The dashboard is a static page in `docs/`, served by GitHub Pages. `export_site_data.py` writes `docs/data.json`, and `docs/app.js` draws it.
- GitHub Actions refreshes the data Tuesday and Friday mornings (`.github/workflows/update-data.yml`). When only the timestamp would change, nothing is committed.
- `load_season()` in `build_gbgh_2026.py` only reads regular-season weeks (1 to 14). Nothing reads the playoff bracket or traded picks today.
- League facts from the Sleeper API: 12 teams, 6 playoff teams, playoffs in weeks 15 to 17, 3 rookie-draft rounds, and the 2026 draft was `linear`.
- Last season's league (`1180203722250768384`) has the same format and a finished bracket. It is the real-data test case.

## Draft order rules

These are the league's rules as given by the commissioner. The section must implement exactly these.

**Which draft.** The 2027 rookie draft, the one this season's results set. In Sleeper's `traded_picks` data this is `season == "2027"`.

**Picks 1 to 6: non-playoff teams.** The six teams not in the playoff bracket, ordered by regular-season Max PF (the existing `maxPf` field). Lowest Max PF takes pick 1, highest takes pick 6.

**Picks 7 to 12: playoff teams, by final finish.** Pick = 13 minus final finish, except that the two finishes of the fifth-place game trade picks (see below).

| Finish | Pick | Decided by |
|---|---|---|
| Champion | 12 | championship game (bracket game `p: 1`) |
| Runner-up | 11 | championship game |
| Third | 10 | third-place game (`p: 3`) |
| Fourth | 9 | third-place game |
| Fifth | 7 | fifth-place game (`p: 5`) |
| Sixth | 8 | fifth-place game |

Within the championship game and the third-place game, the loser takes the earlier pick of the pair. Within the fifth-place game, the winner takes the earlier pick: the winner gets pick 7 and the loser pick 8 (changed 2026-12-22).

**Two statuses.** Every pick is either Locked or Projected.

- **Locked.** The result that sets the pick is final. Picks 1 to 6 are locked once the regular season ends. A playoff pick is locked once the game that fixes it has a winner, either Sleeper's recorded result or the result of the final scores (see Computation): the championship game for picks 11 and 12, the third-place game for picks 9 and 10, the fifth-place game for picks 7 and 8.
- **Projected.** The game that fixes the pick has not been played. The team shown is the current best estimate. Games already played use their real results. Each game not yet played goes to the team with the higher regular-season Max PF. The finishes that come out of that bracket give the projected picks. In the championship and third-place pairs the team with the lower Max PF therefore takes the earlier pick. In the fifth-place pair the team with the higher Max PF takes the earlier pick.

The projection follows the bracket and does not simply sort the playoff teams by Max PF. A plain sort can give a result the bracket rules out. As of 2026-12-15 it would give picks 7 and 8 to two teams that play each other in round 1, when only one of them can lose that game.

**Round order.** Slot order repeats in rounds 2 and 3 (a linear draft, as in 2026). Slot 4 in round 2 belongs to the same team as slot 4 in round 1.

**Ownership.** Sleeper's `traded_picks` lists only picks that changed hands: `{round, season, roster_id, owner_id}`, where `roster_id` is the team the slot belongs to and `owner_id` is the current owner's roster id. A pick with no entry belongs to its original team.

## What happens at each stage

| After | Picks 1 to 6 | Picks 7, 8 | Picks 9, 10 | Picks 11, 12 |
|---|---|---|---|---|
| Regular season (today) | Locked | Projected | Projected | Projected |
| Round 1 (week 15) | Locked | Projected (the two round 1 losers) | Projected | Projected |
| Round 2 and fifth-place game (week 16) | Locked | Locked | Projected (the two round 2 losers) | Projected (the two finalists) |
| Championship and third-place game (week 17) | Locked | Locked | Locked | Locked |

A projected pick always names a team. As results come in, fewer teams can land on each projected pick, and the projection changes only when a real result differs from it.

## What the page shows

A heading, "Rookie draft order (2027 draft)", then three tables. All tables use the existing `card scroll` and `table` styles. They sit in `#view-draft`, a new section between `#view-weekly` and `#view-players`, reached from a "Draft Picks" tab link in the same position. The heading is the first element on its tab, like the first heading on the Heat map and Guidelines tabs.

**Picks table (12 rows).** Columns: Pick, Team, Status, Max PF, R1 owner, R2 owner, R3 owner.
- Status reads Locked or Projected.
- Max PF shows the number that set or projected the pick (picks 1 to 6 and every projected pick). It shows a dash for a locked playoff pick, which a game result set.
- Owner cells show the current owner. An owner that differs from the slot's team is visually marked as a traded pick.
- A row is tinted (`me`) when the highlighted team is the row's team. An owner cell is emphasised when it names the highlighted team.

**Playoff teams table (6 rows).** Columns: Seed, Team, Max PF, Status, Pick, Possible picks.
- Status is a short label for the team's latest result: Playing round 1 (no result yet), Round 1 bye, Won round 1, Lost round 1, Won round 2, Lost round 2, Champion, Runner-up, Third place, Fourth place, Fifth place, Sixth place.
- Pick is the team's pick, marked Locked or Projected.
- Possible picks is the set of picks the team can still finish with. Before week 15, the two bye teams show 9 to 12 and the other four show 7 to 12. The set narrows as games finish and ends as one pick.

**Who holds what (12 rows, one per owner).** Columns: Owner, R1, R2, R3, Total.
- Each round cell lists the picks that owner holds in that round, written round.slot (for example 1.04) and in pick order.
- A pick that came from another team shows that team's handle in parentheses, for example `1.04 (lfshore3)`.
- A projected pick is prefixed with `~` and set in italics.
- Total is the number of picks the owner holds across the three rounds. All 36 picks appear exactly once across the table.
- Default order is owner handle A to Z. The Owner and Total headers sort, using the existing `sortableTable` helper.
- A row is tinted (`me`) when the owner is the highlighted team.
- It covers the 2027 draft only.

**No note under the tables.** The section ends with the holdings table. An explanatory note was built first and removed after launch at the commissioner's request. The rules are written on the Guidelines tab (Amendments #3 and #4).

**Hidden state.** When `draft` is `null` or missing (see below) the "Draft Picks" tab link is hidden, and a visit to `#draft` shows the Overview tab instead.

**Guidelines tab: two changes.**

1. **Correction.** In the "9. Playoffs" card, change "8 teams make it" to "6 teams make it". This matches Sleeper's `playoff_teams` setting and the 12-team league.
2. **New Amendment #4, "Rookie Draft Order for Playoff Teams".** Added after Amendment #3, in the same card format, with the note "Added 12/15/2026; updated 12/22/2026; effective for the 2027 rookie draft". Amendment #3 already sets the non-playoff order by full-team season-long cumulative points, so #4 points back to it for picks 1 to 6 and adds the missing half:
   - Picks 7 to 12 go to the playoff teams by final playoff finish: champion 12, runner-up 11, third place 10, fourth place 9, fifth place 7, sixth place 8.
   - The fifth-place game matters because the winner of that game takes the earlier pick. The card says nothing about the third-place game, whose loser still takes the earlier pick (9) under the rules the design implements.

   The effective date is the commissioner's call and is easy to change in `docs/index.html`. No other Guidelines text changes.

## Data contract

`export_site_data.py` adds a top-level `draft` object to `data.json`. The page does no bracket logic. Values below are illustrative.

```json
"draft": {
  "season": "2027",
  "rounds": 3,
  "through": 14,
  "picks": [
    {"pick": 1, "status": "locked", "rid": 11, "maxPf": 1010.68, "owners": [11, 11, 11]},
    {"pick": 7, "status": "projected", "rid": 10, "maxPf": 1673.02, "owners": [10, 10, 1]}
  ],
  "teams": [
    {"rid": 9, "seed": 1, "maxPf": 2332.96, "label": "Round 1 bye", "pick": 11, "pickStatus": "projected", "possible": [9, 10, 11, 12]}
  ],
  "holdings": [
    {"rid": 3, "rounds": [[{"pick": 3, "from": 3, "status": "locked"}, {"pick": 4, "from": 12, "status": "locked"}, {"pick": 12, "from": 2, "status": "projected"}], [], []]}
  ]
}
```

- `rid` values are Sleeper roster ids, the same ids as `teams[].rid`.
- `owners` is indexed by round (index 0 is round 1) and holds current-owner roster ids.
- In `holdings`, `rounds` is indexed the same way. `from` is the roster id of the team the slot belongs to. In the example, rounds 2 and 3 are shown empty for brevity.
- `maxPf` on a pick is present for picks 1 to 6 and projected picks, and omitted for locked playoff picks.
- `through` is the last week with a finished playoff round (`regWeeks` plus the highest round with a winner), or the last regular-season week when no playoff game is finished.
- No timestamps inside `draft`, so the "nothing changed, commit nothing" check keeps working.

`draft` is `null` when any of these is true: the regular season has unscored weeks, the bracket's round 1 is not seeded yet, or the bracket is not the expected shape (6 teams with placement games `p: 1`, `p: 3`, `p: 5`). The last case also prints a warning to the run log. A bracket problem must not block the standings refresh.

## Computation

- **Playoff teams** are the rosters in the winners bracket. Seed is the team's `place` in the existing standings, which matches Sleeper's seeding (record, then points for). For this season, the bracket's six teams are the top six by `place`.
- **Non-playoff teams** are the other six rosters, sorted ascending by `maxPf`. A Max PF tie, which is not expected, is broken by lower `pf` taking the earlier pick.
- **Resolving the bracket.** Walk the games in order. A game's two teams come from `t1` and `t2`, or from the winner or loser of an earlier game (`t1_from`, `t2_from`). A game with a recorded winner uses it. A game with no recorded winner is decided by the final scores when its round is fully scored (next bullet). A game still undecided goes to the team with the higher `maxPf`; equal `maxPf` goes to the better seed. A game that ended without a named winner counts as not played.
- **Finishes and picks.** The winner of a game with `p: n` finishes in place `n` and the loser in place `n + 1`. Pick = 13 minus finish, except that fifth place takes pick 7 and sixth place pick 8 (`WINNER_TAKES_EARLIER` in `draft_order.py` names the games where the winner takes the earlier pick).
- **Games decided by scores.** Playoff round `r` is played in week `playoff_week_start + r - 1` (round 1 is week 15). Once Sleeper's `last_scored_leg` has reached that week, the round is final. A game with no recorded winner whose two teams are known, and who both have a score that week, goes to the higher score. This runs round by round, so a team's next game follows from the result before it. A tie is left undecided until Sleeper records it. A recorded result is never changed by the scores. A team with a bye still has a score in week 15, but its first game is round 2, so only the week 16 score counts for it.
- **Status.** Picks 1 to 6 are locked. A playoff pick is locked when the game that fixes it (`p: 1` for picks 11 and 12, `p: 3` for 9 and 10, `p: 5` for 7 and 8) has a winner, recorded or decided by scores. Every other playoff pick is projected.
- **Possible picks per team.** The bracket has at most seven games. Enumerate every outcome of the games not yet played (at most 128 combinations) and take the union of the finishes each team reaches.
- **Ownership.** Build a lookup from `traded_picks` for season `2027`, keyed by `(round, roster_id)`. The owner of a team's pick in a round is the lookup value, or the team itself when there is no entry.
- **Holdings.** Group the 36 picks (12 slots times 3 rounds) by current owner.

Playoff-week scores decide games as described above, and nothing else. A game still to be played is projected from regular-season Max PF and the bracket. Season numbers (record, points, Max PF, all-play, luck, seeding) are never touched by playoff games.

## Files

| File | Change |
|---|---|
| `draft_order.py` (new) | Pure function that takes the bracket, traded picks and team rows, and returns the `draft` object. No network access. |
| `export_site_data.py` | Fetch `winners_bracket`, `traded_picks` and the `matchups` of each scored playoff week (`playoff_scores`); call `draft_order`; write `draft`. Standings, heat map and FantasyPros loading are untouched. |
| `docs/index.html` | A "Draft Picks" tab link (`#tab-draft`, hidden until there is a `draft` block) and a `#view-draft` section between the Weekly and Players sections. In the Guidelines "9. Playoffs" card, "8 teams make it" becomes "6 teams make it" (one occurrence). A new "Amendment #4" card after Amendment #3. The script tag moves with every `app.js` change (`?v=3` before this work, `?v=6` now), the repo's convention for getting a changed script past browser caches. |
| `docs/app.js` | `renderDraft()` for the three tables and the tab link, called at boot and from `setTeam()`. `route()` knows the `draft` view and falls back to Overview when there is no `draft` block. |
| `tests/test_draft_order.py`, `tests/fixtures/` (new) | Unit tests and small JSON fixtures. Uses the standard library `unittest`, so `requirements.txt` does not change. |
| `README.md` | One line noting the draft section and its data sources. |

## Testing

No playoff game has been played this season, so the logic cannot be checked against live results until Tuesday, Dec 22. Tests use fixtures.

- **Finished bracket, real data.** Save last season's bracket as a fixture. Expected final picks, all Locked: 7 goes to roster 8 (the fifth-place game winner), 8 to roster 7, 9 to roster 1, 10 to roster 2, 11 to roster 9, 12 to roster 5.
- **Truncated stages.** The same bracket cut at each stage, with Max PF values chosen by the test.
  - Before week 15: all six playoff picks are Projected and follow the bracket.
  - After round 1: picks 7 and 8 go to the two round 1 losers (rosters 7 and 8). The one with the higher Max PF (roster 7) wins the fifth-place game and takes pick 7. Both Projected. Picks 9 to 12 are Projected.
  - After week 16 with the third-place game and final unplayed: picks 7 and 8 are Locked (roster 8 won the fifth-place game and holds pick 7). Picks 9 and 10 go to the round 2 losers (rosters 1 and 2), ordered by Max PF, Projected. Picks 11 and 12 go to the finalists (rosters 9 and 5), Projected.
- **This season's bracket before week 15, Max PF as of 2026-12-15.** Expected projection: pick 7 to roster 4, 8 to roster 10, 9 to roster 6, 10 to roster 5, 11 to roster 9, 12 to roster 2. A plain sort by Max PF would give picks 7 and 8 to rosters 10 and 6, who meet in round 1, and pick 9 to roster 4, so this case guards against it.
- **Picks 1 to 6.** Six non-playoff teams sort by `maxPf` ascending, including a tie.
- **Unnamed winner.** A finished game with no recorded winner and no usable scores is treated as not played, and its picks stay Projected.
- **Scores decide a game.** Round 1 scores alone give the same draft as the same results recorded by Sleeper, and so do rounds 1 and 2 (picks 7 and 8 lock) and all three rounds (the finished draft). A recorded result beats contradicting scores. A tied game waits for Sleeper. A round is not decided while the round before it is missing. This season's real week 15 scores, including the bye teams' own week 15 scores, give pick 7 to roster 4, 8 to roster 6, 9 to roster 10, 10 to roster 5, 11 to roster 9 and 12 to roster 2, all Projected.
- **Reading the scores.** `playoff_scores` reads only playoff weeks up to `last_scored_leg`, maps week 15 to round 1, 16 to round 2 and 17 to round 3, and skips teams with no score.
- **Ownership.** Traded and untraded picks, all three rounds.
- **Holdings.** All 36 picks appear exactly once, and `from` names the slot's team.
- **Null cases.** Unscored regular-season weeks, an unseeded bracket, a bracket of the wrong shape.
- **Exporter.** The no-change check still skips the write when only the timestamp differs.
- **Guidelines.** The Playoffs card reads "6 teams make it". Amendment #4 appears after Amendment #3 with all six finish-to-pick lines and the placement-game sentence. Amendments #1 to #3 and every other card are unchanged.
- **Manual check.** Run `python export_site_data.py` against the live API. As of 2026-12-15 the expected result is picks 1 to 6 Locked (lechandrew, bpgardner, Nguard14, lfshore3, jgrunewald, MGardner6) and picks 7 to 12 Projected (mkoncelik03, jklein18, NickGrunewald, BC237, jmgardner36, HK141).

## Out of scope

- The Excel workbook.
- A top-of-page tile for the highlighted team's picks.
- Win probabilities or odds.
- 2028 and 2029 picks. Sleeper has trade data for them, but their order is not known, so the holdings view covers the 2027 draft only.
- Sleeper's consolation (losers) bracket. Non-playoff order uses Max PF only.

## Assumptions to revisit

- The 2027 rookie draft is linear with three rounds, like 2026. If the league changes the format, round 2 and 3 slot order changes.
- The tiebreaks above (Max PF tie in the non-playoff order, equal Max PF in a projected game) are unspecified by the league and chosen here to be deterministic.
- Max PF stands in for playoff strength. It measures roster ceiling over the regular season, not head-to-head results, so the projection can disagree with the seeds. As of 2026-12-15 it projects the 2-seed to win the title over the 1-seed.
- Season numbers are frozen at the end of the regular season (decided 2026-12-22). Record, points for and against, Max PF, all-play, luck and seeding come from weeks 1 to 14 only, and playoff games change nothing except the draft picks. `load_season` caps its weeks at `playoff_week_start - 1`, and `tests/test_season_lock.py` fails if a playoff week is ever read.
- The third-place game still rewards losing, because its loser takes the earlier pick (9). The fifth-place game was changed on 2026-12-22 so its winner takes the earlier pick (7). The league chose these rules and the design implements them as given.
- Amendment #3 says "full-team season-long cumulative points". This design reads that as the dashboard's Max PF (the best possible lineup score from the whole roster each week, summed over the season), since the amendment exists to stop tanking by benching players. Amendment #4 points back to #3 and does not restate the measure.
