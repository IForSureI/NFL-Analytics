"""Playoff odds for the 2026 weekly database: after every completed week, play out the rest of the season 10,000 times.

Question: given each team's record, its remaining schedule and how well it has played, how likely is it to win the
division, make the playoffs, earn the bye and win the Super Bowl? And are odds built this way worth reading: do they
beat a coin flip, and do they beat odds that know only the records?

How it works
  1. Rating. Each team's EPA per play on offense and defense (team_week.csv) against the league, each shrunk toward
     average by its own split-half reliability: weight = games / (games + k), k = half-season games x (1 - r) / r.
  2. Points. Next-week margins of earlier seasons regressed on the rating gap and home field.
  3. Simulation. Every team's true strength is drawn once per simulated season around its rating, so a team I have
     wrong is wrong in all its games. Remaining games get a score; standings get the NFL's tiebreakers; the bracket is
     played with reseeding and the higher seed at home. Games already played keep their real results, playoffs included.
  4. Check. The same code, with constants fit on the other seasons, forecasts every week of 2022-25.

Tables: playoff_odds.csv (team per week, this season), playoff_odds_backtest.csv (team per week, 2022-25, with what happened).

Tiebreakers: NFL tie-breaking procedures (nfl.com/standings/tie-breaking-procedures, read Dec. 30, 2026). Net touchdowns
and the coin toss, the last two steps, are drawn at random.
Data: nflverse play-by-play (through team_week.csv) and nflverse schedules.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from nflan import data

N_SIMS = 10_000
N_BACKTEST = 4_000
N_BOOT = 2_000
N_WILD = 3
TOTAL_SD = 13.0          # spread of a game's total points; only feeds the points-ranking tiebreakers
TIE_SHARE = 0.10         # share of games level after regulation rounding that stay tied (about 0.3% of all games)
MARKETS = ["playoff", "division", "bye", "super_bowl"]
BASE = {"playoff": 14 / 32, "division": 8 / 32, "bye": 2 / 32, "super_bowl": 1 / 32}


# ---------------------------------------------------------------- league and schedule

def league() -> pd.DataFrame:
    """Conference and division of every current team, indexed by abbreviation."""
    t = data._release("teams", "teams_colors_logos.parquet")
    return t.drop_duplicates("team_abbr").set_index("team_abbr")[["team_conf", "team_division"]]


def schedule(refresh: bool = False) -> pd.DataFrame:
    g = data._release("schedules", "games.parquet", refresh)
    return g[["season", "game_type", "week", "game_id", "gameday", "home_team", "away_team", "home_score", "away_score",
              "location", "spread_line"]].copy()


# ---------------------------------------------------------------- tiebreakers

class Standings:
    """Standings of one conference for many simulated seasons at once, with the NFL's tiebreakers.

    hs, as_: (sims, games) final scores. home, away: team numbers of each game. conf, div: arrays by team number.
    Every method works on all sims together; a tie is a (sims, teams) mask of the clubs still level."""

    def __init__(self, home, away, hs, as_, conf, div, rng):
        self.S, self.T = hs.shape[0], len(conf)
        self.conf, self.div, self.rng = np.asarray(conf), np.asarray(div), rng
        S, T = self.S, self.T
        self.w = np.zeros((S, T, T), np.float32)       # wins of i over j, a tie counts half
        self.beat = np.zeros((S, T, T), np.float32)    # outright wins of i over j
        self.net = np.zeros((S, T, T), np.float32)     # points of i minus points of j
        self.g = np.zeros((T, T), np.float32)
        self.pf, self.pa = np.zeros((S, T), np.float32), np.zeros((S, T), np.float32)
        for k, (h, a) in enumerate(zip(home, away)):
            d = hs[:, k] - as_[:, k]
            hw = (d > 0) + 0.5 * (d == 0)
            self.w[:, h, a] += hw
            self.w[:, a, h] += 1 - hw
            self.beat[:, h, a] += d > 0
            self.beat[:, a, h] += d < 0
            self.net[:, h, a] += d
            self.net[:, a, h] -= d
            self.g[h, a] += 1
            self.g[a, h] += 1
            self.pf[:, h] += hs[:, k]
            self.pf[:, a] += as_[:, k]
            self.pa[:, h] += as_[:, k]
            self.pa[:, a] += hs[:, k]
        self.games = self.g.sum(1)
        self.wins = self.w.sum(2)
        self.pct = self.wins / np.maximum(self.games, 1)
        same_conf = (self.conf[:, None] == self.conf[None, :]).astype(np.float32)
        same_div = (self.div[:, None] == self.div[None, :]).astype(np.float32)
        self.div_pct = self._share(same_div)
        self.conf_pct = self._share(same_conf)
        num = np.einsum("sij,sj->si", self.beat, self.wins)
        den = np.einsum("sij,j->si", self.beat, self.games)
        self.sov = num / np.maximum(den, 1)
        self.sos = (self.wins @ self.g.T) / np.maximum(self.g @ self.games, 1)
        self.rank_conf = -(self._rank(self.pf, True) + self._rank(-self.pa, True))
        self.rank_all = -(self._rank(self.pf, False) + self._rank(-self.pa, False))
        self.net_all = self.pf - self.pa
        self.net_conf = (self.net * same_conf).sum(2)
        self.coin = rng.random((S, T))

    def _share(self, m):
        return (self.w * m).sum(2) / np.maximum((self.g * m).sum(1), 1)

    def _rank(self, x, within_conf):
        """1 = best; level teams share a rank."""
        out = np.zeros_like(x)
        for c in (np.unique(self.conf) if within_conf else [None]):
            j = np.arange(self.T) if c is None else np.where(self.conf == c)[0]
            v = x[:, j]
            out[:, j] = 1 + (v[:, None, :] > v[:, :, None]).sum(2)
        return out

    # -- one tiebreaking step: value per club, NaN across the row when the step does not apply
    def _head_to_head(self, s, m):
        g = m @ self.g.T
        w = np.einsum("sij,sj->si", self.w[s], m)
        v = np.where(g > 0, w / np.maximum(g, 1), np.nan)
        v[np.isnan(np.where(m, v, 0)).any(1)] = np.nan
        return v

    def _sweep(self, s, m):
        """Wild card head-to-head. Two clubs: their game, if they met. Three or more: only a club that beat every
        other one, or lost to every other one, is separated."""
        n = m.sum(1)
        two = self._head_to_head(s, m)
        others = (n - 1)[:, None]
        b = self.beat[s] > 0
        beat_all = np.einsum("sij,sj->si", b, m) >= others
        lost_all = np.einsum("sji,sj->si", b, m) >= others
        return np.where((n == 2)[:, None], two, 1.0 + beat_all - 1.0 * lost_all)

    def _common(self, s, m, value, minimum):
        """Record (or net points) against opponents every tied club has played."""
        played = self.g > 0
        missing = m @ (~played).astype(np.float32)            # tied clubs that have not met j
        c = (missing == 0).astype(np.float32)
        g = c @ self.g.T
        x = np.einsum("sij,sj->si", value[s], c)
        v = x / np.maximum(g, 1) if value is self.w else x
        short = (np.where(m, g, np.inf).min(1) < max(minimum, 1))
        v = v.astype(float)
        v[short] = np.nan
        return v

    def _steps(self, kind):
        at = lambda x: (lambda s, m: x[s].astype(float))  # noqa: E731
        division = kind == "division"
        head = [self._head_to_head, at(self.div_pct)] if division else [self._sweep, at(self.conf_pct)]
        head.append(lambda s, m: self._common(s, m, self.w, 0 if division else 4))
        if division:
            head.append(at(self.conf_pct))
        net = (lambda s, m: self._common(s, m, self.net, 0)) if division else at(self.net_conf)
        return head + [at(self.sov), at(self.sos), at(self.rank_conf), at(self.rank_all), net, at(self.net_all), at(self.coin)]

    def first(self, mask, kind):
        """The club that comes out on top of each row's tie. When a step drops clubs but leaves two or more, the
        procedure starts again from step 1 with the clubs that are left."""
        alive = mask.copy()
        steps = self._steps(kind)
        open_ = np.where(alive.sum(1) > 1)[0]
        while len(open_):
            cur = open_
            for step in steps:
                m = alive[cur]
                v = step(cur, m.astype(np.float32))
                skip = np.isnan(np.where(m, v, 0)).any(1)
                v = np.where(m, np.nan_to_num(v), -np.inf)
                keep = m & (v >= v.max(1, keepdims=True) - 1e-6)
                keep[skip] = m[skip]
                alive[cur] = keep
                cur = cur[keep.sum(1) == m.sum(1)]
                if not len(cur):
                    break
            open_ = np.where(alive.sum(1) > 1)[0]
        return np.where(alive.any(1), alive.argmax(1), -1)

    def _level(self, pool):
        """Clubs of the pool that share its best winning percentage."""
        p = np.where(pool, self.pct, -1.0)
        return pool & (p >= p.max(1, keepdims=True) - 1e-6)

    def seeds(self, conference, n_wild=N_WILD):
        """(sims, 4 + n_wild) team numbers in seed order: division winners 1-4, then the wild cards."""
        rows = np.arange(self.S)
        divs = [d for d in np.unique(self.div) if self.conf[self.div == d][0] == conference]
        champs = np.zeros((self.S, self.T), bool)
        for d in divs:
            champs[rows, self.first(self._level(np.tile(self.div == d, (self.S, 1))), "division")] = True
        out, pool = [], champs.copy()
        for _ in divs:
            t = self.first(self._level(pool), "wild card")
            out.append(t)
            pool[rows, t] = False
        pool = np.tile(self.conf == conference, (self.S, 1)) & ~champs
        for _ in range(n_wild):
            tied = self._level(pool)
            for d in divs:                                    # one club per division first
                m = tied & (self.div == d)
                many = np.where(m.sum(1) > 1)[0]
                if len(many):
                    best = self.first(np.where((m.sum(1) > 1)[:, None], m, False), "division")
                    tied[np.ix_(many, np.where(self.div == d)[0])] = False
                    tied[many, best[many]] = True
            t = self.first(tied, "wild card")
            out.append(t)
            pool[rows, t] = False
        return np.column_stack(out)


# ---------------------------------------------------------------- ratings

def _parts(tw: pd.DataFrame, kind: str) -> list[tuple[pd.Series, pd.Series, int]]:
    """(numerator, denominator, sign) of each rating component, per team-game."""
    if kind == "epa":
        return [(tw.epa, tw.plays, 1), (tw.def_epa, tw.def_plays, -1)]
    d = tw.points_for - tw.points_against
    return [((d > 0) + 0.5 * (d == 0), pd.Series(1.0, tw.index), 1)]


def _rates(tw, kind):
    """Each component as a deviation from the league, by season and team; one column per component, plus games."""
    out = {}
    keys = [tw.season, tw.team]
    for i, (num, den, sign) in enumerate(_parts(tw, kind)):
        n, d = num.groupby(keys).sum(), den.groupby(keys).sum()
        lg = num.groupby(tw.season).sum() / den.groupby(tw.season).sum()
        out[i] = sign * (n / d - lg.reindex(n.index.get_level_values(0)).to_numpy())
    out = pd.DataFrame(out)
    out["games"] = tw.groupby(["season", "team"]).size()
    return out


def shrinkage(tw: pd.DataFrame, kind: str) -> list[dict]:
    """Per component: k (games to be half signal) from the odd-even split of tw's seasons, and the spread of true talent."""
    a, b, full = _rates(tw[tw.week % 2 == 1], kind), _rates(tw[tw.week % 2 == 0], kind), _rates(tw, kind)
    half = float((a.games.mean() + b.games.mean()) / 2)
    out = []
    for i in range(len(_parts(tw.head(1), kind))):
        r = float(np.corrcoef(a[i], b.loc[a.index, i])[0, 1])
        r = float(np.clip(r, 0.05, 0.95))
        k = half * (1 - r) / r
        n = float(full.games.mean())
        out.append({"r": r, "k": k, "true_var": float(full[i].var(ddof=0)) * n / (n + k)})
    return out


