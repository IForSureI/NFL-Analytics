"""Study 17 (short yardage): the sneak definition and the math on made-up plays, then consistency of the saved findings."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects.short_yardage import (adjusted_rates, breakeven, classify, converted, deepest_go, ep_breakeven, go_spots, fp_bucket,
                                    perm_test, short_yardage, team_adjusted)

R = Path(__file__).resolve().parents[1] / "reports" / "17-short-yardage"


def _plays():
    """One row per case the definition has to get right."""
    rows = [
        # rusher, play_type, scramble, shotgun, location, gap, togo, expected
        ("QB1", "run", 0, 0, "middle", None, 1, "sneak"),       # the plain sneak
        ("QB1", "run", 0, 0, "left", "guard", 1, "sneak"),      # a sneak charted through the guard
        ("QB1", "run", 0, 1, "middle", None, 1, "qb_run"),      # from shotgun: not a sneak
        ("QB1", "run", 0, 0, "right", "end", 1, "qb_run"),      # a keeper outside
        ("QB1", "run", 0, 0, "middle", None, 3, "qb_run"),      # 3 yards to go: not short yardage
        ("QB1", "run", 1, 0, "middle", None, 1, "pass"),        # a scramble: a pass was called
        ("RB1", "run", 0, 0, "middle", None, 1, "run"),         # a handoff up the middle
        ("QB1", "pass", 0, 1, None, None, 2, "pass"),
    ]
    d = pd.DataFrame(rows, columns=["rusher_player_id", "play_type", "qb_scramble", "shotgun", "run_location", "run_gap", "ydstogo", "want"])
    return d


def test_sneak_definition_on_made_up_plays():
    d = _plays()
    got = classify(d, {"QB1"})
    assert list(got) == list(d.want)


def test_conversion_rule_counts_offensive_touchdowns_only():
    d = pd.DataFrame({"yards_gained": [1, 0, 2, 0, 3], "ydstogo": [1, 1, 2, 1, 4], "touchdown": [0, 0, 0, 1, 1],
                      "td_team": [None, None, None, "DEF", "OFF"], "posteam": ["OFF"] * 5})
    assert list(converted(d)) == [1, 0, 1, 0, 1]


def test_field_position_buckets():
    assert list(fp_bucket([1, 2, 3, 10, 11, 50, 51, 99])) == ["goal line (1-2)", "goal line (1-2)", "3-10", "3-10", "11-50", "11-50", "own half (51-99)", "own half (51-99)"]


def test_short_yardage_filter():
    d = _plays().drop(columns="want")
    d = d.assign(down=[3, 4, 3, 3, 3, 4, 2, 3], yardline_100=50, yards_gained=1, touchdown=0, td_team=None, posteam="OFF",
                 qb_kneel=0, qb_spike=0)
    sy = short_yardage(d, {"QB1"})
    assert len(sy) == 6                                       # the 2nd down and the 3-yards-to-go play are out
    assert set(sy.kind) == {"sneak", "qb_run", "pass"}


def test_breakeven_and_deepest_go():
    assert breakeven(0.7, 0.4, 0.55) == pytest.approx(0.5)
    assert breakeven(0.5, 0.4, 0.6) == 1.0                    # the kick beats even a sure conversion
    assert breakeven(0.7, 0.4, 0.3) == 0.0                    # a failure beats the kick
    y = np.array([10, 30, 60, 80]); ps = np.array([0.4, 0.5, 0.7, 1.0])
    assert deepest_go(y, ps, 0.6) == 30
    assert deepest_go(y, ps, 0.75) == 60
    assert deepest_go(y, ps, 0.3) is None
    assert go_spots([0.5, 0.9, 0.6], 0.7) == 2                  # the no-go spot in the middle is not hidden


def test_ep_breakeven_by_hand():
    ep1 = pd.Series(6 - 0.07 * np.arange(1, 100), index=range(1, 100))      # EP falls 0.07 a yard
    E = lambda yl: 6 - 0.07 * yl
    y, extra, opp_start, ko = 60, 2, 80, 70
    conv, fail, punt = E(y - 1 - extra), -E(100 - y), -E(opp_start)
    want = (punt - fail) / (conv - fail)
    got = ep_breakeven(ep1, [y], extra, [opp_start], [0.0], ko)[0]
    assert got == pytest.approx(want)
    assert 0 < got < 1


def test_permutation_test_finds_a_real_gap_and_not_a_fake_one():
    rng = np.random.default_rng(1)
    n = 400
    team = np.r_[np.ones(100, bool), np.zeros(n - 100, bool)]
    strata = np.repeat(["a", "b"], n // 2)
    same = rng.random(n) < 0.8
    _, p_same = perm_test(same, team, strata, n=400)
    diff = np.where(team, rng.random(n) < 0.98, rng.random(n) < 0.6)
    _, p_diff = perm_test(diff, team, strata, n=400)
    assert p_same > 0.05 and p_diff < 0.01


def test_standardized_rates_recover_a_known_edge():
    rng = np.random.default_rng(3)
    n = 6000
    d = pd.DataFrame({"kind": rng.choice(["sneak", "run", "pass", "qb_run"], n, p=[0.2, 0.4, 0.3, 0.1]),
                      "dist": rng.choice([1, 2], n), "fp": rng.choice(["goal line (1-2)", "11-50"], n),
                      "season": rng.choice([2020, 2021], n), "is4": rng.integers(0, 2, n), "posteam_spread": rng.normal(0, 3, n),
                      "posteam": rng.choice(["PHI", "BUF", "DAL"], n), "game_id": rng.integers(0, 600, n)})
    base = {"sneak": 0.85, "qb_run": 0.7, "run": 0.65, "pass": 0.55}
    d["conv"] = (rng.random(n) < d.kind.map(base)).astype(int)
    r = adjusted_rates(d)
    for k, v in base.items():
        assert r[k] == pytest.approx(v, abs=0.04), k
    s = d[d.kind == "sneak"]
    assert abs(team_adjusted(s)) < 0.06                       # no team effect was built in


# ---------------------------------------------------------------------------------------------------------------------
def _f():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("17-short-yardage not built")
    return json.loads(p.read_text())


def _iv(v):
    return len(v) == 3 and v[1] <= v[0] <= v[2]


def test_short_yardage_findings_are_consistent():
    f = _f()
    assert sum(f["n_by_kind"].values()) == f["n_plays"]
    assert f["definition_check"]["sneaks"] == f["n_by_kind"]["sneak"] == f["definition_check"]["middle"] + f["definition_check"]["guard_gap"]
    for k, v in f["adjusted"].items():
        assert _iv(v) and 0 < v[0] < 1, k
    for k in ("sneak_minus_run", "sneak_minus_pass", "sneak_minus_qb_run"):
        assert _iv(f[k]), k
    assert f["sneak_minus_run"][0] == pytest.approx(f["adjusted"]["sneak"][0] - f["adjusted"]["run"][0], abs=2e-4)
    for k, (rate, lo, hi, n) in f["raw"].items():
        assert 0 <= lo <= rate <= hi <= 1 and n > 0, k
    assert f["raw"]["sneak_1"][3] + f["raw"]["sneak_2"][3] == f["n_by_kind"]["sneak"]
    for r in f["robustness"]:
        assert r["lo"] <= r["edge"] <= r["hi"], r["version"]
    for era in ("all", "push_era"):
        e = f["eagles"][era]
        assert e["phi_ci"][0] <= e["phi_rate"] <= e["phi_ci"][1] and _iv(e["diff_adjusted"]) and 0 < e["perm_p"] <= 1
        assert e["phi_rate"] == pytest.approx(e["phi_conv"] / e["phi_n"], abs=1e-4)
    assert f["eagles"]["all"]["phi_n"] >= f["eagles"]["push_era"]["phi_n"]
    assert f["teams_push_era"]["phi_n"] == f["eagles"]["push_era"]["phi_n"]
    assert _iv(f["stability"]["yoy_r"]) and -1 <= f["stability"]["split_half_r"] <= 1
    us = f["usage"]
    assert sum(v["phi_sneaks"] for k, v in us.items() if int(k) >= f["push_from"]) == f["eagles"]["push_era"]["phi_n"]


def test_short_yardage_value_arithmetic():
    f = _f()
    vb = f["value_basis"]
    for name, v in f["value"].items():
        per_game = v["edge"] * vb["phi_mean_wp_swing"] * vb["phi_sneaks_per_game"]
        assert v["wins_per_season"] == pytest.approx(17 * per_game, abs=0.003), name
        assert v["wins_per_season_ci"][0] <= v["wins_per_season"] <= v["wins_per_season_ci"][1], name
    assert f["value"]["league_sneak_vs_run"]["edge"] == f["sneak_minus_run"][0]
    assert 0 < f["swing"]["ep_3rd"] < f["swing"]["ep_4th"]   # failing on 4th down hands the ball over


def test_short_yardage_go_line_and_rule_status():
    f = _f()
    g = f["go_line"]
    for d in (g["breakeven_wp_at"], g["breakeven_ep_at"]):
        assert all(0 <= v <= 1 for v in d.values())
    order = lambda d: [d[k] if d[k] is not None else -1 for k in ("run", "league_sneak", "phi_sneak")]
    for d in (g["deepest_go_wp"], g["deepest_go_ep"]):          # a higher conversion chance never pulls the line closer
        if g["p_run_1"] <= g["p_league_sneak_1"] <= g["p_phi_sneak_1"]:
            assert order(d) == sorted(order(d))
    assert 0 <= g["own_half_spots_wp_never_go"] <= g["own_half_spots"] == 49
    fc = f["fourth_calls"]
    assert 0 <= fc["go_share_model"] <= 1 and 0 <= fc["went_phi_push_era"] <= 1
    rs = f["rule_status"]
    assert rs["vote_2025_for"] + rs["vote_2025_against"] == 32 and rs["vote_2025_for"] < rs["votes_needed"]
    assert rs["checked"] and all(len(s) == 3 and s[2].startswith("https://") for s in rs["sources"])
