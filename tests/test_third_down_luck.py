"""Study 15 (Third downs and the red zone): logic tests on made-up data with a known answer, plus consistency checks on
the saved findings. None of the logic tests reads a published number."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects.third_down_luck import (brier, calibration_slope, calibration_table, center, eb_posterior, k_from_r, log_loss,
                                      random_split, reliability, split_half, third_features, trait_label, unit_values,
                                      year_to_year)

R = Path(__file__).resolve().parents[1] / "reports" / "15-third-down-luck"


def _sim(k_true=200.0, teams=64, seasons=(2010, 2011, 2012, 2013), games=16, att=13, seed=0, persist=1.0):
    """Teams with a true over-expected rate (spread tau) and binomial-like trial noise sized so that k = k_true.
    Returns game rows (unit key, num = conversions over expected, den = attempts) and per-unit season and franchise."""
    rng = np.random.default_rng(seed)
    sigma2 = 0.24                                    # per-attempt variance of a ~40% event
    tau = np.sqrt(sigma2 / k_true)
    base = rng.normal(0, tau, teams)
    rows, units = [], []
    for s in seasons:
        talent = persist * base + np.sqrt(1 - persist ** 2) * rng.normal(0, tau, teams)
        base = talent
        for t in range(teams):
            u = len(units); units.append((s, f"T{t}"))
            for g in range(games):
                rows.append((u, s, g + 1, rng.normal(talent[t] * att, np.sqrt(sigma2 * att)), float(att)))
    df = pd.DataFrame(rows, columns=["u", "season", "week", "num", "den"])
    us = pd.DataFrame(units, columns=["season", "team"])
    return df, us


def test_regression_constant_and_posterior_follow_each_other():
    for r, n in [(0.2, 100), (0.5, 300), (0.33, 106)]:
        k = k_from_r(r, n)
        assert reliability(n, k) == pytest.approx(r)
        assert reliability(k, k) == pytest.approx(0.5)
    assert k_from_r(0.0, 100) == float("inf") and reliability(50, float("inf")) == 0.0
    mean, sd = eb_posterior(np.array([0.10, -0.10]), np.array([200, 200]), 200.0, 0.03 ** 2)
    assert mean == pytest.approx([0.05, -0.05])                     # half signal at n = k
    assert sd == pytest.approx([0.03 * np.sqrt(0.5)] * 2)
    m0, sd0 = eb_posterior(0.08, 0, 200.0, 0.03 ** 2)
    assert m0 == 0 and sd0 == pytest.approx(0.03)                   # no data: the prior


def test_split_half_recovers_a_known_regression_constant():
    df, us = _sim(k_true=150.0, teams=300, seasons=(2010, 2011), seed=1)
    rng = np.random.default_rng(2)
    out = split_half(df.u.to_numpy(), df.num.to_numpy(), df.den.to_numpy(), us.season.to_numpy(), us.team.to_numpy(), rng,
                     n_splits=20, n_boot_splits=4, b=60)
    n_h = 8 * 13
    assert out["n_half"] == pytest.approx(n_h)
    assert out["r"] == pytest.approx(n_h / (n_h + 150), abs=0.06)
    assert out["ci"][0] < out["r"] < out["ci"][1]
    assert out["tau2"] == pytest.approx(0.24 / 150, rel=0.35)


def test_split_half_of_pure_noise_is_near_zero():
    df, us = _sim(k_true=1e9, seed=3)
    out = split_half(df.u.to_numpy(), df.num.to_numpy(), df.den.to_numpy(), us.season.to_numpy(), us.team.to_numpy(),
                     np.random.default_rng(4), n_splits=20, n_boot_splits=4, b=60)
    assert abs(out["r"]) < 0.1 and out["ci"][0] < 0 < out["ci"][1]


def test_random_split_keeps_games_whole_and_balanced():
    key = np.array([0, 0, 0, 0, 0, 1, 1, 1])
    for seed in range(20):
        m = random_split(key, np.random.default_rng(seed))
        assert len(m) == len(key)
        assert list(np.bincount(key[m], minlength=2)) == [2, 1]


def test_unit_values_and_season_centring():
    v, d = unit_values(np.array([0, 0, 1]), np.array([1.0, 3.0, 2.0]), np.array([2.0, 2.0, 4.0]), np.array([True, True, True]), 3)
    assert v[0] == pytest.approx(1.0) and v[1] == pytest.approx(0.5) and np.isnan(v[2]) and list(d) == [4, 4, 0]
    c = center(np.array([1.0, 3.0, 10.0, 20.0]), np.array([1, 1, 2, 2]))
    assert list(c) == [-1.0, 1.0, -5.0, 5.0]


def test_year_to_year_follows_persistence():
    rng = np.random.default_rng(5)
    rows = []
    talent = rng.normal(size=40)
    for s in range(2010, 2016):
        talent = 0.8 * talent + 0.6 * rng.normal(size=40)
        rows += [(s, f"T{i}", talent[i] + rng.normal(0, 0.2)) for i in range(40)]
    out = year_to_year(pd.DataFrame(rows, columns=["season", "team", "x"]), "x", rng, b=100)
    assert out["r"] > 0.6 and out["pairs"] == 40 * 5 and out["ci"][0] < out["r"] < out["ci"][1]


def test_scoring_helpers_know_a_calibrated_model_from_a_bad_one():
    rng = np.random.default_rng(6)
    p = rng.uniform(0.1, 0.8, 20000)
    y = (rng.uniform(size=p.size) < p).astype(int)
    assert brier(y, p) < brier(y, np.full(p.size, y.mean())) < brier(y, 1 - p)
    assert log_loss(y, p) < log_loss(y, np.full(p.size, y.mean()))
    a, b = calibration_slope(y, p)
    assert a == pytest.approx(0, abs=0.08) and b == pytest.approx(1, abs=0.08)
    tab = calibration_table(y, p)
    assert len(tab) == 10 and (tab.obs - tab.pred).abs().max() < 0.03 and tab.n.sum() == p.size
    _, b_over = calibration_slope(y, np.clip(0.5 + 1.8 * (p - 0.5), 0.01, 0.99))   # overconfident: slope below 1
    assert b_over < 0.8


def test_third_down_features_use_only_pre_snap_information():
    t = pd.DataFrame({"ydstogo": [1, 10, 30], "yardline_100": [3, 50, 95], "goal_to_go": [1, 0, 0], "score_differential": [0, -30, 7],
                      "qtr": [4, 2, 5], "half_seconds_remaining": [60, 900, 30], "pass_rate": [0.55, 0.60, 0.50]})
    X = third_features(t); Xy = third_features(t, full=False)
    assert X.shape == (3, 18) and Xy.shape == (3, 6)
    assert np.allclose(X[:, :6], Xy)                                 # the baseline is the first block of the full model
    assert X[2, 1] == pytest.approx(np.log(25))                       # yards to go capped at 25
    assert X[1, 10] == pytest.approx(-24 / 7)                         # score margin capped at 24


def test_trait_labels():
    assert trait_label(0.7, 0.1, 0.1) == "mostly skill"
    assert trait_label(0.5, 0.1, 0.1) == "about half skill"
    assert trait_label(0.27, 0.1, 0.1) == "mostly luck"
    assert trait_label(0.1, 0.01, 0.01) == "almost all luck"
    assert trait_label(0.5, -0.01, 0.2) == "no measurable skill"


# ---------- consistency of the saved findings (shapes, not conclusions) ----------
def _load():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("15-third-down-luck not built")
    return json.loads(p.read_text())


def test_stability_findings_are_internally_consistent():
    f = _load()
    for name, s in f["stability"].items():
        for r, ci in [("split_half_r", "split_half_ci"), ("yoy_r", "yoy_ci")]:
            assert s[ci][0] <= s[r] <= s[ci][1], name
        if s["k"] is not None:
            assert s["split_half_r"] == pytest.approx(s["n_half"] / (s["n_half"] + s["k"]), abs=0.003), name
            assert s["k_games"] == pytest.approx(s["k"] / s["per_game"], rel=0.01), name
            assert s["rel_17"] == pytest.approx(17 * s["per_game"] / (17 * s["per_game"] + s["k"]), abs=0.002), name
    assert f["third_label"] == trait_label(f["stability"]["third_oe"]["rel_17"], f["stability"]["third_oe"]["split_half_ci"][0], f["stability"]["third_oe"]["yoy_ci"][0])
    assert f["rz_label"] == trait_label(f["stability"]["rz_oe"]["rel_17"], f["stability"]["rz_oe"]["split_half_ci"][0], f["stability"]["rz_oe"]["yoy_ci"][0])


def test_model_and_forecast_findings_are_internally_consistent():
    f = _load()
    m = f["third_model"]
    assert m["brier_full_minus_ytg"][0] == pytest.approx(m["brier_full"] - m["brier_ytg"], abs=2e-5)
    assert m["brier_skill_vs_const"] == pytest.approx(1 - m["brier_full"] / m["brier_const"], abs=2e-4)
    for v in (m["brier_full_minus_ytg"], m["brier_full_minus_const"]):
        assert v[1] <= v[0] <= v[2]
    for name, e in f["eb_forecast"].items():
        assert e["shrunk_minus_raw"][0] == pytest.approx(e["mse_shrunk"] - e["mse_raw"], abs=2e-6), name
        assert e["shrunk_minus_zero"][0] == pytest.approx(e["mse_shrunk"] - e["mse_zero"], abs=2e-6), name
    for blk in ("third_next_vs_offense", "rz_next_vs_offense", "epa2", "win2", "win2_from_wins"):
        for c, v in f["predict"][blk]["coef"].items():
            assert v[1] <= v[0] <= v[2], (blk, c)


def test_current_season_table_is_internally_consistent():
    f = _load()
    cu = f["current"]
    assert cu["teams"] == 32
    names = [r["team"] for r in cu["fall_back"]]
    assert names == sorted(names)                                   # described alphabetically, not ranked
    for r in cu["fall_back"] + cu["bounce_up"]:
        assert r["third_reg_ci"][0] <= r["third_reg"] <= r["third_reg_ci"][1]
        assert r["pts_pg_reg_ci"][0] <= r["pts_pg_reg"] <= r["pts_pg_reg_ci"][1]
        assert abs(r["third_reg"]) <= abs(r["third_oe"]) + 1e-9 and abs(r["rz_reg"]) <= abs(r["rz_oe"]) + 1e-9   # regression shrinks
        assert r["fallback_pts_pg"] == pytest.approx(r["pts_pg_obs"] - r["pts_pg_reg"], abs=0.02)
        assert r["games"] + r["games_left"] == 17
    for r in cu["fall_back"]:
        assert r["pts_pg_obs_ci"][0] > 0 or cu["rule"].startswith("the five")
