"""2026 Weekly Database: one row per team per game and one row per player per game, rebuilt every week.

Question: which weekly numbers a staff looks at on Monday actually carry over to the next month, and who leads
in the ones that do? The database holds the raw weekly rows so any of them can be queried; the page ranks
the 2026 teams on four views and tests each view's repeatability on 2022-25 first. Playoff odds (projects/playoff_odds.py)
play out the rest of the season from the same rows.

Charts (all from nflverse play-by-play, regular season, completed weeks only):
  1. explosive_plays.png     Explosive-play rate on offense vs explosive plays allowed on defense
  2. red_zone_td.png         Red-zone trips that end in a touchdown, offense (ranked bar)
  3. third_down_oe.png       Third-down conversions over expected per attempt, offense (ranked bar)
  4. recent_form.png         Net EPA per play: season to date vs the last four weeks
  5. what_repeats.png        Split-half repeatability of each weekly stat, team-seasons 2022-25
  6. playoff_odds.png        Playoff, division, bye and Super Bowl odds, every team
  7. odds_check.png          Playoff odds against what happened, every week of 2022-25

Tables written (reports/2026-weekly-database/):
  team_week.csv    one row per team per game, regular seasons 2022 to the current week
  player_week.csv  one row per player per game, current season: passing, rushing and receiving
  playoff_odds.csv one row per team per completed week (playoff rounds included), current season
  playoff_odds_backtest.csv  one row per team per week, 2022-25: the odds I would have had, and what happened

Data: nflverse play-by-play (CC-BY 4.0) and nflverse schedules.

Run:  python -m projects.weekly_db            (uses the cached 2026 file)
      python -m projects.weekly_db --refresh  (re-downloads the season in progress)
"""
from __future__ import annotations

import argparse
import json
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402

from nflan import data  # noqa: E402
from projects import in_season_snippets as S  # noqa: E402
from projects import playoff_odds as O  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "2026-weekly-database"
SEASON = 2026
PAST = [2022, 2023, 2024, 2025]
EXPLOSIVE_PASS, EXPLOSIVE_RUN = 20, 10      # yards: the common public cut-offs (a 20+ yard dropback, a 10+ yard run)
FORM_WEEKS = 4                               # "recent form" = the last four completed weeks
N_BOOT = 2000

COLS = ["season", "season_type", "week", "game_id", "home_team", "away_team", "home_score", "away_score",
        "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100", "epa", "success", "qb_dropback",
        "pass_attempt", "rush_attempt", "complete_pass", "sack", "interception", "fumble_lost", "yards_gained",
        "touchdown", "td_team", "first_down", "two_point_attempt", "fixed_drive", "fixed_drive_result", "wp",
        "half_seconds_remaining", "pass_oe", "qb_scramble", "cpoe", "air_yards",
        "passer_player_id", "passer_player_name", "rusher_player_id", "rusher_player_name",
        "receiver_player_id", "receiver_player_name", "passing_yards", "rushing_yards", "receiving_yards",
        "pass_touchdown", "rush_touchdown"]


# ---------------------------------------------------------------- the tables

def plays(p: pd.DataFrame) -> pd.DataFrame:
    """Runs and dropbacks with an EPA value; two-point tries and no-plays out."""
    sc = p[p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt != 1)].copy()
    sc["dropback"] = (sc.qb_dropback == 1).astype(int)
    sc["explosive"] = np.where(sc.dropback == 1, sc.yards_gained >= EXPLOSIVE_PASS,
                               sc.yards_gained >= EXPLOSIVE_RUN).astype(int)
    sc["turnover"] = ((sc.interception == 1) | (sc.fumble_lost == 1)).astype(int)
    sc["neutral_early"] = (sc.down.isin([1, 2]) & sc.wp.between(0.2, 0.8)
                           & (sc.half_seconds_remaining > 120)).astype(int)
    return sc


def third_down_model(past: pd.DataFrame):
    """Chance a third down converts (first down or touchdown) from yards to go alone, fit on earlier seasons.
    Logistic regression on log(yards to go) and a goal-to-go-style short-yardage flag (1 yard)."""
    t = third_downs(past)
    X = _third_X(t.ydstogo)
    return sm.Logit(t.conv.to_numpy(float), X).fit(disp=0)


