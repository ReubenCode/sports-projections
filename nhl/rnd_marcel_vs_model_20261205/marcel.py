#!/usr/bin/env python3
"""marcel.py -- NHL Marcel (Tom Tango's baseline projection), shared by Part A (game level) and Part B (season level).

Marcel for a rate stat (per game) in target season Y, from season lines (one row per player-season):
  1. weight the three prior seasons 5 / 4 / 3 (Y-1 / Y-2 / Y-3), both the stat and the games played;
  2. regress: add K games of the league-average rate for the player's position group (F = C/L/R, D), where the league
     rate is the player's own 5/4/3 x games mix of each season's positional league rate (Tango's way);
        proj = (sum w_i * stat_i + K * lg) / (sum w_i * gp_i + K)
     K (games of league average) is derived in part_b_season.py on target seasons 2013-14..2022-23 only;
  2b. optional era adjustment (era=True): each past season's stat is rescaled to the last prior season's positional
     league rate, and the league rate regressed toward is that last season's -- the NHL's shots per game fell ~11%
     (1.74 -> 1.55 per skater-game) from 2022-23 to 2025-26, so unadjusted 5/4/3 weighting projects too many shots;
  3. optional age adjustment, peak 27 for the NHL (MLB Marcel uses 29): multiply by 1 + (27 - age) * 0.006 under 27,
     1 + (27 - age) * 0.003 over 27 (Tango's MLB multipliers). Age = his age in the last prior season + the gap.
A player with no games in the three prior seasons gets the league rate (Marcel's rookie rule).

Season lines come from ~/sql_practice/nhl/nhl_skaters.csv (read as a CSV, never the DuckDB file: the owner's shell may
hold its lock). Only seasons BEFORE the target are ever read for a projection.
"""
import os
import numpy as np
import pandas as pd

CSV = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_skaters.csv')
WEIGHTS = (5, 4, 3)
PEAK_AGE = 27


def load_seasons(path=CSV, before_start=None):
    d = pd.read_csv(path)
    d['grp'] = np.where(d['position'] == 'D', 'D', 'F')
    if before_start is not None:
        d = d[d['season_start'] < before_start]
    return d


def league_rates(d, stat):
    """(season_start, grp) -> league stat per game."""
    g = d.groupby(['season_start', 'grp'])[[stat, 'gp']].sum()
    return (g[stat] / g['gp']).to_dict()


def age_mult(age, peak=PEAK_AGE):
    age = np.asarray(age, dtype=float)
    m = np.where(age < peak, 1 + (peak - age) * 0.006, 1 + (peak - age) * 0.003)
    return np.where(np.isnan(age), 1.0, m)


def marcel(d, target_start, stat, K, players=None, weights=WEIGHTS, age=False, peak=PEAK_AGE, era=False):
    """Marcel per-game projection of `stat` for target season `target_start` (int), from rows of `d` with
    season_start in [target-3, target-1]. Returns a DataFrame indexed by player_id: proj, lg, wgp (weighted games),
    grp, age_t, plus the components (wstat). `players` (optional) limits/extends the output to these ids (a player
    with no prior rows gets lg of his group -- pass a Series player_id -> grp for those)."""
    prior = d[(d['season_start'] >= target_start - len(weights)) & (d['season_start'] < target_start)].copy()
    lr = league_rates(d[d['season_start'] < target_start], stat)
    prior['w'] = [weights[target_start - 1 - s] for s in prior['season_start']]
    prior['lg_g'] = [lr[(s, g)] for s, g in zip(prior['season_start'], prior['grp'])]
    prior['w_stat'] = prior['w'] * prior[stat]
    if era:     # rescale each past season to the last prior season's positional league rate (shot counting drifts)
        ref = [lr[(target_start - 1, g)] for g in prior['grp']]
        prior['w_stat'] = prior['w_stat'] * np.array(ref) / prior['lg_g'].values
        prior['lg_g'] = ref
    prior['w_gp'] = prior['w'] * prior['gp']
    prior['w_lg'] = prior['w_gp'] * prior['lg_g']
    last = prior.sort_values('season_start').groupby('player_id').last()
    agg = prior.groupby('player_id')[['w_stat', 'w_gp', 'w_lg']].sum()
    agg['grp'] = last['grp']
    agg['age_t'] = last['age'] + (target_start - last['season_start'])
    lg_last = {g: lr[(target_start - 1, g)] for g in ('F', 'D')}
    agg['lg'] = np.where(agg['w_gp'] > 0, agg['w_lg'] / agg['w_gp'].where(agg['w_gp'] > 0, 1),
                         agg['grp'].map(lg_last))
    if players is not None:
        miss = players.index.difference(agg.index)
        extra = pd.DataFrame({'w_stat': 0.0, 'w_gp': 0.0, 'w_lg': 0.0, 'grp': players.loc[miss], 'age_t': np.nan},
                             index=miss)
        extra['lg'] = extra['grp'].map(lg_last)
        agg = pd.concat([agg, extra]).loc[players.index]
    agg['proj'] = (agg['w_stat'] + K * agg['lg']) / (agg['w_gp'] + K)
    if age:
        agg['proj'] = agg['proj'] * age_mult(agg['age_t'], peak)
    return agg


def last_season(d, target_start, stat):
    p = d[d['season_start'] == target_start - 1].set_index('player_id')
    return (p[stat] / p['gp']).where(p['gp'] > 0)


def three_year_avg(d, target_start, stat):
    p = d[(d['season_start'] >= target_start - 3) & (d['season_start'] < target_start)]
    g = p.groupby('player_id')[[stat, 'gp']].sum()
    return (g[stat] / g['gp']).where(g['gp'] > 0)


def shooting_pct(d, target_start, K_shots, era=True):
    """Career shooting % before the target season, each past season's goals rescaled to the last prior season's
    positional league sh% (era adjustment), plus K_shots shots of that league rate. Returns Series player_id -> sh%.
    Uses ONLY seasons before the target (the 12/5 regression_amount_test.py used the target season's league rate --
    a small peek this version removes)."""
    p = d[d['season_start'] < target_start].copy()
    g = p.groupby(['season_start', 'grp'])[['goals', 'shots']].sum()
    lsh = (g['goals'] / g['shots']).to_dict()
    ref = {grp: lsh[(target_start - 1, grp)] for grp in ('F', 'D')}
    scale = np.array([ref[gr] / lsh[(s, gr)] for s, gr in zip(p['season_start'], p['grp'])]) if era else 1.0
    p['g_adj'] = p['goals'] * scale
    last_grp = p.sort_values('season_start').groupby('player_id')['grp'].last()
    c = p.groupby('player_id')[['g_adj', 'shots']].sum()
    lg = last_grp.map(ref)
    return (c['g_adj'] + K_shots * lg) / (c['shots'] + K_shots), ref
