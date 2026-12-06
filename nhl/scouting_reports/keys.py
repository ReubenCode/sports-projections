"""Keys to the game: a pool of data facts about the matchup, scored by how far from league-average they rank.

Every candidate carries its number, league rank, sample and source fields, so the audit can recompute it. The report
shows the top 3 (one per category); the whole pool goes into facts.json so a human can swap one in with --keys.
No predictions, no model percentages: each key is a fact about what has happened this season.
"""


def ordinal(n):
    n = int(n)
    suf = 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f'{n}{suf}'


def candidates(F):
    team, opp = F['meta']['team'], F['meta']['opp']
    T, O, L = F['teams'][team], F['teams'][opp], F['league']
    Tn, On = T['place'] or T['name'], O['place'] or O['name']
    os_, orr, ts, tr = O['season'], O['season_ranks'], T['season'], T['season_ranks']
    gp = os_['gp']
    out = []

    def add(cat, score, title, text, nums):
        out.append({'category': cat, 'score': round(score, 2), 'title': title, 'text': text, 'numbers': nums})

    def dev(r):
        return abs(r - 16.5)

    # 1. where the opponent shoots from at 5-on-5
    r = orr['close5_for_share']
    if r >= 22 or r <= 8:
        low = r >= 22
        txt = (f"{os_['close5_for_share']:.1f}% of {On}'s 5-on-5 unblocked attempts come from within 20 ft of the net "
               f"({os_['close5f']} of {os_['ff5f']}), {ordinal(r)} of 32 (league {L['close5_for_share']:.1f}%).")
        rt = tr['close5_against_share']
        if low and rt <= 8:
            txt += (f" {Tn} allows the {'' if rt == 1 else ordinal(rt) + '-'}lowest share in the NHL "
                    f"({ts['close5_against_share']:.1f}%, {ts['close5a']} of {ts['ff5a']}).")
        add('opp_shot_location', dev(r) * 1.0,
            f'Keep {On} on the outside' if low else f'{On} gets to the net',
            txt, {'opp_close5_for_share': os_['close5_for_share'], 'rank': r,
                  'team_close5_against_share': ts['close5_against_share'], 'team_rank': rt})

    # 2. penalties drawn / taken by the opponent -> how much special teams there will be
    r = orr['pp_opp_per_gp']
    if r >= 24 or r <= 8:
        few = r >= 24
        r2 = orr['times_sh_per_gp']
        txt = (f"{On} has drawn {os_['pp_opp']} power plays in {gp} games ({os_['pp_opp_per_gp']:.2f} a game, "
               f"{ordinal(r)} of 32) and been short-handed {os_['times_sh']} times ({os_['times_sh_per_gp']:.2f} a "
               f"game, {ordinal(r2)}-fewest).")
        add('opp_penalties', dev(r) * 1.0,
            f'{On}: few power plays either way' if few and r2 <= 5 else
            (f'{On} rarely gets a power play' if few else f'{On} draws a lot of penalties'),
            txt, {'opp_pp_opp': os_['pp_opp'], 'opp_pp_opp_per_gp': os_['pp_opp_per_gp'], 'rank': r,
                  'opp_times_sh': os_['times_sh'], 'opp_times_sh_rank': r2})

    # 3. opponent penalty kill (chances allowed, not only the noisy PK%)
    r = orr['pk_xg_per2']
    if r >= 22 or r <= 8:
        weak = r >= 22
        killed = os_['times_sh'] - os_['pp_ga']
        txt = (f"{On} allows {os_['pk_xg_per2']:.2f} expected goals per 2:00 short-handed, {ordinal(r)} of 32 "
               f"(league {L['pk_xg_per2']:.2f}); PK {os_['pk_pct']:.1f}% ({killed} of {os_['times_sh']}), "
               f"{ordinal(orr['pk_pct'])}.")
        txt += (f" {Tn} power play: {ts['pp_pct']:.1f}% ({ts['pp_goals']} of {ts['pp_opp']}), "
                f"{ordinal(tr['pp_pct'])}.")
        add('opp_pk', dev(r) * 0.9, f"{On}'s penalty kill gives up chances" if weak else f'{On} kills penalties well',
            txt, {'opp_pk_xg_per2': os_['pk_xg_per2'], 'rank': r, 'opp_pk_pct': os_['pk_pct'],
                  'team_pp_pct': ts['pp_pct']})

    # 4. opponent power play
    r = orr['pp_pct']
    if r >= 24 or r <= 8:
        txt = (f"{On} power play: {os_['pp_pct']:.1f}% ({os_['pp_goals']} of {os_['pp_opp']}), {ordinal(r)} of 32; "
               f"{os_['pp_xg_per2']:.2f} expected goals per 2:00, {ordinal(orr['pp_xg_per2'])}.")
        add('opp_pp', dev(r) * 0.8, f'{On} power play has struggled' if r >= 24 else f'Stay out of the box',
            txt, {'opp_pp_pct': os_['pp_pct'], 'rank': r, 'opp_pp_xg_per2': os_['pp_xg_per2']})

    # 5. opponent 5-on-5 finishing vs chance quality (luck vs skill)
    r = orr['sh5_pct']
    if r >= 26 or r <= 6:
        txt = (f"{On} scores on {os_['sh5_pct']:.1f}% of 5-on-5 shots ({os_['gf5']} of {os_['sf5']}), {ordinal(r)}; "
               f"its chance quality per attempt ranks {ordinal(orr['xg_per_ff_for'])}. "
               f"Shooting % swings a lot over {gp} games, so part of this is luck.")
        add('opp_finishing', dev(r) * 0.7, f'{On} has not finished' if r >= 26 else f'{On} is finishing above its chances',
            txt, {'opp_sh5_pct': os_['sh5_pct'], 'rank': r, 'opp_xg_per_ff_for_rank': orr['xg_per_ff_for']})

    # 6. opponent 5-on-5 territory / chance share
    r = orr['xgf_pct']
    if r >= 24 or r <= 8:
        txt = (f"{On} holds {os_['xgf_pct']:.1f}% of 5-on-5 expected goals, {ordinal(r)} of 32, "
               f"and {os_['ff_pct']:.1f}% of unblocked attempts ({ordinal(orr['ff_pct'])}).")
        add('opp_5v5', dev(r) * 0.8, f'{On} loses the chance battle at 5-on-5' if r >= 24 else f'{On} controls play',
            txt, {'opp_xgf_pct': os_['xgf_pct'], 'rank': r, 'opp_ff_pct': os_['ff_pct']})

    # 7. opponent goaltending (goals saved above expected, all strengths)
    for g in O['goalies'][:2]:
        if g['unblocked_faced'] >= 300 and abs(g['gsax']) >= 5:
            txt = (f"{g['name']}: {g['gsax']:+.1f} goals saved above expected ({g['goals_unblocked_non_en']} goals on "
                   f"{g['xga_unblocked_non_en']:.1f} expected, {g['unblocked_faced']} unblocked attempts), "
                   + f"{g['sv_pct']:.3f}".lstrip('0') + f" save % in {g['gp']} games. A third of a season of goalie "
                   f"data is noisy.")
            add('opp_goalie', min(abs(g['gsax']) * 1.5, 14), f"{g['name'].split()[-1]} has stopped more than expected"
                if g['gsax'] > 0 else f"{g['name'].split()[-1]} has struggled", txt,
                {'goalie': g['name'], 'gsax': g['gsax']})
            break
    out.sort(key=lambda k: -k['score'])
    return out


def pick(cands, n=3, force=None):
    """Top n by score, one per category. force = list of categories to use in that order."""
    if force:
        byc = {c['category']: c for c in cands}
        return [byc[c] for c in force if c in byc][:n]
    seen, out = set(), []
    for c in cands:
        if c['category'] in seen:
            continue
        out.append(c)
        seen.add(c['category'])
        if len(out) == n:
            break
    return out