def _third_X(ytg: pd.Series) -> np.ndarray:
    y = ytg.clip(1, 30).to_numpy(float)
    return np.column_stack([np.ones_like(y), np.log(y), (y == 1).astype(float)])


def third_downs(sc: pd.DataFrame) -> pd.DataFrame:
    t = sc[(sc.down == 3)].copy()
    t["conv"] = ((t.first_down == 1) | (t.td_team == t.posteam)).astype(int)
    return t


def red_zone_drives(sc: pd.DataFrame) -> pd.DataFrame:
    """One row per drive that ran a play inside the opponent's 20; td = the drive ended in an offensive touchdown."""
    rz = sc[sc.yardline_100 <= 20]
    d = rz.groupby(["season", "week", "game_id", "posteam", "fixed_drive"]).fixed_drive_result.first().reset_index()
    d["td"] = (d.fixed_drive_result == "Touchdown").astype(int)
    return d


def team_week(p: pd.DataFrame, model) -> pd.DataFrame:
    """One row per team per game: offense, defense (the opponent's offense) and the result."""
    sc = plays(p)
    key = ["season", "week", "game_id", "posteam"]
    g = sc.groupby(key)
    off = pd.DataFrame({
        "plays": g.size(),
        "epa": g.epa.sum(),
        "success": g.success.sum(),
        "dropbacks": g.dropback.sum(),
        "explosive": g.explosive.sum(),
        "explosive_pass": g.apply(lambda x: int(((x.dropback == 1) & (x.explosive == 1)).sum()), include_groups=False),
        "explosive_run": g.apply(lambda x: int(((x.dropback == 0) & (x.explosive == 1)).sum()), include_groups=False),
        "turnovers": g.turnover.sum(),
        "sacks": g.sack.sum(),
        "neutral_plays": g.neutral_early.sum(),
        "neutral_proe": sc[sc.neutral_early == 1].groupby(key).pass_oe.sum(),
    })
    t3 = third_downs(sc)
    t3["xconv"] = model.predict(_third_X(t3.ydstogo))
    g3 = t3.groupby(key)
    off["third_att"], off["third_conv"], off["third_xconv"] = g3.size(), g3.conv.sum(), g3.xconv.sum()
    rz = red_zone_drives(sc).groupby(key)
    off["rz_trips"], off["rz_td"] = rz.size(), rz.td.sum()
    off = off.fillna(0).reset_index().rename(columns={"posteam": "team"})
    for c in off.columns.drop(["season", "week", "game_id", "team", "epa", "third_xconv", "neutral_proe"]):
        off[c] = off[c].astype(int)

    games = p.drop_duplicates("game_id")[["game_id", "home_team", "away_team", "home_score", "away_score"]]
    side = pd.concat([games.assign(team=games.home_team, opp=games.away_team, home=1,
                                   points_for=games.home_score, points_against=games.away_score),
                      games.assign(team=games.away_team, opp=games.home_team, home=0,
                                   points_for=games.away_score, points_against=games.home_score)])
    side = side[["game_id", "team", "opp", "home", "points_for", "points_against"]]
    t = off.merge(side, on=["game_id", "team"])
    d = off.drop(columns=["season", "week"]).rename(columns={"team": "opp"})
    d = d.rename(columns={c: "def_" + c for c in d.columns if c not in ("game_id", "opp")})
    t = t.merge(d, on=["game_id", "opp"])
    first = ["season", "week", "game_id", "team", "opp", "home", "points_for", "points_against"]
    return t[first + [c for c in t.columns if c not in first]].sort_values(["season", "week", "team"]).reset_index(drop=True)


