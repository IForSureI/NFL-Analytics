"""Weekly database (projects/weekly_db.py): the table logic on made-up plays, then consistency checks on the saved
tables and findings. The checks hold whatever the season shows; none asserts a conclusion."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from projects import weekly_db as W

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "2026-weekly-database"


class _Flat:
    """A stand-in third-down model: every third down converts half the time."""
    def predict(self, X):
        return np.full(len(X), 0.5)


def _play(**kw):
    base = dict(season=2030, season_type="REG", week=1, game_id="g1", home_team="AAA", away_team="BBB", home_score=24,
                away_score=10, posteam="AAA", defteam="BBB", play_type="run", down=1, ydstogo=10, yardline_100=60,
                epa=0.0, success=0, qb_dropback=0, pass_attempt=0, rush_attempt=1, complete_pass=0, sack=0,
                interception=0, fumble_lost=0, yards_gained=0, touchdown=0, td_team=None, first_down=0,
                two_point_attempt=0, fixed_drive=1, fixed_drive_result="Punt", wp=0.5, half_seconds_remaining=900,
                pass_oe=0.0, qb_scramble=0, cpoe=np.nan, air_yards=np.nan, passer_player_id=None,
                passer_player_name=None, rusher_player_id="r1", rusher_player_name="R.One", receiver_player_id=None,
                receiver_player_name=None, passing_yards=np.nan, rushing_yards=0, receiving_yards=np.nan,
                pass_touchdown=0, rush_touchdown=0)
    base.update(kw)
    return base


def _pass(**kw):
    d = dict(play_type="pass", qb_dropback=1, pass_attempt=1, rush_attempt=0, rusher_player_id=None, rusher_player_name=None,
             passer_player_id="q1", passer_player_name="Q.One", receiver_player_id="w1", receiver_player_name="W.One",
             rushing_yards=np.nan)
    d.update(kw)
    return _play(**d)


@pytest.fixture
def game():
    rows = [
        _play(yards_gained=12, rushing_yards=12, epa=1.0, success=1, first_down=1),                 # explosive run
        _play(yards_gained=9, rushing_yards=9, epa=0.4, success=1),                                  # not explosive
        _pass(yards_gained=25, complete_pass=1, passing_yards=25, receiving_yards=25, air_yards=15,
              epa=2.0, success=1, first_down=1),                                                     # explosive catch
        _pass(down=3, ydstogo=4, yards_gained=5, complete_pass=1, passing_yards=5, receiving_yards=5,
              epa=1.2, success=1, first_down=1, fixed_drive=2, yardline_100=18,
              fixed_drive_result="Touchdown"),                                                       # 3rd-down conv, RZ trip 1
        _pass(down=1, yardline_100=13, yards_gained=13, complete_pass=1, passing_yards=13, receiving_yards=13,
              epa=2.5, success=1, touchdown=1, td_team="AAA", pass_touchdown=1, fixed_drive=2,
              fixed_drive_result="Touchdown"),                                                       # same drive: still 1 trip
        _play(down=3, ydstogo=8, yardline_100=15, yards_gained=2, rushing_yards=2, epa=-0.8, fixed_drive=3,
              fixed_drive_result="Field goal"),                                                      # 3rd-down fail, RZ trip 2
        _pass(play_type="no_play", yards_gained=0, epa=0.0, fixed_drive=3),                         # no-play: dropped
        _pass(two_point_attempt=1, yards_gained=2, epa=0.5, fixed_drive=2),                         # two-point try: dropped
        _pass(posteam="BBB", defteam="AAA", interception=1, epa=-3.0, yards_gained=0, fixed_drive=4,
              passer_player_id="q2", passer_player_name="Q.Two", receiver_player_id="w2",
              receiver_player_name="W.Two"),                                                         # BBB turnover
        _pass(posteam="BBB", defteam="AAA", sack=1, pass_attempt=0, receiver_player_id=None, receiver_player_name=None,
              yards_gained=-7, epa=-1.5, fixed_drive=4, passer_player_id="q2", passer_player_name="Q.Two"),
    ]
    return pd.DataFrame(rows)


def test_plays_filter_and_flags(game):
    sc = W.plays(game)
    assert len(sc) == 8                                   # the no-play and the two-point try are out
    assert sc.explosive.sum() == 2                         # a 12-yard run and a 25-yard catch; a 13-yard pass is under 20
    assert sc.turnover.sum() == 1


def test_team_week_counts(game):
    tw = W.team_week(game, _Flat()).set_index("team")
    a, b = tw.loc["AAA"], tw.loc["BBB"]
    assert a.plays == 6 and b.plays == 2
    assert a.explosive == 2 and a.explosive_run == 1 and a.explosive_pass == 1
    assert a.rz_trips == 2 and a.rz_td == 1                # two drives reached the 20; one ended in a touchdown
    assert a.third_att == 2 and a.third_conv == 1 and a.third_xconv == pytest.approx(1.0)
    assert a.def_turnovers == 1 and b.turnovers == 1 and b.sacks == 1
    assert a.points_for == 24 and a.points_against == 10 and a.home == 1 and b.home == 0
    assert a.def_plays == b.plays and a.def_epa == pytest.approx(b.epa)  # the defense side is the opponent's offense
    assert a.epa == pytest.approx(1.0 + 0.4 + 2.0 + 1.2 + 2.5 - 0.8)


def test_player_week_lines(game):
    pw = W.player_week(game).set_index("player")
    assert pw.loc["Q.One", "dropbacks"] == 3 and pw.loc["Q.One", "pass_td"] == 1 and pw.loc["Q.One", "pass_yards"] == 43
    assert pw.loc["Q.Two", "interceptions"] == 1 and pw.loc["Q.Two", "sacks_taken"] == 1
    assert pw.loc["R.One", "carries"] == 3 and pw.loc["R.One", "explosive_runs"] == 1
    assert pw.loc["W.One", "targets"] == 3 and pw.loc["W.One", "explosive_catches"] == 1
    assert "W.Two" in pw.index and pw.loc["W.Two", "receptions"] == 0


def test_season_view_rates(game):
    v = W.season_view(W.team_week(game, _Flat()))
    assert v.loc["AAA", "rz_td_rate"] == pytest.approx(0.5)
    assert v.loc["AAA", "third_oe"] == pytest.approx(0.0)
    assert v.loc["AAA", "turnover_margin_pg"] == 1 and v.loc["BBB", "turnover_margin_pg"] == -1
    assert v.loc["AAA", "net_epa"] == pytest.approx(-v.loc["BBB", "net_epa"])


def test_third_down_model_falls_with_distance():
    rng = np.random.default_rng(0)
    ytg = rng.integers(1, 16, 4000)
    conv = rng.random(4000) < 1 / (1 + np.exp(-(1.2 - 0.9 * np.log(ytg))))
    past = pd.DataFrame({"down": 3, "ydstogo": ytg, "first_down": conv.astype(int), "td_team": None, "posteam": "AAA"})
    m = W.third_down_model(past)
    p = m.predict(W._third_X(pd.Series([2, 5, 10])))
    assert p[0] > p[1] > p[2]


# ---------------------------------------------------------------- the saved build

def _f():
    p = OUT / "findings.json"
    if not p.exists():
        pytest.skip("weekly database not built")
    return json.loads(p.read_text())


def test_tables_match_findings():
    f = _f()
    tw = pd.read_csv(OUT / "team_week.csv")
    pw = pd.read_csv(OUT / "player_week.csv")
    assert len(tw) == f["rows"]["team_week"] and len(pw) == f["rows"]["player_week"]
    cur = tw[tw.season == f["season"]]
    assert len(cur) == f["rows"]["team_week_current"] and cur.plays.sum() == f["plays"]
    assert set(cur.week) == set(range(f["weeks"][0], f["weeks"][1] + 1))
    assert not tw.duplicated(["game_id", "team"]).any() and not pw.duplicated(["game_id", "player_id"]).any()
    assert (tw.groupby("game_id").size() == 2).all()                     # both sides of every game
    assert (tw.rz_td <= tw.rz_trips).all() and (tw.third_conv <= tw.third_att).all()
    assert (tw.explosive == tw.explosive_pass + tw.explosive_run).all()
    m = tw.merge(tw, left_on=["game_id", "opp"], right_on=["game_id", "team"], suffixes=("", "_o"))
    assert (m.def_plays == m.plays_o).all() and (m.points_against == m.points_for_o).all()
    assert cur.rz_td.sum() / cur.rz_trips.sum() == pytest.approx(f["red_zone"]["league"], abs=1e-4)
    assert pw.receptions.sum() <= pw.targets.sum() and pw.completions.sum() <= pw.pass_att.sum()


def test_findings_consistent():
    f = _f()
    for k, (r, lo, hi) in f["repeatability"]["r"].items():
        assert -1 <= lo <= r <= hi <= 1, k
    g, lo, hi = f["form_test"]["gap"]
    assert lo <= g <= hi
    assert g == pytest.approx(f["form_test"]["r_season_to_date"] - f["form_test"]["r_last4"], abs=1e-3)
    assert 0 <= f["form_test"]["blend_weight_last4"] <= 1
    e = f["third_down"]["expected_by_ytg"]
    assert e["1"] > e["3"] > e["5"] > e["10"]
    assert all(0 <= x["rz_td_rate"] <= 1 for x in f["red_zone"]["top5"] + f["red_zone"]["bottom3"])
    assert f["form"]["hottest"][0]["change"] >= f["form"]["coldest"][0]["change"]
    for name in ["explosive_plays", "red_zone_td", "third_down_oe", "recent_form", "what_repeats"]:
        assert (OUT / f"{name}.png").exists(), name


def test_readme_numbers_come_from_findings():
    f = _f()
    page = OUT / "README.md"
    if not page.exists():
        pytest.skip("README not built")
    text = page.read_text()
    assert f"Weeks {f['weeks'][0]}-{f['weeks'][1]}" in text
    assert f"r = {f['form_test']['r_season_to_date']:.2f}" in text
    assert f"{f['rows']['team_week']:,}" in text
