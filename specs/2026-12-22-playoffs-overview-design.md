# Playoffs Overview tab: design

Status: built and live (2026-12-22). Asked for by the league commissioner on 2026-12-22.

## Goal

Give the fantasy playoffs their own place on the dashboard. The tab shows the bracket with scores and a root-for guide that tells each owner which playoff results move the rookie picks they hold. Every playoff feature goes on this tab. The Draft Picks tab stays about draft picks only.

## Placement and rules

- A new tab named "Playoffs Overview" is the second tab, right after Overview. Hash: `#playoffs`.
- The tab link is hidden, and `#playoffs` falls back to Overview, whenever `data.json` has no `playoffs` block. The block is missing until the regular season is over, the same as the `draft` block.
- No element may have `id="playoffs"`, because that would hijack the `#playoffs` hash. The view is `#view-playoffs`.
- Season numbers stay frozen at the end of the regular season (see the draft design). The `playoffs` block is the only other place that reads playoff weeks.
- The loser bowl (Sleeper's `losers_bracket`) decides nothing in the league and stays out of the dashboard.
- The page does not show whether a result came from Sleeper or from the final scores. A game is final once it has a winner by either route (see the draft design, "Games decided by scores").

## What the page shows

**Bracket.** A status line ("Round 1 is final. Next up: round 2, week 16.", or the champion once the final is decided), then one section per round ("Round 1 · Week 15"), each holding that round's game cards. The weeks come from `playoff_week_start`.

A game card shows:
- "Game N", with the placement name for the championship, third-place and fifth-place games, and a state: Final, Up next (both teams known), or Later (a team is not known yet).
- Both teams with seed and team name. A team that is not known yet shows "Winner of game N" or "Loser of game N".
- Each team's score for the game's own week, once that week is fully scored. A final game marks the winner W and the loser L.
- For placement games, the picks at stake: "Winner takes pick 7, loser takes pick 8".
- A note when the scores are tied and Sleeper has not recorded a winner.
- An outline when either team is the team picked in the "Highlight" menu.

A bye team has a week 15 score, but its first game is in round 2, so only its week 16 score is ever shown on its card.

**Root-for guide.** Follows the "Highlight" menu, like the Draft Picks tab does. For that owner:
- A table of the playoff picks they hold: the pick label (round.pick, with the original team in brackets when traded), its status, and the picks it can still land on.
- One card for each game that has both teams known and no winner yet. The card says who to root for and, for each result, where the owner's picks from the two teams playing in that game would land. A game does not move any other team's picks, because those slots are set by that team's own games. A card says "No effect on these picks" when neither result moves them, and "Either result works out the same" when picks trade places with no net gain.
- An owner who holds no playoff picks sees one line saying so.

The guide shows the conflict built into pick trading: a pick's owner wants the team to finish low, because the better the finish the later the pick, except in the fifth-place game, where the winner takes the earlier pick.

## Data contract

`data.json` gets a top-level `playoffs` block, or `null`:

```
{
  "games": [{"m", "r", "week", "p", "name", "state", "winner", "stake",
             "sides": [{"rid", "seed", "pts", "from"}, {...}]}],   // game order
  "next": {"round", "week"} | null,
  "champion": roster id | null,
  "guide": {"<owner roster id>": {"holds": [...], "games": [...]}}
}
```

- `state` is `final` (has a winner), `next` (both teams known, no winner) or `later`.
- A side's `rid` is `null` while the game it comes from is undecided, and `from` then names that game (`{"kind": "w" or "l", "m": n}`). `seed` is the team's standings place. `pts` is the team's score in the game's own week, or `null` until that week is fully scored.
- `stake` is `{"winner": pick, "loser": pick}` for placement games and `null` otherwise. It uses the same pick rule as the draft (`draft_order.pick_number`).
- `holds`: `{"round", "from", "pick", "status", "possible"}`, sorted by round then pick. `from` is the team whose slot it is. `pick`, `status` and `possible` are that team's values from the `draft` block.
- `guide[owner].games`: `{"m", "root", "outcomes"}`. `outcomes` has one entry per side, `{"winner", "picks": [{"round", "from", "pick"}]}`, listing only the owner's picks from the two teams in the game whose slot differs between the two results. `root` is the roster id to root for, or `null`.
- The block holds no timestamps, so a refresh that changes nothing commits nothing.

## Computation

- The bracket, scores and traded picks are the ones the draft block uses (`draft_order.resolve_games` gives each game's teams and result, including results decided by scores).
- **Pick numbers for a result.** The game is given that result and `build_draft` projects the rest as usual (games not yet played go to the higher regular-season Max PF). Pick numbers come from the resulting `draft["teams"]`, so a team's own path through the later games is included. Only the two teams playing in the game are compared. Another team's slot can shift in that projection (for example, the loser of game 4 may be the next opponent of the team that loses game 3), but that depends on other results that have not happened, so it is left out. Revised 2026-12-22 after the commissioner pointed out that game 4 appeared to move BC237's slot.
- **Who to root for.** For each result, add up the pick numbers of the owner's affected picks, separately for each draft round. A lower total is better. Compare the round 1 totals first, then round 2, then round 3. The side whose result gives the lower total is the one to root for. Equal in every round gives `root: null`.
- A game with a tied score and no recorded winner counts as undecided, and its card shows the tie note.

## Files

| File | Change |
|---|---|
| `draft_order.py` | New public `resolve_games(bracket, scores)` and `pick_number(place, n)`. `build_draft` uses `pick_number`. Results decided by scores carry `via: "scores"`. |
| `playoffs.py` (new) | Pure `build_playoffs(...)`. No network access. |
| `export_site_data.py` | `playoff_blocks` replaces `draft_block`. It fetches the bracket, traded picks and playoff scores once and builds both the `draft` and `playoffs` sections. A bracket of the wrong shape hides both and does not stop the refresh. |
| `docs/index.html` | Second nav link `#tab-playoffs` (hidden until there is a `playoffs` block), the `#view-playoffs` section, a few styles, and `app.js?v=7`. |
| `docs/app.js` | `renderPlayoffs()` with the bracket and the guide, called at boot and from `setTeam()`. `route()` knows the `playoffs` view. |
| `tests/test_playoffs.py` (new), `tests/test_draft_order.py`, `tests/test_export_scores.py` | Unit tests. |

## Testing

- **Games.** With this season's real week 15 scores: round 1 is final with scores and seeds; games 3, 4 and 5 are Up next with the right teams and no scores (the bye teams' week 15 scores must not appear on their round 2 cards); games 6 and 7 are Later and say which game they wait on; stakes are 7/8, 12/11 and 10/9; the status is round 2, week 16. A finished bracket has a champion and nothing next. A regular season that is not finished gives `None`.
- **Guide.** For an owner holding the 1st-round picks of rosters 5 and 6, worked out by hand from Max PF: game 3 root for roster 9, game 5 root for roster 6 (the fifth-place winner takes pick 7), and nothing to root for in game 4, whose teams (2 and 10) are not theirs. For an owner holding roster 5's 1st, roster 2's 2nd and roster 10's 3rd, game 4 moves only the picks of rosters 2 and 10 (2.12 and 3.09 if roster 2 wins, 2.10 and 3.11 if roster 10 wins) and never roster 5's, so the root is roster 10. An owner with no playoff picks has nothing to root for. Two picks that swap give no root. A 1st-round gain outweighs a 2nd-round loss. A finished bracket has no games.
- **Exporter.** One fetch of each endpoint serves both blocks. A bracket of the wrong shape gives `(None, None)`.
- **Page**, checked in headless Chromium on desktop, a 390px and a 360px phone: tab order, bracket cards and scores, the guide for two different owners, the highlight following the team menu, the Draft Picks tab has no bracket, the tab hides when there is no `playoffs` block, no sideways scroll, no console errors.

## Out of scope

- The loser bowl.
- A label on the page that separates Sleeper's record from a result decided by scores.
- Playoff odds. The guide uses the draft's simple Max PF projection for games not yet played.

## Assumptions to revisit

- Counting 1st-round picks first is a judgement. An owner who holds a 1st that gains one spot and a 2nd that loses three is told to root for the 1st.
- "Max PF decides the games not yet played" is the same projection the Draft Picks tab uses. If the league wants a different projection, change it in one place (`draft_order._by_max_pf`).