def player_week(p: pd.DataFrame) -> pd.DataFrame:
    """One row per player per game: passing, rushing and receiving lines."""
    sc = plays(p)
    k = ["season", "week", "game_id", "posteam"]
    pas = sc[sc.passer_player_id.notna() & (sc.dropback == 1)]
    gp = pas.groupby(k + ["passer_player_id", "passer_player_name"])
    qb = pd.DataFrame({"dropbacks": gp.size(), "pass_att": gp.pass_attempt.sum(), "completions": gp.complete_pass.sum(),
                       "pass_yards": gp.passing_yards.sum(), "pass_td": gp.pass_touchdown.sum(),
                       "interceptions": gp.interception.sum(), "sacks_taken": gp.sack.sum(),
                       "pass_epa": gp.epa.sum(), "cpoe": gp.cpoe.mean()}).reset_index()
    qb.columns = k + ["player_id", "player"] + list(qb.columns[len(k) + 2:])
    run = sc[sc.rusher_player_id.notna() & (sc.dropback == 0)]
    gr = run.groupby(k + ["rusher_player_id", "rusher_player_name"])
    rb = pd.DataFrame({"carries": gr.size(), "rush_yards": gr.rushing_yards.sum(), "rush_td": gr.rush_touchdown.sum(),
                       "rush_epa": gr.epa.sum(), "rush_success": gr.success.sum(),
                       "explosive_runs": gr.explosive.sum()}).reset_index()
    rb.columns = k + ["player_id", "player"] + list(rb.columns[len(k) + 2:])
    tg = sc[sc.receiver_player_id.notna() & (sc.pass_attempt == 1)]
    gt = tg.groupby(k + ["receiver_player_id", "receiver_player_name"])
    wr = pd.DataFrame({"targets": gt.size(), "receptions": gt.complete_pass.sum(), "rec_yards": gt.receiving_yards.sum(),
                       "rec_td": gt.pass_touchdown.sum(), "air_yards": gt.air_yards.sum(), "rec_epa": gt.epa.sum(),
                       "explosive_catches": gt.apply(lambda x: int(((x.complete_pass == 1) & (x.yards_gained >= EXPLOSIVE_PASS)).sum()),
                                                     include_groups=False)}).reset_index()
    wr.columns = k + ["player_id", "player"] + list(wr.columns[len(k) + 2:])
    on = k + ["player_id", "player"]
    out = qb.merge(rb, on=on, how="outer").merge(wr, on=on, how="outer").rename(columns={"posteam": "team"})
    num = out.columns.drop(["season", "week", "game_id", "team", "player_id", "player", "cpoe", "pass_epa", "rush_epa", "rec_epa", "air_yards"])
    out[num] = out[num].fillna(0).astype(int)
    for c in ("pass_epa", "rush_epa", "rec_epa", "air_yards"):
        out[c] = out[c].fillna(0.0).round(3)
    out["cpoe"] = out.cpoe.round(2)
    return out.sort_values(["week", "team", "player"]).reset_index(drop=True)


# ---------------------------------------------------------------- season views

def season_view(tw: pd.DataFrame, weeks: list[int] | None = None) -> pd.DataFrame:
    """Per team: rates over the given weeks (all weeks when None)."""
    x = tw if weeks is None else tw[tw.week.isin(weeks)]
    s = x.groupby("team").sum(numeric_only=True)
    v = pd.DataFrame(index=s.index)
    v["games"] = x.groupby("team").size()
    v["off_epa"] = s.epa / s.plays
    v["def_epa"] = s.def_epa / s.def_plays
    v["net_epa"] = v.off_epa - v.def_epa
    v["off_success"] = s.success / s.plays
    v["off_explosive"] = s.explosive / s.plays
    v["def_explosive"] = s.def_explosive / s.def_plays
    v["rz_trips"], v["rz_td"] = s.rz_trips, s.rz_td
    v["rz_td_rate"] = s.rz_td / s.rz_trips
    v["def_rz_td_rate"] = s.def_rz_td / s.def_rz_trips
    v["third_att"] = s.third_att
    v["third_rate"] = s.third_conv / s.third_att
    v["third_oe"] = (s.third_conv - s.third_xconv) / s.third_att
    v["def_third_oe"] = (s.def_third_conv - s.def_third_xconv) / s.def_third_att
    v["turnover_margin_pg"] = (s.def_turnovers - s.turnovers) / v.games
    v["neutral_proe"] = s.neutral_proe / s.neutral_plays
    v["point_diff_pg"] = (s.points_for - s.points_against) / v.games
    return v


