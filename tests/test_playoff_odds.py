"""Playoff odds (projects/playoff_odds.py): the NFL tiebreakers on made-up standings, the simulator on made-up seasons,
then consistency checks on the saved build. None asserts who is good."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects import playoff_odds as O

OUT = Path(__file__).resolve().parents[1] / "reports" / "2026-weekly-database"
# Teams 0-3 are division A1, 4-7 A2, 8-11 A3, 12-15 A4; 16-19 stand in for the other conference.
CONF = np.array(["A"] * 16 + ["B"] * 4)
DIV = np.array(["A1"] * 4 + ["A2"] * 4 + ["A3"] * 4 + ["A4"] * 4 + ["B1"] * 4)


def table(games):
    """games: (home, away, home score, away score)."""
    h, a, hs, as_ = zip(*games)
    return O.Standings(h, a, np.array([hs], np.float32), np.array([as_], np.float32), CONF, DIV, np.random.default_rng(0))


def first(st, teams, kind):
    m = np.zeros((1, len(CONF)), bool)
    m[0, teams] = True
    return int(st.first(m, kind)[0])


def test_division_two_clubs_head_to_head_comes_before_division_record():
    # 0 beat 1; 1 has the better division record otherwise
    st = table([(0, 1, 20, 10), (1, 2, 20, 10), (1, 3, 20, 10), (2, 0, 20, 10), (0, 16, 20, 10)])
    assert st.pct[0, 0] == pytest.approx(st.pct[0, 1])
    assert first(st, [0, 1], "division") == 0


def test_division_record_breaks_a_split():
    st = table([(0, 1, 20, 10), (1, 0, 20, 10), (0, 2, 20, 10), (1, 2, 10, 20), (0, 16, 10, 20), (1, 16, 20, 10)])
    assert first(st, [0, 1], "division") == 0


def test_common_games_come_before_conference_record_in_a_division():
    # split series, same division record; against the common opponent 4 club 0 won, while 1 has the better conference record
    st = table([(0, 1, 20, 10), (1, 0, 20, 10), (0, 4, 20, 10), (1, 4, 10, 20), (0, 5, 10, 20), (0, 6, 10, 20), (1, 8, 20, 10), (1, 9, 20, 10)])
    assert st.conf_pct[0, 1] > st.conf_pct[0, 0]
    assert first(st, [0, 1], "division") == 0


def test_three_clubs_restart_from_head_to_head_when_one_drops():
    # 0 beat 1, 1 beat 2, 2 beat 0, so head to head is level. Division
    # record (games with 3) drops 2 only; 0 and 1 start over and 0 has the head-to-head win, though 1 has the better
    # conference record, the next step on the list had there been no restart.
    st = table([(0, 1, 20, 10), (1, 2, 20, 10), (2, 0, 20, 10), (0, 3, 20, 10), (1, 3, 20, 10), (2, 3, 10, 20),
                (0, 4, 10, 20), (1, 4, 20, 10)])
    assert st.div_pct[0, 0] == st.div_pct[0, 1] > st.div_pct[0, 2] and st.conf_pct[0, 1] > st.conf_pct[0, 0]
    assert first(st, [0, 1, 2], "division") == 0


def test_wild_card_sweep_needs_games_against_every_club():
    # 0 beat 4 and 8: a sweep, so 0 goes first even with the worst conference record
    base = [(0, 4, 20, 10), (0, 8, 20, 10), (0, 1, 10, 20), (0, 2, 10, 20), (4, 5, 20, 10), (8, 9, 20, 10)]
    assert first(table(base), [0, 4, 8], "wild card") == 0
    # 0 beat 4 only and never met 8: no sweep, so conference record decides
    st = table([(0, 4, 20, 10), (0, 1, 10, 20), (4, 5, 20, 10), (4, 6, 20, 10), (8, 9, 20, 10)])
    assert first(st, [0, 4, 8], "wild card") == 8


def test_wild_card_common_games_need_four():
    # 0 and 4 never met and have equal conference records; three common opponents are too few to use
    three = [(0, 8, 20, 10), (0, 9, 20, 10), (0, 10, 10, 20), (4, 8, 20, 10), (4, 9, 10, 20), (4, 10, 20, 10)]
    st = table(three)
    m = np.zeros((1, len(CONF)), np.float32)
    m[0, [0, 4]] = 1
    assert np.isnan(st._common(np.array([0]), m, st.w, 4)).all()
    st = table(three + [(0, 16, 20, 10), (4, 16, 10, 20)])
    v = st._common(np.array([0]), m, st.w, 4)[0]
    assert v[0] == pytest.approx(0.75) and v[4] == pytest.approx(0.5)


def test_strength_of_victory_counts_only_beaten_clubs():
    st = table([(0, 1, 20, 10), (0, 2, 10, 20), (1, 3, 20, 10), (1, 3, 20, 10)])
    assert st.sov[0, 0] == pytest.approx(2 / 3)                # beat only club 1, which is 2-1
    assert st.sos[0, 0] == pytest.approx((2 + 1) / (3 + 1))    # met 1 (2-1) and 2 (1-0)


def test_points_ranking_shares_ranks_and_ties_count_half():
    st = table([(0, 4, 20, 20), (1, 5, 30, 10)])
    assert st.pct[0, 0] == 0.5 and st.beat[0].sum() == 1
    r = st._rank(st.pf, True)[0]
    assert r[1] == 1 and r[0] == r[4] == 2 and r[5] == 4


def _made_up_season(seed=0, weeks=17):
    """32 clubs in the real shape: two conferences, eight divisions of four; every club plays every week."""
    rng = np.random.default_rng(seed)
    t = [f"T{i:02d}" for i in range(32)]
    lg = pd.DataFrame({"team_conf": ["AFC" if i < 16 else "NFC" for i in range(32)], "team_division": [f"{'AFC' if i < 16 else 'NFC'} {i // 4 % 4}" for i in range(32)]}, index=t)
    rows = []
    for w in range(1, weeks + 1):
        p = rng.permutation(32)
        for k in range(16):
            h, a = t[p[2 * k]], t[p[2 * k + 1]]
            rows.append((2030, "REG", w, h, a, float(rng.integers(0, 40)), float(rng.integers(0, 40)), "Home", np.nan))
    return pd.DataFrame(rows, columns=["season", "game_type", "week", "home_team", "away_team", "home_score", "away_score", "location", "spread_line"]), lg


FIT = {"points_per_unit": 60.0, "home_field": 2.0, "game_noise": 12.0, "total": 45.0, "shrink": [{"true_var": 0.004, "k": 5}]}


def _rating(lg, best=None, open_var=0.001):
    r = pd.DataFrame({"rating": 0.0, "open_var": open_var}, index=lg.index)
    if best:
        r.loc[best, "rating"] = 0.5
    return r


def test_simulated_odds_add_up_and_favor_the_better_team():
    s, lg = _made_up_season()
    o = O.simulate(s, 2030, 6, _rating(lg, "T05"), FIT, lg, 500, np.random.default_rng(1)).set_index("team")
    assert o.playoff.sum() == pytest.approx(14) and o.division_title.sum() == pytest.approx(8)
    assert o.bye.sum() == pytest.approx(2) and o.super_bowl.sum() == pytest.approx(1)
    assert o.groupby("division").division_title.sum().to_numpy() == pytest.approx(np.ones(8))
    assert (o.bye <= o.division_title + 1e-9).all() and (o.division_title <= o.playoff + 1e-9).all() and (o.super_bowl <= o.playoff + 1e-9).all()
    assert o.super_bowl.idxmax() == "T05" and o.super_bowl["T05"] > 0.4      # 30 points better than everyone
    assert (o.wins + o.losses + o.ties == 6).all()                            # only the first six weeks count as played


def test_later_results_are_not_used():
    s, lg = _made_up_season()
    late = s.copy()
    late.loc[late.week > 6, ["home_score", "away_score"]] = [99.0, 0.0]
    a, b = (O.simulate(x, 2030, 6, _rating(lg), FIT, lg, 200, np.random.default_rng(1)) for x in (s, late))
    pd.testing.assert_frame_equal(a, b)


def test_finished_season_is_certain_and_playoff_results_stick():
    s, lg = _made_up_season()
    o = O.simulate(s, 2030, 17, _rating(lg), FIT, lg, 300, np.random.default_rng(1)).set_index("team")
    assert set(o.division_title.unique()) == {0.0, 1.0}
    seeds = O.real_seeds(s.assign(game_type="REG"), 2030, lg, np.random.default_rng(0))
    assert {t for v in seeds.values() for t in v} == set(o.index[o.playoff == 1])
    a = seeds["AFC"]
    wc = pd.DataFrame([(2030, "WC", 18, a[1], a[6], 3.0, 40.0, "Home", np.nan)], columns=s.columns)      # the 7 seed wins at the 2
    x = O.simulate(pd.concat([s, wc]), 2030, 17, _rating(lg), FIT, lg, 300, np.random.default_rng(1), post_rounds=1).set_index("team")
    assert x.super_bowl[a[1]] == 0 and x.super_bowl[a[6]] > 0 and x.week.iloc[0] == 18


def test_bracket_gives_the_top_seed_its_rest_and_reseeds():
    # Every favorite by seed wins: the 1 seed must meet the 4 (lowest left), then the 2, never the 7
    seeds = {"A": np.tile(np.arange(7), (50, 1)), "B": np.tile(np.arange(7, 14), (50, 1))}
    strength = np.tile(np.r_[np.arange(7, 0, -1), np.arange(7, 0, -1) - 0.5] * 1000.0, (50, 1))
    w = O.bracket(seeds, strength, 2.0, 1.0, np.zeros((14, 14)), np.random.default_rng(0))
    assert (w == 0).all()
    known = np.zeros((14, 14))
    known[3, 0] = 1                                                             # the 4 seed beats the 1: only a reseeded bracket pairs them in round two
    assert (O.bracket(seeds, strength, 2.0, 1.0, known, np.random.default_rng(0)) != 0).all()


def test_scores_are_whole_nonnegative_and_rarely_level():
    h, a = O._scores(np.zeros((2000, 20)), 13.0, 45.0, np.random.default_rng(0))
    assert (h >= 0).all() and (a >= 0).all() and (h == np.rint(h)).all() and (a == np.rint(a)).all()
    assert 0.0005 < (h == a).mean() < 0.008
    assert abs((h - a).mean()) < 0.3 and (h - a).std() == pytest.approx(13, abs=0.4)


def test_shrinkage_pulls_short_seasons_harder():
    rows = [dict(season=2030, week=w, team=t, epa=e * 60, plays=60, def_epa=0.0, def_plays=60) for w in (1, 2, 3) for t, e in (("A", 0.1), ("B", -0.1))]
    tw = pd.DataFrame(rows)
    s = [{"k": 5.0, "true_var": 0.004}, {"k": 30.0, "true_var": 0.001}]
    one, three = O.rating(tw[tw.week == 1], "epa", s).droplevel(0), O.rating(tw, "epa", s).droplevel(0)
    assert one.rating["A"] == pytest.approx(0.1 / 6) and three.rating["A"] == pytest.approx(0.1 * 3 / 8)
    assert one.open_var["A"] > three.open_var["A"]


# ---------------------------------------------------------------- the saved build

def test_saved_odds_agree_with_findings():
    p = OUT / "playoff_odds.csv"
    if not p.exists():
        pytest.skip("playoff odds not built")
    f = json.loads((OUT / "findings.json").read_text())
    od, o, b = f["playoff_odds"], pd.read_csv(p), pd.read_csv(OUT / "playoff_odds_backtest.csv")
    assert len(o) == f["rows"]["playoff_odds"] and len(b) == f["rows"]["playoff_odds_backtest"] == od["check"]["team_weeks"]
    assert o.week.max() == od["week"] >= f["weeks"][1]
    for x in (o, b):
        g = x.groupby(["season", "week"])[["playoff", "division_title", "bye", "super_bowl"]].sum()
        assert np.allclose(g.to_numpy(), [14, 8, 2, 1], atol=0.01)
    y = b.groupby(["season", "week"])[["y_playoff", "y_division", "y_bye", "y_super_bowl"]].sum()
    assert (y.to_numpy() == [14, 8, 2, 1]).all()
    for m, c in O.COLS.items():
        s = od["check"]["brier"][m]
        assert ((b[c] - b[f"y_{m}"]) ** 2).mean() == pytest.approx(s["model"], abs=2e-4)
        assert s["vs_record"][1] <= s["vs_record"][0] <= s["vs_record"][2]
    assert sum(x["n"] for x in od["check"]["calibration"]) == len(b)
    tb = od["tiebreakers"]
    assert tb["matched"] == tb["n"], f"my tiebreakers miss the real playoff field in {tb['missed']}"
    now = o[o.week == od["week"]].set_index("team")
    for t in od["teams"]:
        assert now.playoff[t["team"]] == pytest.approx(t["playoff"], abs=1e-3)
    tw = pd.read_csv(OUT / "team_week.csv")
    tw = tw[tw.season == f["season"]]
    assert tw.groupby("team").apply(lambda x: int((x.points_for > x.points_against).sum()), include_groups=False).to_dict() == now.wins.to_dict()
    for name in ("playoff_odds.png", "odds_check.png"):
        assert (OUT / name).exists()
