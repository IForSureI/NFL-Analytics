"""Study 14 (Explosive Plays): logic tests on made-up data with a known answer, plus consistency checks on the saved
findings. None of the logic tests reads a published number."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects.explosive_plays import (boot_groups, cov_shares, flag_explosive, next_season_pairs, oos_compare, paired_yoy_diff,
                                      pratt, season_table, side_game_sums)

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports" / "14-explosive-plays"


def test_explosive_flag_follows_the_cut_offs():
    db = [0, 0, 1, 1, 1, 0, 1]
    yd = [9, 10, 19, 20, 15, np.nan, -7]
    assert list(flag_explosive(db, yd)) == [False, True, False, True, False, False, False]   # a 15-yard scramble is a dropback under 20
    assert list(flag_explosive(db, yd, run_cut=12, pass_cut=15)) == [False, False, True, True, True, False, False]
    assert list(flag_explosive(db, yd, any_cut=15)) == [False, False, True, True, True, False, False]


def _plays():
    """Two teams, one game each way in one season. A has two explosive plays, B one."""
    rows = [  # season, week, game, posteam, defteam, epa, dropback, yards
        (2020, 1, "g1", "A", "B", 3.0, 1, 25), (2020, 1, "g1", "A", "B", -0.5, 0, 2), (2020, 1, "g1", "A", "B", 2.0, 0, 12),
        (2020, 1, "g1", "A", "B", -1.0, 1, 0), (2020, 1, "g1", "B", "A", 0.2, 0, 4), (2020, 1, "g1", "B", "A", 2.5, 1, 30),
        (2020, 2, "g2", "B", "A", -0.3, 1, 5), (2020, 2, "g2", "A", "B", 0.4, 1, 8),
    ]
    p = pd.DataFrame(rows, columns=["season", "week", "game_id", "posteam", "defteam", "epa", "dropback", "yards_gained"])
    p["expl"] = flag_explosive(p.dropback, p.yards_gained)
    res = pd.DataFrame({"season": 2020, "game_id": ["g1", "g1", "g2", "g2"], "team": ["A", "B", "A", "B"], "margin": [7, -7, -3, 3]})
    return p, res


def test_the_two_epa_parts_add_up_and_defense_mirrors_offense():
    p, res = _plays()
    t = season_table(side_game_sums(p, "off"), side_game_sums(p, "def"), res).set_index("team")
    a = t.loc["A"]
    assert a.off_plays == 5 and a.off_expl_rate == pytest.approx(2 / 5)
    assert a.off_epa == pytest.approx((3 - 0.5 + 2 - 1 + 0.4) / 5)
    assert a.off_comp_expl + a.off_comp_non == pytest.approx(a.off_epa)
    assert a.off_non_epa == pytest.approx((-0.5 - 1 + 0.4) / 3)
    assert a.def_expl_rate == pytest.approx(t.loc["B"].off_expl_rate)       # A's defense faced B's offense
    assert a.net_comp_expl + a.net_comp_non == pytest.approx(a.net_epa)
    assert a.margin == pytest.approx(2.0) and a.games == 2
    assert a.net_expl_pg == pytest.approx((2 - 1) / 2)


def test_variance_and_pratt_shares_add_up():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, 1, 500), rng.normal(0, 2, 500)
    s = cov_shares(a + b, [a, b])
    assert sum(s) == pytest.approx(1.0)
    assert s[1] == pytest.approx(0.8, abs=0.06)                               # the part with 4x the variance carries about 80%
    y = 1.5 * a + 0.5 * b + rng.normal(0, 1, 500)
    parts, r2 = pratt(np.column_stack([a, b]), y)
    X = np.column_stack([np.ones(500), a, b]); beta = np.linalg.lstsq(X, y, rcond=None)[0]
    assert r2 == pytest.approx(1 - np.var(y - X @ beta) / np.var(y))
    assert sum(parts) == pytest.approx(r2)


def _teams(persist, n_teams=64, seasons=range(2010, 2020), seed=0):
    rng = np.random.default_rng(seed)
    true = rng.normal(0, 1, n_teams)
    rows = []
    for s in seasons:
        true = persist * true + np.sqrt(1 - persist ** 2) * rng.normal(0, 1, n_teams)
        for i in range(n_teams):
            rows.append((s, f"T{i}", true[i] + rng.normal(0, 0.3), rng.normal(0, 1)))
    return pd.DataFrame(rows, columns=["season", "team", "skill", "noise"])


def test_a_planted_repeatable_rate_is_found_and_a_random_one_is_not():
    t = _teams(0.8)
    pr = next_season_pairs(t, ["skill", "noise"])
    assert len(pr) == 64 * 9
    d = paired_yoy_diff(pr.skill, pr.skill_next, pr.noise, pr.noise_next, pr.team, b=200)
    assert d[1] > 0.4                                                        # the repeatable rate beats noise, clearly
    assert d[1] <= d[0] <= d[2]
    r_noise = boot_groups(lambda i: np.corrcoef(pr.noise.to_numpy()[i], pr.noise_next.to_numpy()[i])[0, 1], len(pr), pr.team, b=200)
    assert r_noise[1] < 0 < r_noise[2]


def test_out_of_sample_gain_credits_signal_and_not_noise():
    rng = np.random.default_rng(3)
    n = 400
    df = pd.DataFrame({"team": [f"T{i % 40}" for i in range(n)], "season": np.repeat(range(10), 40),
                       "x1": rng.normal(size=n), "x2": rng.normal(size=n), "z": rng.normal(size=n)})
    df["y"] = df.x1 + 0.8 * df.x2 + rng.normal(0, 0.5, n)
    tr, te = df[df.season < 6], df[df.season >= 6]
    good = oos_compare(tr, te, "y", ["x1"], ["x1", "x2"], b=200)
    bad = oos_compare(tr, te, "y", ["x1"], ["x1", "z"], b=200)
    assert good["delta"][1] > 0.1
    assert bad["delta"][0] < 0.02 and bad["delta"][1] < 0
    assert good["delta"][0] == pytest.approx(good["r2_full"] - good["r2_base"], abs=1e-3)


# ---------- consistency of the saved findings (shapes, not conclusions) ----------
def _load():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("14-explosive-plays not built")
    return json.loads(p.read_text())


def _ok(v):
    return v[1] <= v[0] <= v[2]


def test_stability_findings_are_internally_consistent():
    f = _load()
    assert len(f["stability"]) == 12
    for name, r in f["stability"].items():
        assert -1 <= r["split_half_ci"][0] <= r["split_half_ci"][1] <= 1, name
        assert r["yoy_ci"][0] <= r["yoy_r"] <= r["yoy_ci"][1], name
        if r["k"] is not None:
            assert r["split_half_r"] == pytest.approx(r["half_sample"] / (r["half_sample"] + r["k"]), abs=0.003), name
            assert r["k_games"] == pytest.approx(r["k"] / r["per_game"], rel=0.01, abs=0.06), name
    rp = f["repeat"]
    for k in ("off_expl_minus_non_yoy", "def_expl_minus_non_yoy", "off_resid_yoy", "def_resid_yoy"):
        assert _ok(rp[k]), k
    assert rp["off_expl_minus_non_yoy"][0] == pytest.approx(f["stability"]["off_expl_rate"]["yoy_r"] - f["stability"]["off_non_epa"]["yoy_r"], abs=0.003)


def test_value_findings_are_internally_consistent():
    f = _load(); v = f["value"]
    assert v["share_plays_explosive"] == pytest.approx(f["explosive_plays"] / f["plays"], abs=1e-4)
    for k in ("net_epa_share_expl", "off_epa_share_expl", "def_epa_share_expl", "margin_pratt_expl", "margin_r2", "points_per_net_explosive"):
        assert _ok(v[k]), k
    assert 0 < v["net_epa_share_expl"][0] < 1
    assert v["margin_pratt_expl"][0] + v["margin_pratt_non"][0] == pytest.approx(v["margin_r2"][0], abs=0.002)
    assert v["margin_share_of_explained_expl"] == pytest.approx(v["margin_pratt_expl"][0] / v["margin_r2"][0], abs=0.002)
    assert v["epa_per_explosive"] > 0 > v["epa_per_non_explosive"]


def test_prediction_findings_are_internally_consistent():
    f = _load()
    assert int(f["train"][-4:]) < int(f["test"][:4])
    for s in ("off", "def", "net"):
        p = f["predict"][s]
        d = p["add_expl_to_epa"]
        assert d["delta"][0] == pytest.approx(d["r2_full"] - d["r2_base"], abs=2e-4) and _ok(d["delta"]), s
        assert d["r2_base"] == pytest.approx(p["r2_epa"], abs=1e-4) and d["r2_full"] == pytest.approx(p["r2_epa_expl"], abs=1e-4), s
        assert p["n_test"] > 0 and p["n_train"] > 0
    defs = f["robustness_defs"]
    assert len(defs) == 5 and defs[0]["definition"] == "base"
    assert defs[0]["off_yoy_expl"] == pytest.approx(f["stability"]["off_expl_rate"]["yoy_r"], abs=0.003)   # same pairs, same answer
    assert defs[0]["net_epa_share_expl"] == pytest.approx(f["value"]["net_epa_share_expl"][0], abs=0.002)
    assert f["robust_off_expl_below_non"] == sum(r["off_yoy_expl"] < r["off_yoy_non"] for r in defs)


def test_page_title_follows_the_result():
    f = _load()
    p = R / "README.md"
    if not p.exists():
        pytest.skip("README not built")
    title = next(l for l in p.read_text().splitlines() if l.startswith("### "))
    assert f"{100 * f['value']['net_epa_share_expl'][0]:.0f}%" in title
    helps = any(f["predict"][s]["add_expl_to_epa"]["delta"][1] > 0 for s in ("off", "def", "net"))
    assert ("no help forecasting" in title) == (not helps)