STABILITY = [("off_epa", "Offense EPA per play"), ("def_epa", "Defense EPA per play allowed"),
             ("off_success", "Offense success rate"), ("off_explosive", "Offense explosive-play rate"),
             ("def_explosive", "Defense explosive-play rate allowed"), ("neutral_proe", "Early-down pass rate over expected"),
             ("third_oe", "Third downs over expected"), ("rz_td_rate", "Red-zone TD rate"),
             ("turnover_margin_pg", "Turnover margin per game")]


def split_half(tw: pd.DataFrame, rng) -> dict:
    """Odd weeks vs even weeks within each team-season, pooled over the seasons in tw; r with a 95% interval
    from resampling team-seasons."""
    out = {}
    halves = []
    for season, x in tw.groupby("season"):
        a = season_view(x, sorted(w for w in x.week.unique() if w % 2 == 1))
        b = season_view(x, sorted(w for w in x.week.unique() if w % 2 == 0))
        halves.append(a.add_suffix("_a").join(b.add_suffix("_b")).assign(season=season))
    h = pd.concat(halves)
    idx = np.arange(len(h))
    boots = [rng.choice(idx, len(idx)) for _ in range(N_BOOT)]
    for col, _ in STABILITY:
        xa, xb = h[f"{col}_a"].to_numpy(float), h[f"{col}_b"].to_numpy(float)
        r = float(np.corrcoef(xa, xb)[0, 1])
        bs = [np.corrcoef(xa[i], xb[i])[0, 1] for i in boots]
        out[col] = [round(r, 3), round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]
    return {"r": out, "team_seasons": int(len(h)), "labels": dict(STABILITY), "n_boot": N_BOOT}


def form_test(tw: pd.DataFrame, rng, cuts=range(6, 15)) -> dict:
    """Does the last four weeks predict the next four better than the season to date? For every past season and
    every cut week W, each team's net EPA per play over weeks 1..W and over W-3..W is compared with its net EPA
    per play over W+1..W+4. Pooled r for each, and the gap with a 95% interval from resampling team-seasons."""
    rows = []
    for season, x in tw.groupby("season"):
        for w in cuts:
            if w + FORM_WEEKS > x.week.max():
                continue
            full = season_view(x, list(range(1, w + 1))).net_epa
            last = season_view(x, list(range(w - FORM_WEEKS + 1, w + 1))).net_epa
            nxt = season_view(x, list(range(w + 1, w + FORM_WEEKS + 1))).net_epa
            rows.append(pd.DataFrame({"season": season, "cut": w, "full": full, "last": last, "next": nxt}).dropna())
    r = pd.concat(rows).reset_index().rename(columns={"index": "team"})
    r["ts"] = r.season.astype(str) + r.team
    groups = {k: v.index.to_numpy() for k, v in r.groupby("ts")}
    keys = list(groups)

    def corr(d):
        return np.corrcoef(d.full, d.next)[0, 1], np.corrcoef(d.last, d.next)[0, 1]

    rf, rl = corr(r)
    gaps = []
    for _ in range(N_BOOT):
        pick = rng.choice(len(keys), len(keys))
        d = r.loc[np.concatenate([groups[keys[i]] for i in pick])]
        a, b = corr(d)
        gaps.append(a - b)
    # The best blend of the two, fit on 2022-23 and tested on 2024-25
    tr, te = r[r.season.isin(PAST[:2])], r[r.season.isin(PAST[2:])]
    ws = np.linspace(0, 1, 21)
    fit_r = [np.corrcoef(w * tr["last"] + (1 - w) * tr.full, tr["next"])[0, 1] for w in ws]
    w_best = float(ws[int(np.argmax(fit_r))])
    test_blend = float(np.corrcoef(w_best * te["last"] + (1 - w_best) * te.full, te["next"])[0, 1])
    return {"r_season_to_date": round(float(rf), 3), "r_last4": round(float(rl), 3),
            "gap": [round(float(rf - rl), 3), round(float(np.percentile(gaps, 2.5)), 3), round(float(np.percentile(gaps, 97.5)), 3)],
            "pairs": int(len(r)), "team_seasons": len(keys), "cuts": [min(cuts), max(cuts)],
            "blend_weight_last4": w_best, "test_r_blend": round(test_blend, 3),
            "test_r_season_to_date": round(float(np.corrcoef(te.full, te["next"])[0, 1]), 3),
            "test_r_last4": round(float(np.corrcoef(te["last"], te["next"])[0, 1]), 3)}


