"""Write docs/data.json for the public dashboard (GitHub Pages).

Usage:  python export_site_data.py [--weeks N]
Runs weekly in GitHub Actions; see .github/workflows/update-data.yml.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from build_gbgh_2026 import (FP_POSITIONS, FP_SCORING, FP_SCORING_LABEL, LEAGUE_ID, SEASON, api,
                             load_fantasypros, league_owners, load_season, player_totals)
from draft_order import BracketShapeError, build_draft
from playoffs import build_playoffs

OUT = Path(__file__).with_name("docs") / "data.json"


def playoff_scores(reg_weeks, scored_leg):
    """{bracket round: {roster id: points}} for the playoff weeks Sleeper has fully scored.

    Playoff week reg_weeks + 1 is round 1. Sleeper records a game's winner a day after its scores are final,
    so build_draft uses these scores to decide games that have no recorded winner yet.
    """
    return {week - reg_weeks: {m["roster_id"]: m["points"] for m in api(f"league/{LEAGUE_ID}/matchups/{week}")
                               if m.get("points") is not None}
            for week in range(reg_weeks + 1, scored_leg + 1)}


def playoff_blocks(team_rows, reg_weeks, scored_weeks, rounds, scored_leg):
    """The `draft` and `playoffs` sections of data.json, each None while it cannot be shown yet.

    scored_leg is the last week Sleeper has fully scored, playoff weeks included. The season numbers stop at
    reg_weeks; only these two sections read the playoff weeks.
    """
    try:
        bracket = api(f"league/{LEAGUE_ID}/winners_bracket")
        traded = api(f"league/{LEAGUE_ID}/traded_picks")
        args = {"season": str(int(SEASON) + 1), "reg_weeks": reg_weeks, "scored_weeks": scored_weeks,
                "rounds": rounds, "scores": playoff_scores(reg_weeks, scored_leg)}
        return build_draft(team_rows, bracket, traded, **args), build_playoffs(team_rows, bracket, traded, **args)
    except BracketShapeError as e:  # a bracket problem must not block the standings refresh
        print(f"Draft order and playoffs skipped: {e}")
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int)
    args = ap.parse_args()
    league, weeks, reg_weeks, order, teams = load_season(args.weeks)

    team_rows = []
    for t in order:
        team_rows.append({
            "rid": t["rid"], "handle": t["handle"], "name": t["team_name"], "place": t["place"],
            "w": t["w"], "l": t["l"], "t": t["t"], "pf": t["pf"], "pa": t["pa"],
            "maxPf": t["max_pf"], "pfEff": t["pf_eff"], "pfAvg": t["pf_avg"], "paAvg": t["pa_avg"], "diffAvg": t["diff_avg"],
            "pfRank": t["pf_rank"], "paRank": t["pa_rank"],
            "apW": t["ap_w"], "apL": t["ap_l"], "expW": t["exp_w"],
            "luck": t["luck"], "topHalf": t["top_half"],
            "games": {str(wk): {"pts": g["pts"], "maxPts": g["max_pts"], "opp": g["opp"], "oppPts": g["opp_pts"],
                                "result": g["result"], "rank": g["rank"], "oppRank": g["opp_rank"],
                                "luck": t["luck_events"].get(wk)}
                      for wk, g in t["games"].items()},
        })

    fp = load_fantasypros(weeks)
    owners = league_owners(teams)
    players = {}
    for pos in FP_POSITIONS:
        cols = fp[pos]["cols"]
        players[pos] = {
            "scoring": FP_SCORING_LABEL[FP_SCORING[pos]],
            "cols": [{"group": g, "name": n} for g, n in cols],
            "weekly": [[r["week"], r["team"], r["player"]] + [r["stats"].get(c) for c in cols]
                       for r in fp[pos]["rows"]],
            "season": sorted(({"player": t["player"], "team": t["team"], "g": t["g"],
                               "fpts": t["fpts"], "ppg": t["ppg"], "owner": t["owner"]}
                              for t in player_totals(fp, owners, pos).values()),
                             key=lambda t: -t["fpts"]),
        }

    draft, playoffs = playoff_blocks(team_rows, reg_weeks, len(weeks), league["settings"]["draft_rounds"],
                                     args.weeks or league["settings"]["last_scored_leg"])
    data = {
        "league": {"name": league["name"], "season": SEASON, "weeks": weeks,
                   "regWeeks": reg_weeks, "updated": datetime.now(timezone.utc).isoformat(timespec="minutes")},
        "teams": team_rows,
        "players": players,
        "draft": draft,
        "playoffs": playoffs,
    }
    # Leave the file alone when only the timestamp would change, so backup runs commit nothing.
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding="utf-8"))
        new = json.loads(json.dumps(data))
        old["league"].pop("updated", None)
        new["league"].pop("updated", None)
        if old == new:
            print(f"{OUT} already current (weeks {weeks[0]}-{weeks[-1]})")
            return
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB, weeks {weeks[0]}-{weeks[-1]})")


if __name__ == "__main__":
    main()