def rating(tw: pd.DataFrame, kind: str, shrink: list[dict]) -> pd.DataFrame:
    """Shrunk rating and the variance still open around it, by season and team, from the games in tw."""
    v = _rates(tw, kind)
    r = sum(v[i] * v.games / (v.games + s["k"]) for i, s in enumerate(shrink))
    open_ = sum(s["true_var"] * s["k"] / (v.games + s["k"]) for s in shrink)
    return pd.DataFrame({"rating": r, "open_var": open_})


def next_games(tw, sched, kind, shrink) -> pd.DataFrame:
    """Every regular-season game from Week 2 on with both teams' ratings through the week before."""
    g = sched[(sched.game_type == "REG") & sched.home_score.notna() & sched.season.isin(tw.season.unique())]
    out = []
    for w in range(1, int(tw.week.max())):
        r = rating(tw[tw.week <= w], kind, shrink)
        x = g[g.week == w + 1]
        h = r.reindex(pd.MultiIndex.from_arrays([x.season, x.home_team]))
        a = r.reindex(pd.MultiIndex.from_arrays([x.season, x.away_team]))
        out.append(pd.DataFrame({"season": x.season.to_numpy(), "week": w + 1, "margin": (x.home_score - x.away_score).to_numpy(),
                                 "gap": h.rating.to_numpy() - a.rating.to_numpy(),
                                 "open_var": h.open_var.to_numpy() + a.open_var.to_numpy(),
                                 "home": (x.location != "Neutral").astype(float).to_numpy(), "spread": x.spread_line.to_numpy()}))
    return pd.concat(out, ignore_index=True).dropna(subset=["gap"])