# ---------------------------------------------------------------- charts

@contextmanager
def _plates():
    """Draw with the snippets look but number and write the plates here."""
    keep_out, keep_doc = S.OUT, S.__doc__
    S.OUT, S.__doc__ = OUT, __doc__
    try:
        yield
    finally:
        S.OUT, S.__doc__ = keep_out, keep_doc


def _sub(weeks, extra):
    return f"{SEASON} season, weeks {min(weeks)}-{max(weeks)}. {extra}"


def chart_explosive(v, weeks, tc):
    fig, ax = S.canvas()
    S.team_dots(ax, v, "off_explosive", "def_explosive", tc)
    S.pad(ax)
    ax.invert_yaxis()
    S.mean_lines(ax, v.off_explosive.mean(), v.def_explosive.mean())
    S.corner(ax, "Hits big plays, gives few up", "tr")
    S.corner(ax, "Few big plays, gives them up", "bl")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=1))
    ax.set_xlabel("Offense: share of plays that are explosive", fontsize=12, fontweight="bold")
    ax.set_ylabel("Defense: explosive plays allowed (better is up)", fontsize=12, fontweight="bold")
    S.header_footer(fig, "Explosive Plays",
                    _sub(weeks, f"Explosive = a dropback gaining {EXPLOSIVE_PASS}+ yards or a run gaining {EXPLOSIVE_RUN}+"))
    S.save(fig, "explosive_plays.png")


def chart_red_zone(v, weeks, tc, lg):
    rows = v.sort_values(["rz_td_rate", "rz_trips"], ascending=[False, False]).reset_index().rename(columns={"index": "team"})
    rows["rz_pct"] = 100 * rows.rz_td_rate
    S.ranked_bars(rows, "rz_pct", "team", "team", tc, lambda x: f"{x:.0f}%",
                  "Red-zone trips ending in a touchdown (%)", "Red-Zone Touchdown Rate",
                  _sub(weeks, "A trip = a drive with a snap inside the opponent's 20"), "red_zone_td.png",
                  ref=100 * lg, ref_label=f"League {100 * lg:.0f}%",
                  right=lambda r: f"{int(r.rz_td)}/{int(r.rz_trips)}", right_head="TD/trips")


def chart_third(v, weeks, tc):
    rows = v.sort_values("third_oe", ascending=False).reset_index().rename(columns={"index": "team"})
    rows["third_oe_100"] = 100 * rows.third_oe
    S.ranked_bars(rows, "third_oe_100", "team", "team", tc, lambda x: f"{x:+.1f}",
                  "Third-down conversions over expected, per 100 attempts", "Third Downs Over Expected",
                  _sub(weeks, "Expected from yards to go, fit on 2022-25 third downs"), "third_down_oe.png",
                  diverging=True, right=lambda r: f"{100 * r.third_rate:.0f}% of {int(r.third_att)}", right_head="Conv.")


def chart_form(v, last, weeks, tc):
    t = pd.DataFrame({"season": v.net_epa, "last4": last.net_epa}).dropna()
    fig, ax = S.canvas()
    S.team_dots(ax, t, "season", "last4", tc)
    S.pad(ax)
    lo = min(ax.get_xlim()[0], ax.get_ylim()[0])
    hi = max(ax.get_xlim()[1], ax.get_ylim()[1])
    ax.plot([lo, hi], [lo, hi], color=S.ACCENT, ls=(0, (2, 3)), lw=1.0, zorder=2)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    S.corner(ax, "Playing better lately", "tl")
    S.corner(ax, "Playing worse lately", "br")
    ax.set_xlabel("Net EPA per play, season to date", fontsize=12, fontweight="bold")
    ax.set_ylabel(f"Net EPA per play, last {FORM_WEEKS} weeks", fontsize=12, fontweight="bold")
    S.header_footer(fig, "Recent Form vs. Season",
                    _sub(weeks, f"Net = offense EPA per play minus defense EPA per play allowed | Dashed line = no change"))
    S.save(fig, "recent_form.png")


