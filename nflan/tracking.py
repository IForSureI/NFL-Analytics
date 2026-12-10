"""Frame-level separation from x-y player tracking (10 frames a second).

Built for the layout of the NFL's Big Data Bowl 2026 tracking files: an input file with every player's frames up to
the throw (with `player_side` and `player_role`, one player per play marked 'Targeted Receiver') and an output file with
the frames from the throw until the ball arrives. Those files come from the competition on Kaggle under its rules
(non-commercial use, no redistribution), so they are not in this repository; these functions are tested on made-up
frames in tests/test_separation_cpoe.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KEY = ["game_id", "play_id"]


def nearest_defender(frames: pd.DataFrame, roles: pd.DataFrame) -> pd.DataFrame:
    """For every play and frame, the targeted receiver's distance (yards) to the nearest defender.

    frames: game_id, play_id, nfl_id, frame_id, x, y. roles: game_id, play_id, nfl_id, player_side ('Offense' or
    'Defense'), player_role. Returns game_id, play_id, frame_id, sep, defender_id.
    """
    r = roles.drop_duplicates(KEY + ["nfl_id"])[KEY + ["nfl_id", "player_side", "player_role"]]
    f = frames.merge(r, on=KEY + ["nfl_id"], how="inner")
    tgt = f[f.player_role == "Targeted Receiver"][KEY + ["frame_id", "nfl_id", "x", "y"]]
    dfn = f[f.player_side == "Defense"][KEY + ["frame_id", "nfl_id", "x", "y"]]
    m = tgt.merge(dfn, on=KEY + ["frame_id"], suffixes=("", "_d"))
    m["dist"] = np.hypot(m.x - m.x_d, m.y - m.y_d)
    i = m.groupby(KEY + ["frame_id"]).dist.idxmin()
    out = m.loc[i, KEY + ["frame_id", "dist", "nfl_id_d"]].rename(columns={"dist": "sep", "nfl_id_d": "defender_id"})
    return out.reset_index(drop=True)


def separation_at(frames: pd.DataFrame, roles: pd.DataFrame, which: str = "last") -> pd.DataFrame:
    """Separation of the targeted receiver at one frame per play: 'last' (the ball arriving, in the output file) or
    'first' (the first frame given)."""
    s = nearest_defender(frames, roles)
    pick = s.groupby(KEY).frame_id.transform("max" if which == "last" else "min")
    return s[s.frame_id == pick].drop(columns="frame_id").reset_index(drop=True)


def ball_distance(frames: pd.DataFrame, roles: pd.DataFrame, land: pd.DataFrame) -> pd.DataFrame:
    """Targeted receiver's distance to the ball's landing spot at the last frame. land: game_id, play_id, ball_land_x,
    ball_land_y."""
    r = roles.drop_duplicates(KEY + ["nfl_id"])
    t = frames.merge(r[r.player_role == "Targeted Receiver"][KEY + ["nfl_id"]], on=KEY + ["nfl_id"])
    t = t[t.frame_id == t.groupby(KEY).frame_id.transform("max")].merge(land.drop_duplicates(KEY), on=KEY)
    t["to_ball"] = np.hypot(t.x - t.ball_land_x, t.y - t.ball_land_y)
    return t[KEY + ["to_ball"]].reset_index(drop=True)