def fit(tw, sched, kind) -> dict:
    """Shrinkage constants, points per unit of rating, home field and the game noise left once open talent is taken out."""
    s = shrinkage(tw, kind)
    g = next_games(tw, sched, kind, s)
    X = np.column_stack([g.gap, g.home])
    b, *_ = np.linalg.lstsq(X, g.margin.to_numpy(float), rcond=None)
    res = g.margin - X @ b
    sd = float(np.sqrt((res ** 2).sum() / (len(g) - 2)))
    noise = float(np.sqrt(max(sd ** 2 - b[0] ** 2 * g.open_var.mean(), 1.0)))
    pts = sched[(sched.game_type == "REG") & sched.home_score.notna() & sched.season.isin(tw.season.unique())]
    return {"kind": kind, "shrink": s, "points_per_unit": float(b[0]), "home_field": float(b[1]), "margin_sd": sd, "game_noise": noise,
            "total": float((pts.home_score + pts.away_score).mean()), "games": int(len(g))}


# ---------------------------------------------------------------- simulation

def _scores(mean, noise, total, rng):
    """Whole-number scores whose margin is normal around mean; a level score usually goes to overtime."""
    raw = mean + noise * rng.standard_normal(mean.shape)
    m = np.rint(raw)
    level = m == 0
    ot = rng.random(mean.shape) >= TIE_SHARE
    m = np.where(level & ot, np.where(raw >= 0, 3, -3), m)
    t = np.maximum(np.rint(total + TOTAL_SD * rng.standard_normal(mean.shape)), np.abs(m))
    t = t + ((t + m) % 2 != 0)
    return ((t + m) / 2).astype(np.float32), ((t - m) / 2).astype(np.float32)