def chart_repeat(sh):
    labs = [lab for _, lab in STABILITY]
    vals = [sh["r"][c] for c, _ in STABILITY]
    order = np.argsort([x[0] for x in vals])
    fig, ax = S.canvas((10, 8.2))
    ax.set_position([0.36, 0.15, 0.58, 0.65])
    for yi, i in enumerate(order):
        r, a, b = vals[i]
        ax.plot([a, b], [yi, yi], color=S.SOFT, lw=2.4, zorder=3, solid_capstyle="round")
        ax.scatter([r], [yi], s=90, color=S.ACCENT if a > 0.3 else S.INK, zorder=4)
        ax.text(b + 0.02, yi, f"{r:.2f}", va="center", fontsize=10, fontweight="bold", color=S.INK)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([labs[i] for i in order], fontsize=10.5)
    ax.axvline(0, color=S.INK, lw=1)
    ax.set_xlim(-0.35, 1.05)
    ax.set_xlabel("Split-half r: odd weeks vs even weeks of the same team-season", fontsize=12, fontweight="bold")
    S.header_footer(fig, "Which Weekly Stats Repeat",
                    f"Regular seasons {PAST[0]}-{PAST[-1]}, {sh['team_seasons']} team-seasons. Bars = 95% intervals; orange = interval above 0.30")
    S.save(fig, "what_repeats.png")


def odds_text(p):
    """Odds in words a simulation can support: never 0% or 100%."""
    return "<1%" if p < 0.01 else ">99%" if p > 0.99 else f"{100 * p:.0f}%"


def odds_state(week, last):
    return f"through Week {week}" if week <= last else "after the " + ["wild card round", "divisional round", "conference championships", "Super Bowl"][week - last - 1]


def chart_odds(o, f, tc):
    """Both conferences, every team: a bar for the live question (making the playoffs; the Super Bowl once the field is
    set) and the other odds as text."""
    set_ = f["week"] >= f["last_week"]
    col, name = ("super_bowl", "win the Super Bowl") if set_ else ("playoff", "make the playoffs")
    now = o[o.week == f["week"]]
    fig = plt.figure(figsize=(12, 9.2), dpi=200, facecolor=S.PAPER)
    S.canvas_style()
    heads = [("division_title", "Division"), ("bye", "Bye"), ("super_bowl", "Super Bowl")]
    for k, c in enumerate(["AFC", "NFC"]):
        d = now[now.conference == c].sort_values([col, "super_bowl", "expected_wins"], ascending=False).reset_index(drop=True)
        ax = fig.add_axes([0.14 + 0.45 * k, 0.09, 0.155, 0.685])
        ax.set_facecolor(S.PAPER)
        y = np.arange(len(d))[::-1]
        for yi, r in zip(y, d.itertuples()):
            v = getattr(r, col)
            ax.barh(yi, 1, color=S.GRID, height=0.62, zorder=1)
            ax.barh(yi, v, color=tc.loc[r.team, "team_color"], edgecolor=tc.loc[r.team, "team_color2"], lw=1.2 if v > 0.005 else 0, height=0.62, zorder=2)
            rec = f"{r.wins}-{r.losses}" + (f"-{r.ties}" if r.ties else "")
            ax.text(-0.36, yi, r.team, ha="right", va="center", fontsize=10.5, fontweight="bold")
            ax.text(-0.05, yi, rec, ha="right", va="center", fontsize=9.5, color=S.MUTED)
            ax.text(1.29, yi, odds_text(v), ha="right", va="center", fontsize=10, fontweight="bold")
            for j, (h, _) in enumerate(x for x in heads if x[0] != col):
                ax.text(1.62 + 0.33 * j, yi, odds_text(getattr(r, h)), ha="right", va="center", fontsize=9.5)
        for j, (_, lab) in enumerate(x for x in heads if x[0] != col):
            ax.text(1.62 + 0.33 * j, len(d) - 0.25, lab.replace(" ", "\n"), ha="right", va="bottom", fontsize=8.8, color=S.MUTED, linespacing=1.0)
        ax.text(0, len(d) - 0.25, name[0].upper() + name[1:], ha="left", va="bottom", fontsize=8.8, color=S.MUTED)
        ax.text(-0.52, len(d) + 0.55, c, ha="left", va="bottom", fontsize=13, fontweight="bold", family=S.DISPLAY)
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.6, len(d) - 0.4)
        ax.axis("off")
    S.header_footer(fig, "Playoff Odds", f"{SEASON} season, {odds_state(f['week'], f['last_week'])}. {f['sims']:,} simulated finishes from my EPA ratings and the NFL's tiebreakers")
    S.save(fig, "playoff_odds.png")


