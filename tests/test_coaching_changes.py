"""Study 20 (coaching changes): the change rules and the matched comparison on a made-up league, then the saved findings."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects import coaching_changes as C

R = Path(__file__).resolve().parents[1] / "reports" / "20-coaching-changes"


def _games(rows):
    """rows: (season, week, home, away, home score, away score, home coach, away coach)."""
    g = pd.DataFrame(rows, columns=["season", "week", "home_team", "away_team", "home_score", "away_score", "home_coach", "away_coach"])
    return g.assign(home_qb_id="h", away_qb_id="a")


def test_the_opening_day_coach_decides_a_change():
    t = C.team_seasons(C.team_games(_games([
        (2003, 1, "AAA", "BBB", 20, 10, "Old", "Same"), (2003, 2, "BBB", "AAA", 13, 13, "Same", "Interim"),
        (2004, 1, "AAA", "BBB", 0, 7, "New", "Same"), (2005, 1, "AAA", "BBB", 3, 7, "New", "Same")])).assign()).assign(epa=0.0)
    a = t[(t.team == "AAA") & (t.season == 2003)].iloc[0]
    assert a.coach == "Old" and a.wins == 1.5 and a.ties == 1 and C.record(a.wins, a.games, a.ties) == "1-0-1"
    d = C.pairs(t).set_index(["team", "season"])
    assert d.loc[("AAA", 2003), "change"] == 1 and d.loc[("AAA", 2003), "coach_next"] == "New"     # the interim is not the hire
    assert d.loc[("AAA", 2004), "change"] == 0 and d.loc[("BBB", 2003), "change"] == 0
    assert d.loc[("AAA", 2003), "w17_2"] == 0 and np.isnan(d.loc[("AAA", 2004), "w17_2"])          # results come from the right year


def test_unplayed_games_are_not_results():
    t = C.team_seasons(C.team_games(_games([(2026, 1, "AAA", "BBB", 20, 10, "X", "Y"), (2026, 2, "AAA", "BBB", np.nan, np.nan, "X", "Y")])))
    assert list(t.games) == [1, 1] and C.record(6.5, 15, 1) == "6-8-1" and C.record(4, 17, 0) == "4-13"


def test_labels_experience_exit_and_suspension():
    t = pd.DataFrame({"team": ["NYJ"] * 2 + ["KC"] * 2 + ["NO"] * 3, "season": [2005, 2006, 2005, 2006, 2011, 2012, 2013],
                      "coach": ["Herm Edwards", "Eric Mangini", "Dick Vermeil", "Herm Edwards", "Sean Payton", "Aaron Kromer", "Sean Payton"], "qb": "q",
                      "w17": 5.0, "pd": 0.0, "epa": 0.0})
    d = C.label_hires(C.pairs(t), t).set_index(["team", "hire_season"])
    assert d.loc[("KC", 2006), "retread"] and not d.loc[("NYJ", 2006), "retread"]
    assert d.loc[("NYJ", 2006), "exit"] == "left for Kansas City" and d.loc[("NYJ", 2006), "fired"] == 0
    assert d.loc[("NYJ", 2006), "side"] == "defense"
    assert ("NO", 2012) not in d.index and ("NO", 2013) not in d.index


def _league(effect=0.0, seed=3, n=4000):
    """Made-up teams with a fixed true level. Results are level plus luck, and bad results get coaches fired, so changed teams
    bounce back with no help from anyone. `effect` is what a new coach really adds."""
    rng = np.random.default_rng(seed)
    level = rng.normal(0, 4, n)
    pd0, pd1 = level + rng.normal(0, 4, n), level + rng.normal(0, 4, n)
    w = lambda p: 8.5 + 0.45 * p  # noqa: E731
    w0 = w(pd0) + rng.normal(0, 1.3, n)
    ch = (rng.random(n) < np.clip(0.55 - 0.06 * w0, 0.02, 0.9)).astype(int)
    return pd.DataFrame({"team": rng.integers(0, 32, n).astype(str), "season": rng.integers(2002, 2026, n), "w17": w0, "pd": pd0, "epa": pd0 / 50 + rng.normal(0, 0.02, n),
                         "change": ch, "w17_1": w(pd1) + rng.normal(0, 1.3, n) + effect * ch})


@pytest.mark.parametrize("effect", [0.0, 1.0])
def test_the_match_sees_through_the_bounce(effect):
    d = _league(effect)
    hit, keep = d[d.change == 1], d[d.change == 0]
    assert (hit.w17_1 - hit.w17).mean() > 1.0                     # the raw gain is there even with no effect at all
    boot = C.Boot(d.team, n=300)
    for pt, draws in (boot.matched(hit, keep, "w17_1"), C.regression(d, "w17_1", boot)):
        lo, hi = np.percentile(draws, [2.5, 97.5])
        assert pt == pytest.approx(effect, abs=0.25) and lo < effect < hi


def test_fast_bootstrap_equals_the_plain_one():
    d = _league(n=400)
    d.loc[d.index[::9], "w17_1"] = np.nan                          # seasons that have not happened yet
    hit, keep = d[d.change == 1], d[d.change == 0]
    boot = C.Boot(d.team, n=12)
    M, H, K = C.neighbours(hit, keep), boot.rows(hit.team), boot.rows(keep.team)
    for adjust in (True, False):
        want = [C.matched(hit, keep, "w17_1", M, h, k, adjust=adjust) for h, k in zip(H, K)]
        assert C.matched_draws(hit, keep, "w17_1", M, H, K, adjust=adjust) == pytest.approx(want)
    assert C.matched(hit, keep, "w17_1") == pytest.approx(np.nanmean(C.matched(hit, keep, "w17_1", each=True)))


def test_firing_model_reads_the_weight_on_luck():
    rng = np.random.default_rng(4)
    n = 6000
    d = pd.DataFrame({"team": rng.integers(0, 32, n).astype(str), "p17": rng.uniform(4, 13, n), "luck17": rng.normal(0, 1.4, n)})
    d["fired"] = (rng.random(n) < 0.8 - 0.05 * d.p17 - 0.025 * d.luck17).astype(int)
    b, _ = C.firing_model(d, C.Boot(d.team, n=5))
    assert b[0] == pytest.approx(-0.05, abs=0.01) and b[1] == pytest.approx(-0.025, abs=0.012)


# ---------------------------------------------------------------------------------------------------------------------
def _f():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("20-coaching-changes not built")
    return json.loads(p.read_text())


def _iv(v):
    return len(v) == 3 and v[1] <= v[0] <= v[2]


def test_findings_match_the_hire_file():
    f, h = _f(), pd.read_csv(R / "hires.csv")
    assert len(h) == f["changes"] and not h.duplicated(["hire_season", "team"]).any()
    assert h.w17_1.notna().sum() == f["changes_scored"] and (h.exit == "fired").sum() == f["firings"]["n"]
    assert len(h) - f["firings"]["n"] == f["firings"]["left_by_choice"] == sum(1 for k in C.LEFT)      # every coded exit is a real change
    assert h.over_match_1.mean() == pytest.approx(f["effect"]["w17"]["1"][0], abs=0.01)
    s = h[h.w17_1.notna()]
    assert f["splits"]["second-chance coach"]["n"] == s.been_head_coach.sum() and f["splits"]["defensive background"]["n"] == (s.background == "defense").sum()
    assert (s.w17_1 - s.w17).mean() == pytest.approx(f["raw_change_year1"]["w17"][0], abs=0.02)


def test_background_lists_name_real_hires():
    _f()
    hired = set(pd.read_csv(R / "hires.csv").new_coach)
    assert (C.DEFENSE | C.SPECIAL | C.HEAD_COACH_BEFORE_1999) <= hired and not C.DEFENSE & C.SPECIAL


def test_intervals_and_versions():
    f = _f()
    for block in (f["effect"], f["regression"]):
        assert all(_iv(v) for c in block.values() for v in c.values())
    assert all(_iv(r["effect"]) for r in f["robustness"]) and f["robustness"][0]["effect"] == f["effect"]["w17"]["1"]
    assert all(_iv(v) for v in f["split_gaps"].values())
    for a, b in (("first-time coach", "second-chance coach"), ("new quarterback too", "same quarterback")):
        assert f["splits"][a]["n"] + f["splits"][b]["n"] == f["changes_scored"]
    assert len(f["class_now"]) == f["changes"] - f["changes_scored"]
