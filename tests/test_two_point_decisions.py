"""Study 16, two-point decisions: the logic on small made-up tables, then consistency checks on the saved findings.

The logic tests build data with a known answer. The consistency checks hold whatever the result is; none asserts a conclusion."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nflan.wp import FEATURES
from projects.two_point_decisions import (KO_SECONDS, bench_boost, chi2_rates, fit_pat, gap_of, grade, late_try_values, pat_prob, point_value_check,
                                         stern_wp, true_sd, try_rows, try_values)

R = Path(__file__).resolve().parents[1] / "reports" / "16-two-point-decisions"


class _WP:
    """Stand-in win-probability model with a closed form: 50% when tied, 3 points of WP per point of margin."""
    def predict(self, s):
        return np.clip(0.5 + 0.03 * s["score_differential"].to_numpy(float), 0.01, 0.99)


def _state(margin, secs=600.0):
    s = {f: 0.0 for f in FEATURES}
    s.update(score_differential=float(margin), game_seconds_remaining=secs, half_seconds_remaining=secs, yardline_100=15.0, down=1.0,
             ydstogo=10.0, posteam_timeouts_remaining=3.0, defteam_timeouts_remaining=3.0, is_second_half=1.0)
    return pd.DataFrame([s])


def test_try_values_are_the_weighted_average_of_make_and_miss():
    s = _state(-2)
    out = try_values(_WP(), s, 0.5, 0.9, 70.0).iloc[0]
    w = lambda pts: 0.5 + 0.03 * (-2 + pts)               # the scoring team's WP after the try, from the closed form
    assert out.wp_kick == pytest.approx(0.9 * w(1) + 0.1 * w(0))
    assert out.wp_two == pytest.approx(0.5 * w(2) + 0.5 * w(0))
    assert out.two_boost == pytest.approx(100 * (out.wp_two - out.wp_kick))
    # with a straight-line model a two is worth it exactly when 2 * P(two) > P(kick): the break-even is half the kick rate
    assert out.breakeven_two == pytest.approx(0.45)


def test_recommendation_follows_the_sign_and_a_better_two_rate_helps():
    s = pd.concat([_state(m) for m in (-8, -2, 0, 5)], ignore_index=True)
    lo = try_values(_WP(), s, 0.40, 0.94, 70.0); hi = try_values(_WP(), s, 0.55, 0.94, 70.0)
    assert list(lo.rec == "two") == list(lo.two_boost > 0)
    assert (hi.two_boost > lo.two_boost).all()
    assert (lo.rec == "kick").all() and (hi.rec == "two").all()   # 2 x 0.40 < 0.94 < 2 x 0.55 on a straight line


def test_the_kickoff_clock_is_charged_after_the_try():
    class Clock:
        def predict(self, s):
            return np.full(len(s), s["game_seconds_remaining"].iloc[0] / 1000)
    v = try_values(Clock(), _state(0, 100.0), 0.5, 0.9, 70.0).iloc[0]
    assert v.wp_kick == pytest.approx(1 - (100 - KO_SECONDS) / 1000)


def test_gap_charges_only_the_call_that_missed():
    b = np.array([3.0, 3.0, -2.0, -2.0])
    assert gap_of(b, ["kick", "two", "kick", "two"]).tolist() == [3.0, 0.0, 0.0, 2.0]


def test_grade_charges_a_miss_only_when_it_survives_the_refits():
    boost = np.array([2.0, 2.0, 0.5, -3.0])
    choice = np.array(["kick", "kick", "kick", "two"])
    sure = np.tile([[2.0], [2.0], [0.5], [-3.0]], (1, 20)) + np.linspace(-0.3, 0.3, 20)
    shaky = sure.copy(); shaky[1] = np.linspace(-1, 4, 20)          # the second call flips sign in a fifth of the refits
    lost, ctwo, ckick = grade(boost, shaky, choice, line=1.0)
    assert lost.tolist() == [2.0, 0.0, 0.0, 3.0]                    # row 3 misses by less than the line
    assert ctwo.tolist() == [True, False, False, False] and ckick.tolist() == [False, False, False, True]


def test_try_rows_keeps_the_try_that_counted():
    p = pd.DataFrame({
        "game_id": ["g"] * 4, "play_id": [10, 11, 20, 30], "posteam": ["A", "A", "A", "B"],
        "posteam_score": [6, 6, 13, 6], "defteam_score": [0, 0, 7, 14],
        "extra_point_attempt": [1, 0, 1, 0], "two_point_attempt": [0, 1, 0, 1],
        "extra_point_result": ["good", None, "failed", None], "two_point_conv_result": [None, "success", None, "failure"]})
    t = try_rows(p)
    assert len(t) == 3                                              # play 10 was replayed by play 11 (same touchdown)
    assert t.choice.tolist() == ["two", "kick", "two"] and t.made.tolist() == [1, 0, 0]


def test_pat_model_recovers_a_falling_make_rate():
    rng = np.random.default_rng(0)
    d = rng.choice([25, 33, 38, 43, 48], 6000).astype(float)
    made = (rng.random(len(d)) < 1 / (1 + np.exp(-(9 - 0.2 * d)))).astype(int)
    t = pd.DataFrame({"choice": "kick", "kick_distance": d, "made": made, "roof": "outdoors"})
    m = fit_pat(t)
    assert pat_prob(m, [0], 25)[0] > pat_prob(m, [0], 33)[0] > pat_prob(m, [0], 48)[0]
    assert pat_prob(m, [0], 33)[0] == pytest.approx(1 / (1 + np.exp(-(9 - 0.2 * 33))), abs=0.03)


def test_rate_heterogeneity_checks():
    n = np.full(30, 40)
    assert chi2_rates(np.full(30, 20), n)[1] > 0.99 and true_sd(np.full(30, 20), n) == 0.0
    k = np.r_[np.full(15, 8), np.full(15, 32)]
    assert chi2_rates(k, n)[1] < 1e-6 and true_sd(k, n) == pytest.approx(0.3, abs=0.02)


def test_benchmark_is_smooth_early_and_decisive_late():
    assert stern_wp(0, 3600) == pytest.approx(0.5) and stern_wp(3, 1) == pytest.approx(1.0) and stern_wp(0, 1) == pytest.approx(0.5)
    assert stern_wp(1, 1) > 0.99 and stern_wp(-1, 1) < 0.01            # a tie is half a win; one point up at the gun is nearly a win
    early = bench_boost(np.arange(-14, 15), 3300, 0.48, 0.94)
    assert np.abs(early).max() < 0.5                                # early on no try call is worth half a point
    late = bench_boost(np.array([-2.0, -1.0]), 1, 0.48, 0.94)       # no time left: down 2, two ties and a kick loses; down 1, two wins and a kick ties
    assert late[0] == pytest.approx(100 * 0.48 * 0.5, abs=1.0) and late[1] == pytest.approx(100 * (0.48 - 0.94 * 0.5), abs=1.0)


def test_late_try_values_follow_the_win_table():
    # the team with the ball after the kickoff wins 50% when tied, 30% down 1, 20% down 2 or 3, 70% up 1, 80% up 2 or 3
    wr = {-3: 0.2, -2: 0.2, -1: 0.3, 0: 0.5, 1: 0.7, 2: 0.8, 3: 0.8}
    v = late_try_values(wr, 0.5, 0.9)
    assert v["up1"] == pytest.approx(100 * ((0.5 * 0.8 + 0.5 * 0.7) - (0.9 * 0.8 + 0.1 * 0.7)))
    assert v["down2"] == pytest.approx(100 * ((0.5 * 0.5 + 0.5 * 0.2) - (0.9 * 0.3 + 0.1 * 0.2)))


def test_point_value_check_recovers_a_known_value():
    rng = np.random.default_rng(5)
    n = 20000
    made = rng.random(n) < 0.5
    w = np.where(made, 0.6, 0.5)                                    # the model says a make is worth 10 points
    won = (rng.random(n) < np.where(made, 0.65, 0.5)).astype(int)   # reality says 15
    out = point_value_check(won, w, made)
    assert out["value_model"] == pytest.approx(0.10) and out["value_actual"] == pytest.approx(0.15, abs=0.02)
    lo, hi = out["overstatement"][1:]
    assert lo <= -0.05 + 0.02 and hi >= -0.05 - 0.02 and hi < 0     # model minus real is about -5 points, clear of zero


# ---------- consistency with the saved findings ----------
def _f():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("study 16 not built")
    return json.loads(p.read_text())


def _iv(v):
    return v[1] <= v[0] <= v[2]


def test_two_point_findings_are_consistent():
    f = _f()
    assert _iv(f["two_rate"]) and _iv(f["pat_rate"]) and 0 < f["two_rate"][0] < 1
    assert f["n_two"] <= f["two_n"] and f["n_tries"] > f["n_two"] > 0
    for e, v in f["two_by_era"].items():
        assert v[1] <= v[0] <= v[2] and v[3] > 0, e
    assert sum(v[3] for v in f["two_by_era"].values()) == f["two_n"]
    assert 0 <= f["two_era_chi2_p"] <= 1 and 0 <= f["two_by_team"]["chi2_p"] <= 1
    assert f["charged_calls"] == f["charged_kicked"] + f["charged_went"]
    assert f["hypothesis_kicking_costs_more"] == (f["share_lost_from_kicking"] > 0.5)
    b = f["bench"]
    assert f["hypothesis_testable"] == (b["confirmed_share"] >= 0.5)
    assert b["agreed_calls"] <= f["charged_calls"] and b["agreed_kicked"] + b["agreed_went"] == b["agreed_calls"]
    assert 0 <= b["confirmed_share"] <= 1 and 0 <= b["charged_bench_under_quarter_point"] <= 1
    assert b["confirmed_share"] + b["charged_bench_under_quarter_point"] <= 1 + 1e-9
    for m, v in f["late_steps"].items():
        assert v[2] <= v[1] <= v[3] and v[0] > 0, m
    for k, v in f["late_decisions"].items():
        assert v[2] <= v[3], k
    c = f["charged_by_line"]
    assert c["2.0"] <= c["1.0"] <= c["0.5"] and c["1.0"] == f["charged_calls"]
    for se, v in f["compliance"].items():
        if v["clear_two"]:
            assert v["went"][1] <= v["went"][0] <= v["went"][2], se
    h = f["holdout"]
    assert int(h["train"][-4:]) < int(h["test"][:4])
    for k in ("brier", "log_loss"):
        assert all(_iv(v) for v in h["pat"][k].values())
    assert all(_iv(v) for v in h["two"]["brier"].values()) and _iv(h["two"]["test_rate"])
    fl = h["flips"]
    assert _iv(fl["rates"]) and _iv(fl["rates_and_wp"]) and fl["counted_flipped"] <= fl["counted"] and fl["charged_both"] <= min(fl["charged_prod"], fl["charged_held"])


def test_two_point_card_and_costliest_calls_are_consistent():
    f = _f()
    for row in f["most_costly"] + f["least_costly"]:
        team, val, lo, hi, games = row
        assert lo <= val <= hi and games > 0, team
    assert all(_iv(f[k]) for k in ("card_split_half_r", "card_yoy_r"))
    lost = [c["wp_lost"] for c in f["costliest"]]
    assert lost == sorted(lost, reverse=True) and all(x >= f["charge_line"] for x in lost)
    for c in f["costliest"]:
        assert c["choice"] != c["rec"] and c["team"] in c["game"] and 1 <= c["qtr"] <= 4
    page = (R / "README.md").read_text()
    for c in f["costliest"][:3]:
        assert c["game"] in page
    assert f["holdout"]["train"] in page and f["holdout"]["test"] in page