def chart_odds_check(chk):
    cal = pd.DataFrame(chk["calibration"])
    fig, ax = S.canvas()
    ax.set_position([0.10, 0.135, 0.84, 0.665])
    ax.plot([0, 1], [0, 1], color=S.ACCENT, ls=(0, (2, 3)), lw=1.2, zorder=2)
    ax.scatter(cal.forecast, cal.happened, s=60 + 1.1 * cal.n, color=S.LOT, edgecolor=S.PLATE, lw=1.2, zorder=4)
    for r in cal.itertuples():
        ax.annotate(f"{r.n}", (r.forecast, r.happened), xytext=(0, -9 - np.sqrt(60 + 1.1 * r.n) / 2), textcoords="offset points", ha="center", va="center", fontsize=9, color=S.MUTED)
    for a in (ax.xaxis, ax.yaxis):
        a.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlim(-0.06, 1.06)
    ax.set_ylim(-0.1, 1.08)
    S.corner(ax, "Happened more often than I said", "tl")
    S.corner(ax, "Happened less often", "br")
    ax.set_xlabel("Playoff odds I would have given", fontsize=12, fontweight="bold")
    ax.set_ylabel("Share that made the playoffs", fontsize=12, fontweight="bold")
    S.header_footer(fig, "Do the Odds Hold Up?", f"Regular seasons {chk['seasons'][0]}-{chk['seasons'][1]}, after Weeks {chk['weeks'][0]}-{chk['weeks'][1]}, grouped by tenths. Numbers = team-weeks; dashed line = perfect")
    S.save(fig, "odds_check.png")


# ---------------------------------------------------------------- build

def load(refresh: bool = False):
    past = pd.concat([pd.read_parquet(data.pbp_path(s), columns=COLS) for s in PAST])
    past = past[past.season_type == "REG"]
    cur = pd.read_parquet(data.pbp_path(SEASON, refresh=refresh), columns=COLS)
    cur = cur[cur.season_type == "REG"]
    weeks = S.completed_weeks(cur)
    cur = S.one_name_per_player(cur[cur.week.isin(weeks)])
    return past, cur, weeks


def _recs(df, cols, n=5):
    return df[cols].head(n).round(4).reset_index().rename(columns={"index": "team"}).to_dict("records")


