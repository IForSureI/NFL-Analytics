"""Study 18 (Separation and CPOE): logic tests on made-up data with a known answer, plus consistency checks on the saved
findings. None of the logic tests reads a published number."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nflan.tracking import ball_distance, nearest_defender, separation_at
from projects.separation_cpoe import (attach_separation, attempts, bin_table, cov_share, next_pairs, qb_seasons, r2,
                                      receiver_games, weighted_slope)

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports" / "18-separation-cpoe"


def _pbp():
    rows = [  # season, week, passer, receiver, pass_attempt, sack, spike, two_pt, complete, cp, cpoe
        (2020, 1, "Q1", "R1", 1, 0, 0, 0, 1, 0.6, 40.0),
        (2020, 1, "Q1", "R1", 1, 0, 0, 0, 0, 0.6, -60.0),
        (2020, 1, "Q1", "R2", 1, 0, 0, 0, 1, 0.5, 50.0),
        (2020, 1, "Q1", None, 1, 1, 0, 0, 0, np.nan, np.nan),     # a sack: out
        (2020, 1, "Q1", "R2", 1, 0, 1, 0, 0, 0.9, -90.0),         # a spike: out
        (2020, 1, "Q1", "R2", 1, 0, 0, 1, 1, 0.5, 50.0),          # a two-point try: out
        (2020, 2, "Q1", "R3", 1, 0, 0, 0, 1, 0.8, 20.0),          # R3 has no NGS row that week
    ]
    p = pd.DataFrame(rows, columns=["season", "week", "passer_player_id", "receiver_player_id", "pass_attempt", "sack", "qb_spike",
                                    "two_point_attempt", "complete_pass", "cp", "cpoe"])
    p["season_type"] = "REG"; p["passer_player_name"] = "Q.One"; p["posteam"] = "AAA"; p["air_yards"] = 8.0
    return p


def _recv_weeks():
    return pd.DataFrame({"season": [2020, 2020], "week": [1, 1], "player_gsis_id": ["R1", "R2"],
                         "avg_separation": [2.0, 4.0], "avg_cushion": [6.0, 7.0]})


def test_attempts_drop_sacks_spikes_and_two_point_tries():
    a = attempts(_pbp())
    assert len(a) == 4 and set(a.receiver_player_id) == {"R1", "R2", "R3"}


def test_separation_is_attached_by_receiver_and_week():
    a = attach_separation(attempts(_pbp()), _recv_weeks())
    assert list(a.sep.fillna(-1)) == [2.0, 2.0, 4.0, -1]


def test_receiver_games_cpoe_is_catches_minus_expected():
    g = receiver_games(attach_separation(attempts(_pbp()), _recv_weeks())).set_index("receiver_player_id")
    assert g.loc["R1", "targets"] == 2 and g.loc["R1", "catches"] == 1
    assert g.loc["R1", "cpoe"] == pytest.approx(100 * (1 - 1.2) / 2)
    assert g.loc["R2", "cpoe"] == pytest.approx(50.0)
    assert "R3" not in g.index


def test_weighted_slope_recovers_a_known_line_and_weights_matter():
    x = np.array([1.0, 2, 3, 4]); y = 2 + 3 * x
    assert weighted_slope(x, y, np.ones(4)) == pytest.approx(3.0)
    y2 = y.copy(); y2[0] = 100
    assert abs(weighted_slope(x, y2, [1e-9, 1, 1, 1]) - 3.0) < 1e-6


def test_bin_table_pools_targets_not_games():
    rg = pd.DataFrame({"sep": [0.5, 0.7, 3.2], "targets": [10, 30, 5], "catches": [5, 15, 5], "exp": [6, 12, 4]})
    t = bin_table(rg, bins=[0, 1, 5])
    assert t.loc["0-1", "targets"] == 40
    assert t.loc["0-1", "cpoe"] == pytest.approx(100 * (20 - 18) / 40)
    assert t.loc["1-5", "cpoe"] == pytest.approx(20.0)


def test_qb_season_gap_is_tracking_minus_box_score_expected_completion():
    a = attach_separation(attempts(_pbp()), _recv_weeks())
    drop = pd.DataFrame({"season": [2020, 2020], "passer_player_id": ["Q1", "Q1"], "qb_epa": [0.5, -0.1]})
    ngs = pd.DataFrame({"season": [2020], "player_gsis_id": ["Q1"], "attempts": [4], "expected_completion_percentage": [70.0],
                        "completion_percentage_above_expectation": [5.0], "aggressiveness": [15.0], "avg_time_to_throw": [2.7]})
    q = qb_seasons(a, drop, ngs).iloc[0]
    assert q.att == 4 and q.xcomp == pytest.approx(100 * (0.6 + 0.6 + 0.5 + 0.8) / 4)
    assert q.gap == pytest.approx(70.0 - q.xcomp)
    assert q.sep == pytest.approx((2 + 2 + 4) / 3) and q.sep_cov == pytest.approx(0.75)
    assert q.epa_db == pytest.approx(0.2) and q.team == "AAA"


def test_cov_shares_of_parts_add_to_one():
    rng = np.random.default_rng(1)
    a, b = rng.normal(size=500), rng.normal(size=500)
    y = a + b
    assert cov_share(y, a) + cov_share(y, b) == pytest.approx(1.0)
    assert cov_share(y, y) == pytest.approx(1.0)


def test_r2_is_one_for_an_exact_line_and_near_zero_for_noise():
    rng = np.random.default_rng(2)
    x = rng.normal(size=400)
    assert r2(x, 1 + 2 * x) == pytest.approx(1.0)
    assert r2(x, rng.normal(size=400)) < 0.02


def test_next_pairs_join_the_same_player_one_season_later():
    d = pd.DataFrame({"season": [2019, 2020, 2022, 2020], "pid": ["a", "a", "a", "b"], "v": [1, 2, 3, 9]})
    p = next_pairs(d, "pid", ["v"])
    assert list(zip(p.season, p.v, p.v_next)) == [(2019, 1, 2)]


def _frames():
    """One play, two frames. The receiver at (10, 10); defender D1 3-4-5 away on frame 1, D2 1 yard away on frame 2."""
    f = pd.DataFrame({"game_id": 1, "play_id": 7, "nfl_id": [11, 21, 22, 11, 21, 22, 31, 31], "frame_id": [1, 1, 1, 2, 2, 2, 1, 2],
                      "x": [10, 13, 30, 12, 20, 12, 0, 0], "y": [10, 14, 30, 12, 20, 13, 0, 0]})
    roles = pd.DataFrame({"game_id": 1, "play_id": 7, "nfl_id": [11, 21, 22, 31], "player_side": ["Offense", "Defense", "Defense", "Offense"],
                          "player_role": ["Targeted Receiver", "Defensive Coverage", "Defensive Coverage", "Passer"]})
    return f, roles


def test_nearest_defender_uses_defenders_only_and_picks_the_closest():
    f, roles = _frames()
    s = nearest_defender(f, roles).set_index("frame_id")
    assert s.loc[1, "sep"] == pytest.approx(5.0) and s.loc[1, "defender_id"] == 21
    assert s.loc[2, "sep"] == pytest.approx(1.0) and s.loc[2, "defender_id"] == 22


def test_separation_at_arrival_and_at_first_frame():
    f, roles = _frames()
    assert separation_at(f, roles, "last").sep.iloc[0] == pytest.approx(1.0)
    assert separation_at(f, roles, "first").sep.iloc[0] == pytest.approx(5.0)


def test_ball_distance_at_the_last_frame():
    f, roles = _frames()
    land = pd.DataFrame({"game_id": [1], "play_id": [7], "ball_land_x": [15.0], "ball_land_y": [16.0]})
    assert ball_distance(f, roles, land).to_ball.iloc[0] == pytest.approx(5.0)


# ------------------------------------------- consistency of the saved results -------------------------------------------
def _f():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("18-separation-cpoe not built")
    return json.loads(p.read_text())


def _iv(v):
    return len(v) == 3 and v[1] <= v[0] <= v[2]


def test_findings_are_internally_consistent():
    f = _f()
    assert 0 < f["sep_coverage"] < 1 and f["attempts_with_sep"] <= f["attempts"]
    assert _iv(f["catch_point"]["cpoe_per_yard"]) and _iv(f["two_cpoe"]["r"]) and _iv(f["two_cpoe"]["share_gap"])
    for k in ("r2_sep", "r2_sep_aggr", "r2_gap"):
        assert _iv(f["explain"][k]) and 0 <= f["explain"][k][0] <= 1
    assert f["explain"]["r2_sep_aggr"][0] >= f["explain"]["r2_sep"][0] - 1e-9          # adding a column cannot lower in-sample R^2
    assert sum(b["targets"] for b in f["catch_point"]["bins"].values()) == f["receiver_game_targets"]
    for side in ("receivers", "qbs"):
        for k in ("stayed", "moved"):
            assert _iv(f["follow"][side][k]["r"]) and f["follow"][side][k]["n"] > 0
    for c, v in f["repeat"].items():
        assert _iv(v["yoy"]) and _iv(v["next_epa"]), c
    assert f["forecast"]["train_pairs"] + f["forecast"]["test_pairs"] == f["pairs"]
    for k, v in f["forecast"]["diff"].items():
        assert v[1] <= v[2], k
    assert f["boards"][str(f["current_season"] - 1)]["n"] > 20


def test_page_numbers_come_from_the_findings():
    f = _f()
    page = (R / "README.md")
    if not page.exists():
        pytest.skip("README not built")
    t = page.read_text()
    assert f"{f['two_cpoe']['r'][0]:.2f}" in t
    assert f"{f['catch_point']['cpoe_per_yard'][0]:.1f}" in t
    assert f"{100 * f['two_cpoe']['share_gap'][0]:.0f}%" in t