def bracket(seeds: dict, strength, hfa, noise, known, rng) -> np.ndarray:
    """Super Bowl winner of every sim. seeds: conference -> (sims, 7). known[i, j] = 1 when i has already beaten j in
    this postseason. Reseeds after the wild card round; the higher seed hosts; the Super Bowl is neutral."""
    S = len(strength)
    rows = np.arange(S)

    def play(h, a, home):
        p = strength[rows, h] - strength[rows, a] + hfa * home + noise * rng.standard_normal(S) > 0
        p = np.where(known[h, a] > 0, True, np.where(known[a, h] > 0, False, p))
        return p

    champs = []
    for s in seeds.values():
        n = s.shape[1]
        no = np.arange(n)
        alive = [np.zeros(S, int)]                                         # seed numbers (0 = the bye)
        for hi in range(1, (n + 1) // 2):
            lo = n - hi
            alive.append(np.where(play(s[rows, no[hi]], s[rows, no[lo]], 1), hi, lo))
        q = np.sort(np.column_stack(alive), axis=1)
        while q.shape[1] > 1:
            nxt = []
            for i in range(q.shape[1] // 2):
                hi, lo = q[:, i], q[:, q.shape[1] - 1 - i]
                nxt.append(np.where(play(s[rows, hi], s[rows, lo], 1), hi, lo))
            q = np.sort(np.column_stack(nxt), axis=1)
        champs.append(s[rows, q[:, 0]])
    a, b = champs
    return np.where(play(a, b, 0), a, b)


def simulate(sched, season, week, r: pd.DataFrame, fitted: dict, lg: pd.DataFrame, n_sims: int, rng, post_rounds=0) -> pd.DataFrame:
    """Odds for every team with the season's results through `week` known and everything after it simulated.
    post_rounds: how many finished playoff rounds to treat as known (0-4)."""
    g = sched[(sched.season == season) & (sched.game_type == "REG")].reset_index(drop=True)
    teams = sorted(set(g.home_team))
    no = {t: i for i, t in enumerate(teams)}
    conf, div = lg.loc[teams, "team_conf"].to_numpy(), lg.loc[teams, "team_division"].to_numpy()
    h, a = g.home_team.map(no).to_numpy(), g.away_team.map(no).to_numpy()
    done = (g.week <= week).to_numpy() & g.home_score.notna().to_numpy()
    b = fitted["points_per_unit"]
    x = r.reindex(teams)
    x["open_var"] = x.open_var.fillna(sum(c["true_var"] for c in fitted["shrink"]))    # no game yet: nothing known
    strength = b * x.rating.fillna(0).to_numpy() + b * np.sqrt(x.open_var.to_numpy()) * rng.standard_normal((n_sims, len(teams)))
    hs = np.tile(g.home_score.fillna(0).to_numpy(np.float32), (n_sims, 1))
    as_ = np.tile(g.away_score.fillna(0).to_numpy(np.float32), (n_sims, 1))
    left = np.where(~done)[0]
    if len(left):
        mean = strength[:, h[left]] - strength[:, a[left]] + fitted["home_field"] * (g.location.to_numpy()[left] != "Neutral")
        hs[:, left], as_[:, left] = _scores(mean, fitted["game_noise"], fitted["total"], rng)
    st = Standings(h, a, hs, as_, conf, div, rng)
    seeds = {c: st.seeds(c) for c in np.unique(conf)}
    known = np.zeros((len(teams), len(teams)))
    rounds = ["WC", "DIV", "CON", "SB"][:post_rounds]
    post = sched[(sched.season == season) & sched.game_type.isin(rounds) & sched.home_score.notna()]
    for t in post.itertuples():
        i, j = no[t.home_team], no[t.away_team]
        known[(i, j) if t.home_score > t.away_score else (j, i)] = 1
    winner = bracket(seeds, strength, fitted["home_field"], fitted["game_noise"], known, rng)
    share = lambda idx: np.bincount(np.asarray(idx).ravel(), minlength=len(teams)) / n_sims  # noqa: E731
    now = Standings(h[done], a[done], g.home_score.to_numpy(np.float32)[None, done], g.away_score.to_numpy(np.float32)[None, done], conf, div, rng)
    ties = np.rint(2 * (now.wins[0] - now.beat[0].sum(1))).astype(int)
    won = now.beat[0].sum(1).astype(int)
    return pd.DataFrame({"season": season, "week": week + post_rounds, "team": teams, "conference": conf, "division": div,
                         "wins": won, "losses": now.games.astype(int) - won - ties, "ties": ties,
                         "rating_points": b * x.rating.fillna(0).to_numpy(), "expected_wins": st.wins.mean(0),
                         "playoff": sum(share(s) for s in seeds.values()), "division_title": sum(share(s[:, :4]) for s in seeds.values()),
                         "bye": sum(share(s[:, 0]) for s in seeds.values()), "super_bowl": share(winner)})


def actual(sched, season) -> pd.DataFrame:
    """What happened: playoff field, division winners, byes and the champion. The field and the byes come from the
    playoff schedule itself, not from my tiebreakers."""
    g = sched[sched.season == season]
    wc, dv, sb = (g[g.game_type == t] for t in ("WC", "DIV", "SB"))
    played = set(wc.home_team) | set(wc.away_team)
    bye = (set(dv.home_team) | set(dv.away_team)) - played
    w = sb.iloc[0]
    champ = w.home_team if w.home_score > w.away_score else w.away_team
    teams = sorted(set(g[g.game_type == "REG"].home_team))
    return pd.DataFrame({"season": season, "team": teams, "y_playoff": [int(t in played | bye) for t in teams],
                         "y_division": [int(t in set(wc.home_team) | bye) for t in teams],     # seeds 1-4 host or rest
                         "y_bye": [int(t in bye) for t in teams], "y_super_bowl": [int(t == champ) for t in teams]})


def real_seeds(sched, season, lg, rng) -> dict:
    """The seeds my tiebreakers give a finished regular season, conference -> team list."""
    g = sched[(sched.season == season) & (sched.game_type == "REG")]
    teams = sorted(set(g.home_team))
    no = {t: i for i, t in enumerate(teams)}
    conf, div = lg.loc[teams, "team_conf"].to_numpy(), lg.loc[teams, "team_division"].to_numpy()
    st = Standings(g.home_team.map(no), g.away_team.map(no), g.home_score.to_numpy(np.float32)[None], g.away_score.to_numpy(np.float32)[None], conf, div, rng)
    n_wild = 3 if season >= 2020 else 2
    return {c: [teams[i] for i in st.seeds(c, n_wild)[0]] for c in np.unique(conf)}


def seeds_match(sched, season, lg, rng) -> bool:
    """Do those seeds produce the wild-card games and byes that were really played?"""
    x = sched[sched.season == season]
    real = {(r.home_team, r.away_team) for r in x[x.game_type == "WC"].itertuples()}
    dv = x[x.game_type == "DIV"]
    byes = (set(dv.home_team) | set(dv.away_team)) - {t for p in real for t in p}
    mine, my_byes = set(), set()
    for s in real_seeds(sched, season, lg, rng).values():
        n, off = len(s), (1 if len(s) == 7 else 2)
        my_byes |= set(s[:off])
        mine |= {(s[i], s[n - 1 - (i - off)]) for i in range(off, off + (n - off) // 2)}
    return mine == real and my_byes == byes


MOVED = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def tiebreaker_check(sched, lg, seasons) -> dict:
    """Seasons (eight four-team divisions, 2002 on) whose real results give the real playoff field under my tiebreakers."""
    s = sched.replace({"home_team": MOVED, "away_team": MOVED})
    ok = [y for y in seasons if seeds_match(s, y, lg, np.random.default_rng(y))]
    return {"seasons": [min(seasons), max(seasons)], "n": len(seasons), "matched": len(ok), "missed": sorted(set(seasons) - set(ok))}


# ---------------------------------------------------------------- the check on past seasons

COLS = {"playoff": "playoff", "division": "division_title", "bye": "bye", "super_bowl": "super_bowl"}


def _season_check(season, tw, sched, lg, n_sims):
    """One past season forecast every week with constants fit on the other seasons, from EPA ratings and from records only."""
    train, test = tw[tw.season != season], tw[tw.season == season]
    out, games = {}, []
    for kind in ("epa", "record"):
        f = fit(train, sched, kind)
        ng = next_games(test, sched, kind, f["shrink"])
        ng["kind"], ng["pred"] = kind, f["points_per_unit"] * ng.gap + f["home_field"] * ng.home
        games.append(ng)
        out[kind] = pd.concat([simulate(sched, season, w, rating(test[test.week <= w], kind, f["shrink"]).droplevel(0), f, lg, n_sims,
                                        np.random.default_rng([season, w])) for w in range(1, int(test.week.max()))])
    rec = out["record"][["season", "week", "team"] + list(COLS.values())].rename(columns={c: f"record_{c}" for c in COLS.values()})
    rows = out["epa"].drop(columns=["rating_points"]).merge(rec, on=["season", "week", "team"]).merge(actual(sched, season), on=["season", "team"])
    return rows, pd.concat(games)


def backtest(tw: pd.DataFrame, sched: pd.DataFrame, lg: pd.DataFrame, n_sims=N_BACKTEST):
    """Weekly odds for every past season; the seasons run side by side, each week with its own fixed seed."""
    seasons = [int(s) for s in sorted(tw.season.unique())]
    with ProcessPoolExecutor(min(len(seasons), os.cpu_count() or 1)) as ex:
        parts = list(ex.map(_season_check, seasons, *([x] * len(seasons) for x in (tw, sched, lg, n_sims))))
    return pd.concat([p[0] for p in parts], ignore_index=True), pd.concat([p[1] for p in parts], ignore_index=True)


def _ci(x):
    return [round(float(np.percentile(x, 2.5)), 4), round(float(np.percentile(x, 97.5)), 4)]


def score(bt: pd.DataFrame, games: pd.DataFrame, rng) -> dict:
    """Brier scores with intervals from resampling conference-seasons (the clubs of one race rise and fall together)."""
    block = bt.season.astype(str) + bt.conference
    keys = sorted(block.unique())
    draws = rng.integers(0, len(keys), (N_BOOT, len(keys)))
    out = {"team_weeks": int(len(bt)), "blocks": len(keys), "seasons": [int(bt.season.min()), int(bt.season.max())],
           "weeks": [int(bt.week.min()), int(bt.week.max())], "sims": N_BACKTEST, "brier": {}}
    for m in MARKETS:
        y = bt[f"y_{m}"]
        sq = pd.DataFrame({"model": (bt[COLS[m]] - y) ** 2, "record": (bt[f"record_{COLS[m]}"] - y) ** 2, "even": (0.5 - y) ** 2, "base": (BASE[m] - y) ** 2})
        by = sq.groupby(block).mean().loc[keys].to_numpy()             # every block holds the same number of team-weeks
        bs = by[draws].mean(1)
        out["brier"][m] = {**{c: round(float(sq[c].mean()), 4) for c in sq}, "vs_record": [round(float(sq.model.mean() - sq.record.mean()), 4)] + _ci(bs[:, 0] - bs[:, 1]),
                           "vs_even": [round(float(sq.model.mean() - sq.even.mean()), 4)] + _ci(bs[:, 0] - bs[:, 2]),
                           "vs_base": [round(float(sq.model.mean() - sq.base.mean()), 4)] + _ci(bs[:, 0] - bs[:, 3])}
    spans = [(1, 4), (5, 9), (10, 13), (14, 17)]
    out["by_week"] = []
    for lo, hi in spans:
        x = bt[bt.week.between(lo, hi)]
        out["by_week"].append({"weeks": [lo, hi], "n": int(len(x)), "model": round(float(((x.playoff - x.y_playoff) ** 2).mean()), 4),
                               "record": round(float(((x.record_playoff - x.y_playoff) ** 2).mean()), 4)})
    d = np.minimum((bt.playoff * 10).astype(int), 9)
    cal = bt.groupby(d).agg(n=("playoff", "size"), forecast=("playoff", "mean"), happened=("y_playoff", "mean"))
    out["calibration"] = [{"decile": int(i), "n": int(r.n), "forecast": round(float(r.forecast), 4), "happened": round(float(r.happened), 4)} for i, r in cal.iterrows()]
    out["calibration_gap"] = round(float((cal.n * (cal.forecast - cal.happened).abs()).sum() / cal.n.sum()), 4)
    x = games.dropna(subset=["spread"])
    e, r = x[x.kind == "epa"], x[x.kind == "record"]
    mae = lambda p, y: round(float((p - y).abs().mean()), 2)  # noqa: E731
    out["next_game"] = {"games": int(len(e)), "mae_model": mae(e.pred, e.margin), "mae_record": mae(r.pred, r.margin),
                        "mae_spread": mae(e.spread, e.margin), "mae_home_field": mae(e.home * e.margin.mean(), e.margin)}
    return out


# ---------------------------------------------------------------- the weekly build

def finished_rounds(sched, season) -> int:
    """Playoff rounds whose games are all final."""
    g = sched[sched.season == season]
    n = 0
    for t, games in (("WC", 6), ("DIV", 4), ("CON", 2), ("SB", 1)):
        x = g[g.game_type == t]
        if len(x) < games or x.home_score.isna().any():
            break
        n += 1
    return n


def build(tw_past: pd.DataFrame, tw: pd.DataFrame, sched: pd.DataFrame, lg: pd.DataFrame, n_sims=N_SIMS):
    """This season's odds after every completed week, the check on past seasons, and the findings block."""
    season = int(tw.season.iloc[0])
    fitted = fit(tw_past, sched, "epa")
    weeks = sorted(int(w) for w in tw.week.unique())
    last = int(sched[(sched.season == season) & (sched.game_type == "REG")].week.max())
    states = [(w, 0) for w in weeks]
    if weeks[-1] == last:
        states += [(last, k) for k in range(1, finished_rounds(sched, season) + 1)]
    odds = pd.concat([simulate(sched, season, w, rating(tw[tw.week <= w], "epa", fitted["shrink"]).droplevel(0), fitted, lg, n_sims,
                               np.random.default_rng([season, w, k]), post_rounds=k) for w, k in states], ignore_index=True)
    bt, games = backtest(tw_past, sched, lg)
    now = odds[odds.week == odds.week.max()].sort_values(["super_bowl", "playoff"], ascending=False)
    before = odds[odds.week == odds.week.max() - 1].set_index("team")
    cols = ["team", "conference", "division", "wins", "losses", "ties", "rating_points", "expected_wins", "playoff", "division_title", "bye", "super_bowl"]
    move = now.set_index("team").playoff - before.playoff if len(before) else pd.Series(dtype=float)
    top = lambda s: [{"team": t, "before": round(float(before.playoff[t]), 4), "now": round(float(before.playoff[t] + v), 4)} for t, v in s.items()]  # noqa: E731
    f = {"week": int(now.week.iloc[0]), "last_week": last, "sims": n_sims, "schedule_pulled": pd.Timestamp.today().date().isoformat(),
         "games_left": int((sched[(sched.season == season) & (sched.game_type == "REG")].week > weeks[-1]).sum()),
         "teams": now[cols].round(4).to_dict("records"),
         "risers": top(move.sort_values(ascending=False).head(3)) if len(move) else [], "fallers": top(move.sort_values().head(3)) if len(move) else [],
         "rating": {"r": [round(s["r"], 3) for s in fitted["shrink"]], "k": [round(s["k"], 1) for s in fitted["shrink"]],
                    **{c: round(fitted[c], 2) for c in ("points_per_unit", "home_field", "margin_sd", "game_noise")}, "games": fitted["games"]},
         "tiebreakers": tiebreaker_check(sched, lg, list(range(2002, season))),
         "check": score(bt, games, np.random.default_rng(season))}
    return odds, bt, f