def main(refresh: bool = False):
    past, cur, weeks = load(refresh)
    rng = np.random.default_rng(2026)
    model = third_down_model(plays(past))
    tw_past = team_week(past, model)
    tw = team_week(cur, model)
    pw = player_week(cur)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.concat([tw_past, tw]).round(4).to_csv(OUT / "team_week.csv", index=False)
    pw.to_csv(OUT / "player_week.csv", index=False)

    v = season_view(tw)
    last_weeks = weeks[-FORM_WEEKS:]
    last = season_view(tw, last_weeks)
    sh = split_half(tw_past, rng)
    ft = form_test(tw_past, rng)
    odds, bt, od = O.build(tw_past, tw, O.schedule(), O.league())      # the schedule was re-downloaded by completed_weeks
    odds.round(4).to_csv(OUT / "playoff_odds.csv", index=False)
    bt.round(4).to_csv(OUT / "playoff_odds_backtest.csv", index=False)
    lg_rz = float(tw.rz_td.sum() / tw.rz_trips.sum())
    tc = S.team_colors()
    with _plates():
        chart_explosive(v, weeks, tc)
        chart_red_zone(v, weeks, tc, lg_rz)
        chart_third(v, weeks, tc)
        chart_form(v, last, weeks, tc)
        chart_repeat(sh)
        chart_odds(odds, od, tc)
        chart_odds_check(od["check"])

    form = pd.DataFrame({"season": v.net_epa, "last4": last.net_epa})
    form["change"] = form.last4 - form.season
    form = form.sort_values("change", ascending=False)
    pl = pw.groupby(["player_id", "player"]).agg(team=("team", "last"), explosive_catches=("explosive_catches", "sum"),
                                                 explosive_runs=("explosive_runs", "sum"), targets=("targets", "sum"),
                                                 carries=("carries", "sum")).reset_index()
    pl["explosive"] = pl.explosive_catches + pl.explosive_runs
    pl = pl.sort_values(["explosive", "player"], ascending=[False, True])
    coef = model.params
    f = {"season": SEASON, "weeks": [int(min(weeks)), int(max(weeks))], "last_weeks": [int(min(last_weeks)), int(max(last_weeks))],
         "built": date.today().isoformat(), "plays": int(tw.plays.sum()),
         "rows": {"team_week": int(len(tw_past) + len(tw)), "team_week_current": int(len(tw)), "player_week": int(len(pw)), "playoff_odds": int(len(odds)), "playoff_odds_backtest": int(len(bt)),
                  "seasons": [PAST[0], SEASON]},
         "explosive": {"cutoffs": [EXPLOSIVE_PASS, EXPLOSIVE_RUN], "league_off": round(float(tw.explosive.sum() / tw.plays.sum()), 4),
                       "top5_off": _recs(v.sort_values("off_explosive", ascending=False), ["off_explosive"]),
                       "top5_def": _recs(v.sort_values("def_explosive"), ["def_explosive"]),
                       "corr_with_off_epa": round(float(np.corrcoef(v.off_explosive, v.off_epa)[0, 1]), 3)},
         "red_zone": {"league": round(lg_rz, 4), "trips": int(tw.rz_trips.sum()),
                      "top5": _recs(v.sort_values(["rz_td_rate", "rz_trips"], ascending=False), ["rz_td_rate", "rz_td", "rz_trips"]),
                      "bottom3": _recs(v.sort_values(["rz_td_rate", "rz_trips"], ascending=[True, False]), ["rz_td_rate", "rz_td", "rz_trips"], 3)},
         "third_down": {"league_rate": round(float(tw.third_conv.sum() / tw.third_att.sum()), 4),
                        "model_third_downs": int(len(third_downs(plays(past)))),
                        "model_coef": [round(float(c), 4) for c in coef],
                        "expected_by_ytg": {str(y): round(float(model.predict(_third_X(pd.Series([y])))[0]), 3) for y in (1, 3, 5, 10)},
                        "top5": _recs(v.sort_values("third_oe", ascending=False), ["third_oe", "third_rate", "third_att"]),
                        "bottom3": _recs(v.sort_values("third_oe"), ["third_oe", "third_rate", "third_att"], 3)},
         "form": {"hottest": _recs(form, ["season", "last4", "change"], 3),
                  "coldest": _recs(form.iloc[::-1], ["season", "last4", "change"], 3),
                  "corr_season_last4": round(float(np.corrcoef(form.season, form.last4)[0, 1]), 3)},
         "form_test": ft,
         "repeatability": sh,
         "playoff_odds": od,
         "explosive_players": pl.head(5)[["player", "team", "explosive", "explosive_catches", "explosive_runs"]].to_dict("records")}
    (OUT / "findings.json").write_text(json.dumps(f, indent=1, default=float))
    print(json.dumps(f, indent=1, default=float)[:4000])
    return f


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    main(ap.parse_args().refresh)
