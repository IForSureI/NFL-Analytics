"""Study 19 (play action and motion): sample rules and the model on made-up plays, then consistency of the saved findings."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects.play_action_motion import build, controls, edge, edge_by_bin, interaction, other_games, personnel_group, run_state, strip, true_sd

R = Path(__file__).resolve().parents[1] / "reports" / "19-play-action-motion"


def test_personnel_groups():
    assert personnel_group("1 RB, 1 TE, 3 WR") == "11"
    assert personnel_group("1 C, 1 FB, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 2 WR") == "21"     # a fullback counts as a back
    assert personnel_group("1 C, 2 G, 1 QB, 2 T, 5 WR") == "other"
    assert personnel_group(None) == personnel_group("") == "unknown"


def _raw_plays(rows):
    """rows: (season, play_type, dropback, scramble, play action, rpo, screen, trick)."""
    n = len(rows)
    r = pd.DataFrame(rows, columns=["season", "play_type", "qb_dropback", "qb_scramble", "pa", "rpo", "screen", "trick"])
    pbp = r[["season", "play_type", "qb_dropback", "qb_scramble"]].assign(
        game_id="g1", play_id=range(n), season_type="REG", week=1, posteam="AAA", defteam="BBB", home_team="AAA", down=1, ydstogo=10,
        yardline_100=50, score_differential=0, qtr=1, half_seconds_remaining=900, wp=0.5, epa=0.1, success=1, sack=0, interception=0,
        yards_gained=5, air_yards=5, pass_attempt=1, id="Q", passer_player_id="Q")
    ftn = pd.DataFrame({"nflverse_game_id": "g1", "nflverse_play_id": range(n), "qb_location": "S", "is_motion": False, "is_play_action": r.pa.astype(bool),
                        "is_screen_pass": r.screen.astype(bool), "is_rpo": r.rpo.astype(bool), "is_trick_play": r.trick.astype(bool)})
    return pbp, ftn, pd.DataFrame({"game_id": "g1", "play_id": range(n), "offense_personnel": "1 RB, 1 TE, 3 WR"})


def test_sample_rules():
    pbp, ftn, pers = _raw_plays([
        (2023, "pass", 1, 0, 1, 0, 0, 0),      # a plain play-action pass: in
        (2023, "pass", 1, 0, 1, 1, 0, 0),      # a run-pass option: out of the play-action sample
        (2023, "pass", 1, 0, 0, 0, 1, 0),      # a screen: out
        (2023, "pass", 1, 0, 1, 0, 0, 1),      # a trick play: out of everything
        (2022, "run", 1, 1, 0, 0, 0, 0),       # a 2022 scramble: out of everything
        (2023, "run", 1, 1, 0, 0, 0, 0),       # a later scramble: in
        (2023, "run", 0, 0, 0, 0, 0, 0)])      # a designed run: not a dropback
    d = build(pbp, ftn.iloc[:-1], pers)                                       # the run has no charting row
    assert list(d.pa_ok) == [True, False, False, False, False, True, False]
    assert list(d.ok) == [True, True, True, False, False, True, False]
    assert list(d.charted) == [True] * 6 + [False]


def test_other_games_leaves_out_the_play_s_own_game():
    d = pd.DataFrame({"team_season": "A", "game_id": ["g1", "g1", "g2", "g3"], "x": [1.0, 1.0, 0.0, 4.0]})
    o = other_games(d, "x")
    assert o[("A", "g1")] == pytest.approx(2.0) and o[("A", "g2")] == pytest.approx(2.0) and o[("A", "g3")] == pytest.approx(2 / 3)


def test_in_game_counts_do_not_include_the_play_itself():
    n = 8
    d = pd.DataFrame({"game_id": "g", "posteam": "A", "play_type": ["run"] * 6 + ["pass"] * 2, "dropback": [0] * 6 + [1] * 2,
                      "success": [1, 0, 1, 0, 1, 1, 1, 0], "is_play_action": [0] * 6 + [1, 1], "pa_ok": [False] * 6 + [True] * 2})
    r = run_state(d)
    assert list(r.runs_before) == [0, 1, 2, 3, 4, 5, 6, 6]
    assert r.run_success_before.iloc[:5].isna().all()                         # under five runs there is no rate
    assert r.run_success_before.iloc[5] == pytest.approx(3 / 5) and r.run_success_before.iloc[n - 1] == pytest.approx(4 / 6)
    assert list(r.pa_before) == [0] * 7 + [1]


def _league(seed=5, n=40000, base=0.2, shrink=0.0):
    """Made-up plays: better quarterbacks and first downs get more fakes, so the raw gap overstates the built-in edge."""
    rng = np.random.default_rng(seed)
    team = rng.integers(0, 32, n)
    use = np.linspace(0.1, 0.5, 32)[rng.permutation(32)]
    qb = (use - 0.3) * 2
    down = rng.choice([1, 2, 3], n, p=[0.5, 0.3, 0.2])
    f = (rng.random(n) < use[team] + 0.1 * (down == 1) - 0.05).astype(int)
    y = qb[team] + 0.4 * (down == 1) + f * (base + shrink * (use[team] - 0.3) / 0.1) + rng.normal(0, 1, n)
    d = pd.DataFrame({"epa": y, "flag": f, "down": down, "ydstogo": 10, "yardline_100": rng.integers(1, 100, n), "score_differential": rng.integers(-14, 15, n),
                      "qtr": rng.integers(1, 5, n), "half_seconds_remaining": rng.integers(0, 1800, n), "wp": rng.random(n), "posteam": team.astype(str),
                      "home_team": "0", "pers": "11", "qb_season": team.astype(str), "def_season": rng.integers(0, 32, n).astype(str),
                      "team_season": team.astype(str), "game_id": [f"{t}_{g}" for t, g in zip(team, rng.integers(0, 17, n))]})
    return d.assign(use=use[team])


def test_model_recovers_a_built_in_edge_that_the_raw_gap_overstates():
    d = _league()
    raw = d.epa[d.flag == 1].mean() - d.epa[d.flag == 0].mean()
    e = edge(d, "flag")
    assert raw > 0.3 and e[0] == pytest.approx(0.2, abs=0.04) and e[1] < 0.2 < e[2]
    b = edge_by_bin(d, "flag", d.down.astype(str))
    assert [r["bin"] for r in b] == ["1", "2", "3"] and sum(r["plays"] for r in b) == d.flag.sum()
    assert all(r["edge"][0] == pytest.approx(0.2, abs=0.09) for r in b)


def test_diminishing_returns_are_found_only_when_built_in():
    flat, falls = (interaction(_league(shrink=s), "flag", "use", 0.10) for s in (0.0, -0.08))
    assert flat["slope"][1] < 0 < flat["slope"][2]
    assert falls["slope"][0] == pytest.approx(-0.08, abs=0.03) and falls["slope"][2] < 0


def test_stripping_matches_a_dummy_regression():
    d = _league(n=1500)
    X = controls(d)
    Z = strip(d[["epa", "flag"]].to_numpy(float), X, [d.qb_season, d.def_season])
    full = np.column_stack([d.flag, X, pd.get_dummies(d.qb_season), pd.get_dummies(d.def_season)]).astype(float)
    want = np.linalg.lstsq(full, d.epa.to_numpy(), rcond=None)[0][0]
    assert Z[:, 0] @ Z[:, 1] / (Z[:, 1] @ Z[:, 1]) == pytest.approx(want, abs=1e-6)


def test_true_spread_is_zero_for_pure_noise():
    rng = np.random.default_rng(2)
    se = np.full(3000, 0.16)
    assert true_sd(rng.normal(0, 0.16, 3000), se) < 0.05
    assert true_sd(rng.normal(0, np.hypot(0.16, 0.10), 3000), se) == pytest.approx(0.10, abs=0.02)


# ---------------------------------------------------------------------------------------------------------------------
def _f():
    p = R / "findings.json"
    if not p.exists():
        pytest.skip("19-play-action-motion not built")
    return json.loads(p.read_text())


def _iv(v):
    return len(v) == 3 and v[1] <= v[0] <= v[2]


def test_findings_are_consistent():
    f = _f()
    a, m = f["play_action"], f["motion"]
    assert f["charted"] > 0.97
    assert a["rate"] == pytest.approx(a["pa"] / a["n"], abs=1e-4)
    assert a["raw"][0] == pytest.approx(a["epa_with"] - a["epa_without"], abs=2e-4)
    for rows in (a["by_situation"], a["by_motion"], f["diminishing"]["by_order"]):
        assert sum(r["plays"] for r in rows) == a["pa"]
        assert all(_iv(r["edge"]) for r in rows)
    assert m["pass"]["n"] == a["n"] + f["dropped"]["rpo_dropbacks"] + f["dropped"]["screens"]
    for k in ("pass", "run"):
        assert _iv(m[k]["epa"]) and m[k]["rate"] == pytest.approx(m[k]["motion"] / m[k]["n"], abs=1e-4)
    for k, main in (("play_action", a["epa"]), ("motion_pass", m["pass"]["epa"])):
        assert f["robustness"][k][0]["edge"] == main and all(_iv(r["edge"]) for r in f["robustness"][k])
    for g in (f["diminishing"]["usage"], f["diminishing"]["motion_usage"], *(f["establish_run"][k] for k in ("run_epa", "run_success", "run_rate", "success_so_far", "runs_so_far"))):
        assert _iv(g["slope"]) and (g["p"] < 0.05) == (g["slope"][1] > 0 or g["slope"][2] < 0)
    v = f["value"]
    assert v["points_per_season_per_10pts"][0] == pytest.approx(1.7 * v["dropbacks_per_game"] * a["epa"][0], abs=0.06)


def test_team_file_matches_the_findings():
    f = _f()
    t = pd.read_csv(R / "team_seasons.csv")
    assert len(t) == f["repeat"]["team_seasons"] == 32 * len(f["by_season"])
    assert t.dropbacks.sum() == f["play_action"]["n"] and t.play_action.sum() == f["play_action"]["pa"]
    top = t[t.season == f["current_season"]].nlargest(1, "pa_rate").iloc[0]
    assert [top.team, round(top.pa_rate, 3)] == f["board"]["pa_most"][0]
