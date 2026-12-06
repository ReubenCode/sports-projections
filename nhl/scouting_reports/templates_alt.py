"""Alternative one-page layouts for the scouting report (owner 12/5: explore templates). Template A = report_html.py.

  B  "Rink view"        the 5-on-5 matchup drawn on the ice: where each team shoots from vs where the other allows
  C  "Tale of the tape" mirrored head-to-head rows (value, league rank dot track), keys as big-number cards
  D  "Coach's card"     keys first, one league-context strip per key, then who is on the ice; a 30-second read

Same data as A (facts.json) plus F['extras'] (extras.py: shot locations + all-32-team values, cross-checked against
facts.json). Dark 1080 x 1350 social PNG, same brand footer as A. No model win %: facts only.
"""
import math

import numpy as np

from keys import ordinal
from report_html import COL, CSS as BASE_CSS, esc, fdate, h2h_text, source_text

TINT = {'home': '#cce3fd', 'away': '#ffd2b8'}   # light end of each team's sequential ramp (blue 100 / orange tint)
CARD = '#16161a'
OUTS = ('Out', 'Injured Reserve')


# ------------------------------------------------------------------------------------------------ shared pieces
def ctx(F, theme='dark'):
    home, away = F['game']['home'], F['game']['away']
    return {'home': home, 'away': away, 'order': [away, home], 'T': F['teams'],
            'col': {home: COL[theme]['home'], away: COL[theme]['away']},
            'tint': {home: TINT['home'], away: TINT['away']}}


def short(t):
    """'Columbus' style place name (falls back to the nickname)."""
    return t['place'] or t['name']


def header(F, C):
    g, T = F['game'], C['T']
    through = fdate(F['meta']['through'])
    import datetime as dt
    when = dt.date.fromisoformat(g['date']).strftime('%A, %b %-d')
    return (f'<div><div class="kick"><span>OPPONENT SCOUTING REPORT</span><span>DATA THROUGH {through.upper()}</span></div>'
            f'<h1><span class="a">{esc(T[C["away"]]["name"])}</span> <span class="at">at</span> '
            f'<span class="h">{esc(T[C["home"]]["name"])}</span></h1>'
            f'<div class="sub">{when} · {esc(g["start_et"])} · {esc(g["venue"])} · {esc(h2h_text(F))}</div></div>')


def footer(F):
    return f'<div class="foot"><div class="src">{esc(source_text(F))}</div><div class="u">sports-projections</div></div>'


def page(F, C, body, extra_css, theme='dark', label=''):
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>Scouting report {C["away"]} at {C["home"]}'
            f' {label}</title><style>{BASE_CSS}{SHARED_CSS}{extra_css}:root{{--home:{C["col"][C["home"]]};'
            f'--away:{C["col"][C["away"]]}}}</style></head><body class="{theme}"><div class="page">{body}'
            f'{footer(F)}</div></body></html>')


def chips(t):
    return ''.join(f'<div class="chip {f["res"]}">{"OT" if f["res"] == "OTL" else f["res"]}</div>'
                   for f in t['recent']['form'])


def injury_names(t):
    outs = [i for i in t['injuries'] if i['status'] in OUTS]
    dtd = [i for i in t['injuries'] if i['status'] == 'Day-To-Day']
    s = ', '.join(esc(i['name'].split(' ', 1)[1]) for i in outs) or 'none listed'
    if dtd:
        s += ' · day-to-day: ' + ', '.join(esc(i['name'].split(' ', 1)[1]) for i in dtd)
    return s


def rest_text(t):
    rest = t['rest']
    played = rest['last_game_state'] in ('OFF', 'FINAL')
    return (f"{'Last game' if played else 'Plays'} {fdate(rest['last_game_date'], '%a %-m/%-d')} "
            f"{'vs' if rest['last_home'] else 'at'} {rest['last_opp']}, "
            + ('<b>then a back-to-back</b>' if rest['back_to_back'] else
               f"then {rest['days_since'] - 1} day{'s' if rest['days_since'] != 2 else ''} off"))


def record_text(t):
    rec, sa = t['record'], t['record']['standings_api']
    return f"{rec['w']}-{rec['l']}-{rec['otl']} · {rec['pts']} pts · {ordinal(sa['div_seq'])} {esc(sa['division'])}"


def name_tag(p):
    s = p.get('injury_status')
    if s in OUTS:
        return esc(p['name']) + '<span class="tag">' + ('IR' if s == 'Injured Reserve' else 'OUT') + '</span>'
    if s == 'Day-To-Day':
        return esc(p['name']) + '<span class="tag">DTD</span>'
    return esc(p['name'])


def sv3(x):
    return '-' if x is None else f'{x:.3f}'.lstrip('0')


def goalie_bits(F, g):
    n = F['meta']['recent_n']
    return (f"<b>{esc(g['name'].split(' ', 1)[1])}</b> {g['starts_last_n_team_games']} of {n} GS · {sv3(g['sv_pct'])}"
            f" · L5 {sv3(g['last5_sv_pct'])} · GSAx {g['gsax']:+.1f}")


SHARED_CSS = """
.page{gap:10px}
.tdot{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--c);margin-right:7px;vertical-align:0}
"""


# ------------------------------------------------------------------------------------------------ key -> numbers
# For each key category: the hero number (field, team role, format, unit words) and the league strips to draw
# (metric, team role, short label). 'opp' = the opponent (the scouted team), 'team' = the team the report is for.
KEY_SPEC = {
    'opp_penalties': {'hero': ('pp_opp_per_gp', 'opp', '{:.2f}', 'power plays drawn per game'),
                      'strips': [('pp_opp_per_gp', 'opp', 'Power plays drawn per game')]},
    'opp_shot_location': {'hero': ('close5_for_share', 'opp', '{:.1f}%', 'of 5-on-5 attempts from within 20 ft'),
                          'strips': [('close5_for_share', 'opp', 'Share of own attempts from within 20 ft'),
                                     ('close5_against_share', 'team', 'Share of attempts allowed from within 20 ft')]},
    'opp_pk': {'hero': ('pk_xg_per2', 'opp', '{:.2f}', 'expected goals allowed per 2:00 short-handed'),
               'strips': [('pk_xg_per2', 'opp', 'PK expected goals against per 2:00'),
                          ('pp_pct', 'team', 'Power play %')]},
    'opp_pp': {'hero': ('pp_pct', 'opp', '{:.1f}%', 'power play'),
               'strips': [('pp_pct', 'opp', 'Power play %'), ('pp_xg_per2', 'opp', 'PP expected goals per 2:00')]},
    'opp_finishing': {'hero': ('sh5_pct', 'opp', '{:.1f}%', '5-on-5 shooting %'),
                      'strips': [('sh5_pct', 'opp', '5-on-5 shooting %')]},
    'opp_5v5': {'hero': ('xgf_pct', 'opp', '{:.1f}%', 'of 5-on-5 expected goals'),
                'strips': [('xgf_pct', 'opp', '5-on-5 expected goals share'), ('ff_pct', 'opp', 'Unblocked attempt share')]},
}
HIGHER_BETTER = {'pp_opp_per_gp': True, 'close5_for_share': True, 'close5_against_share': False, 'pk_xg_per2': False,
                 'pp_pct': True, 'pp_xg_per2': True, 'sh5_pct': True, 'xgf_pct': True, 'ff_pct': True, 'pk_pct': True,
                 'times_sh_per_gp': False, 'gf5_pct': True, 'sv5_pct': True}
LEAGUE_REF = {'close5_for_share': 'close5_for_share', 'close5_against_share': 'close5_against_share'}


def key_hero(F, k):
    """(value text, unit words, team abbr, rank) for a key's big number, or None (e.g. the goalie key)."""
    spec = KEY_SPEC.get(k['category'])
    if not spec:
        if k['category'] == 'opp_goalie':
            g = [g for g in F['teams'][F['meta']['opp']]['goalies'] if g['name'] == k['numbers']['goalie']][0]
            return f"{g['gsax']:+.1f}", f"goals saved above expected · {g['name']}", F['meta']['opp'], None
        return None
    m, role, fmt, unit = spec['hero']
    t = F['meta']['opp'] if role == 'opp' else F['meta']['team']
    return fmt.format(F['teams'][t]['season'][m]), unit, t, F['teams'][t]['season_ranks'][m]


# ------------------------------------------------------------------------------------------------ B: rink view
RINK_W = 372            # px width of one drawn zone (85 ft)
RINK_X0 = 25.0          # blue line (feet from centre ice); the drawn zone is x 25..100, y -42.5..42.5


def rink_geom(s):
    """SVG path pieces for an attacking half-zone drawn net-up; s = px per foot. Returns dict of path strings."""
    def P(x, y):
        return (42.5 - y) * s, (100 - x) * s
    H = (100 - RINK_X0) * s
    W = 85 * s
    r = 28 * s
    boards = (f'M0,{H:.1f} L0,{r:.1f} A{r:.1f},{r:.1f} 0 0 1 {r:.1f},0 L{W - r:.1f},0 '
              f'A{r:.1f},{r:.1f} 0 0 1 {W:.1f},{r:.1f} L{W:.1f},{H:.1f} Z')
    gx1, gy = P(89, 36.75)
    gx2, _ = P(89, -36.75)
    nx1, ny1 = P(92.33, 3)
    nx2, ny2 = P(89, -3)
    cl, cy0 = P(89, 6)
    cr, _ = P(89, -6)
    return {'W': W, 'H': H, 'boards': boards, 'goal': (gx1, gy, gx2), 'net': (nx1, ny1, nx2 - nx1, ny2 - ny1),
            'crease': f'M{cl:.1f},{cy0:.1f} A{6 * s:.1f},{6 * s:.1f} 0 0 0 {cr:.1f},{cy0:.1f} Z',
            'circles': [P(69, 22), P(69, -22)], 'arc': P(89, 0), 'P': P}


def kde(points, gp, cell=2.0, sigma=4.5):
    """Gaussian-smoothed attempt density on a grid over the zone, per team game (attempts per game per 100 sq ft)."""
    xs = np.arange(RINK_X0 + cell / 2, 100, cell)
    ys = np.arange(-42.5 + cell / 2, 42.5, cell)
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    pts = np.array([(p[0], p[1]) for p in points]) if points else np.zeros((0, 2))
    d = np.zeros_like(gx)
    for x, y in pts:
        d += np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / (2 * sigma ** 2))
    d *= 100.0 / (2 * math.pi * sigma ** 2) / gp
    return xs, ys, d


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(a[i] + (b[i] - a[i]) * t):02x}' for i in range(3))


def ramp(color, tint, t):
    """Sequential one-hue ramp on the dark card: card -> team colour (t = 0.72) -> light tint (t = 1)."""
    if t <= 0.72:
        return mix(CARD, color, t / 0.72)
    return mix(color, tint, (t - 0.72) / 0.28)


def rink_svg(uid, grid, vmax, color, tint, points, s, cell=2.0):
    G = rink_geom(s)
    xs, ys, d = grid
    P = G['P']
    out = [f'<svg width="{G["W"]:.0f}" height="{G["H"] + 2:.0f}" viewBox="-1 -1 {G["W"] + 2:.1f} {G["H"] + 2:.1f}" '
           f'role="img" aria-label="shot location heat map"><defs><clipPath id="c{uid}"><path d="{G["boards"]}"/>'
           f'</clipPath><filter id="f{uid}" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur '
           f'stdDeviation="2.2"/></filter></defs><path d="{G["boards"]}" fill="{CARD}"/>'
           f'<g clip-path="url(#c{uid})"><g filter="url(#f{uid})">']
    cs = cell * s
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            t = min(1.0, d[i, j] / vmax)
            if t < 0.05:
                continue
            px, py = P(x + cell / 2, y + cell / 2)
            out.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{cs + 0.6:.1f}" height="{cs + 0.6:.1f}" '
                       f'fill="{ramp(color, tint, t ** 1.35)}"/>')
    out.append('</g>')
    gx1, gy, gx2 = G['goal']
    ln = 'stroke="#5b5b66" fill="none"'
    out.append(f'<line x1="{gx1:.1f}" x2="{gx2:.1f}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#9b3b3b" stroke-width="2"/>')
    for cx, cy in G['circles']:
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{15 * s:.1f}" {ln} stroke-width="1.5"/>'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1 * s:.1f}" fill="#5b5b66"/>')
    out.append(f'<path d="{G["crease"]}" {ln} stroke-width="1.5"/>')
    ax, ay = G['arc']
    out.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{20 * s:.1f}" fill="none" stroke="#fafafa" stroke-width="2.2" '
               f'stroke-opacity="0.9"/>')
    for p in points:
        if p[2] and p[0] >= RINK_X0:
            px, py = P(p[0], p[1])
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="#fafafa" stroke="{CARD}" stroke-width="1.2"/>')
    out.append('</g>')
    nx, ny, nw, nh = G['net']
    out.append(f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{nw:.1f}" height="{nh:.1f}" fill="#d4d4d8" rx="1.5"/>')
    # label just outside the arc at a sharp angle near the goal line (few attempts there, so no dot collisions)
    lx, ly = P(89 - 20 * math.cos(math.radians(72)), -20 * math.sin(math.radians(72)))
    out.append(f'<text x="{lx + 5:.1f}" y="{ly + 2:.1f}" class="arcl">20 ft</text>')
    out.append(f'<line x1="0" x2="{G["W"]:.1f}" y1="{G["H"]:.1f}" y2="{G["H"]:.1f}" stroke="#3d5a80" stroke-width="5"/>')
    out.append(f'<path d="{G["boards"]}" fill="none" stroke="#71717a" stroke-width="2"/></svg>')
    return ''.join(out)


CSS_B = """
.teams{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.tc{background:var(--card);border-radius:12px;padding:8px 14px 9px;border-left:5px solid var(--c)}
.tc .tn{font-size:21px} .tc .tn small{font-size:15px}
.tc .ln{font-size:15px;margin-top:3px}
.tc .chips{margin-top:5px} .tc .chip{width:32px;height:21px;font-size:12px}
.sec2{font-size:15px;font-weight:800;letter-spacing:2.5px;color:var(--ink3);text-transform:uppercase;display:flex;
justify-content:space-between;align-items:baseline}
.sec2 span{letter-spacing:0;text-transform:none;font-weight:600;font-size:14px;display:flex;align-items:center;gap:6px}
.grad{display:inline-block;width:70px;height:10px;border-radius:5px}
.gd{display:inline-block;width:9px;height:9px;border-radius:50%;background:#fafafa;margin-left:10px}
.rrow{display:grid;grid-template-columns:372px minmax(0,1fr) 372px;gap:18px;align-items:start}
.rk .rt{font-size:16px;font-weight:800;margin-bottom:4px;display:flex;justify-content:space-between;align-items:baseline}
.rk .rt small{font-size:14px;color:var(--ink2);font-weight:600}
.rk svg{display:block}
.arcl{font-size:14px;font-weight:800;fill:#fafafa;paint-order:stroke;stroke:#0c0c0f;stroke-width:4px}
.mid{display:flex;flex-direction:column;gap:6px;padding-top:2px}
.mid .who{font-size:15px;font-weight:900;letter-spacing:1.5px;text-transform:uppercase;color:var(--c);line-height:1.15}
.mid .lab{font-size:13px;color:var(--ink3);font-weight:800;letter-spacing:1px;text-transform:uppercase;margin-top:6px}
.mid .big{font-size:34px;font-weight:900;line-height:1;display:flex;align-items:center}
.mid .big i{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--c);margin-right:7px}
.mid .rk2{font-size:14px;color:var(--ink2);font-weight:700;line-height:1.25}
.mid .lg{font-size:14px;color:var(--ink2);font-weight:600;border-top:1px solid var(--line);padding-top:6px;line-height:1.3}
.mid .lg b{color:var(--ink)}
.gl .g3{font-size:13px;color:var(--ink3)}
.mid .note{font-size:13px;color:var(--ink3);line-height:1.3;margin-top:4px}
.tc .cl{white-space:nowrap}
.page{gap:8px}
.kb{display:flex;flex-direction:column;gap:6px}
.kb .key{display:grid;grid-template-columns:32px 1fr;gap:10px;align-items:start}
.kb .n{width:28px;height:28px;border-radius:50%;background:var(--ink);color:var(--surface);font-weight:900;font-size:16px;
display:flex;align-items:center;justify-content:center}
.kb .kt{font-size:17px;font-weight:800;line-height:1.2} .kb .kx{font-size:14.5px;color:var(--ink2);line-height:1.25}
.gl{font-size:15px;color:var(--ink2);line-height:1.35} .gl b{color:var(--ink)}
"""


def build_B(F, chosen, theme='dark'):
    C = ctx(F, theme)
    T, E = C['T'], F['extras']
    away, home = C['away'], C['home']
    s = RINK_W / 85
    grids, vmax = {}, 0.0
    for t in C['order']:
        for side in ('for', 'against'):
            g = kde(E['shot_map'][t][side]['points'], T[t]['season']['gp'])
            grids[(t, side)] = g
            vmax = max(vmax, float(g[2].max()))

    def team_card(t):
        r = T[t]['recent']
        return (f'<div class="tc" style="--c:{C["col"][t]}"><div class="tn">{esc(T[t]["name"])}'
                f'<small>{record_text(T[t])}</small></div><div class="chips">{chips(T[t])}'
                f'<span class="cl">last 10 <b>{r["w"]}-{r["l"]}-{r["otl"]}</b></span>'
                f'</div><div class="ln">Injury list: <span class="out">{injury_names(T[t])}</span></div></div>')

    def rink_cell(t, side, color_team, uid):
        sm = E['shot_map'][t][side]
        title = (f'{esc(short(T[t]))} attempts' if side == 'for' else f'{esc(short(T[t]))} allows')
        return (f'<div class="rk"><div class="rt"><span>{title}</span><small>{sm["n_unblocked"]} in '
                f'{T[t]["season"]["gp"]} games{", all opponents" if side == "against" else ""}</small></div>'
                + rink_svg(uid, grids[(t, side)], vmax, C['col'][color_team], C['tint'][color_team], sm['points'], s)
                + '</div>')

    def mid(att, dfn, note):
        a, d = T[att], T[dfn]
        sa, sd = E['shot_map'][att]['for'], E['shot_map'][dfn]['against']
        ra, rd = a['season_ranks']['close5_for_share'], d['season_ranks']['close5_against_share']
        lg = F['league']['close5_for_share']
        return (f'<div class="mid" style="--c:{C["col"][att]}"><div class="who">{esc(short(a))}<br>with the puck</div>'
                f'<div class="lab">From within 20 ft</div>'
                f'<div class="big" style="--c:{C["col"][att]}"><i></i>{sa["close_share"]:.1f}%</div>'
                f'<div class="rk2">{att} shoots · {ordinal(ra)} of 32</div>'
                f'<div class="big" style="--c:{C["col"][dfn]}"><i></i>{sd["close_share"]:.1f}%</div>'
                f'<div class="rk2">{dfn} allows · {ordinal(rd)} of 32<br>(1st = fewest)</div>'
                f'<div class="lg">League <b>{lg:.1f}%</b><br>{sa["goals"]} 5v5 goals for {att}, '
                f'{sd["goals"]} against {dfn} (white dots)</div>{note}</div>')

    def row(att, dfn, k, note):
        return (f'<div class="rrow">{rink_cell(att, "for", att, f"{k}a")}{mid(att, dfn, note)}'
                f'{rink_cell(dfn, "against", att, f"{k}b")}</div>')

    out_zone = sum(E['shot_map'][t][sd]['n_outside_zone'] for t in C['order'] for sd in ('for', 'against'))
    keys_html = ''.join(f'<div class="key"><div class="n">{i + 1}</div><div><div class="kt">{esc(k["title"])}</div>'
                        f'<div class="kx">{esc(k["text"])}</div></div></div>' for i, k in enumerate(chosen))
    goalies = ' &nbsp;·&nbsp; '.join(
        f'<span class="tdot" style="--c:{C["col"][t]}"></span>' + ' / '.join(goalie_bits(F, g) for g in T[t]['goalies'][:1])
        for t in C['order'])
    leg = (f'<span>brighter = more attempts per game · '
           f'<i class="grad" style="background:linear-gradient(90deg,{CARD},{C["col"][away]},{C["tint"][away]})"></i>'
           f'{away} shooting '
           f'<i class="grad" style="background:linear-gradient(90deg,{CARD},{C["col"][home]},{C["tint"][home]})"></i>'
           f'{home} shooting'
           f'<i class="gd"></i> goal</span>')
    body = (header(F, C)
            + f'<div class="teams">{team_card(away)}{team_card(home)}</div>'
            + f'<div class="sec2">5-on-5 shot map, season{leg}</div>'
            + row(away, home, 'r1', '')
            + row(home, away, 'r2', f'<div class="note">Every 5-on-5 unblocked attempt (goal, save or miss), one '
                                    f'shared scale for all four rinks; {out_zone} from outside the zone not drawn.</div>')
            + f'<div class="gl">{goalies}<br><span class="g3">Most-used goalie in the last {F["meta"]["recent_n"]}: '
              f'starts (GS) · season save % · L5 = save % in his last 5 starts · GSAx = goals saved above expected, '
              f'season</span></div>'
            + f'<div class="sec2">Keys to the game<span>facts from this season, not predictions</span></div>'
            + f'<div class="kb">{keys_html}</div>')
    return page(F, C, body, CSS_B, theme, 'B')


# ------------------------------------------------------------------------------------------------ C: tale of the tape
TAPE = [('5-on-5, season', [
    ('ff_pct', 'Unblocked attempt share (FF%)', '{:.1f}%'),
    ('xgf_pct', 'Expected goals share (xGF%)', '{:.1f}%'),
    ('gf5_pct', 'Goal share (GF%)', '{:.1f}%'),
    ('sh5_pct', 'Shooting %', '{:.1f}%'),
    ('sv5_pct', 'Save %', '{:.1f}%'),
    ('close5_for_share', 'Share of own attempts from within 20 ft', '{:.1f}%'),
    ('close5_against_share', 'Share of attempts allowed from within 20 ft', '{:.1f}%')]),
    ('Special teams, season', [
        ('pp_pct', 'Power play %', '{:.1f}%'),
        ('pp_xg_per2', 'PP expected goals per 2:00', '{:.2f}'),
        ('pp_opp_per_gp', 'Power plays drawn per game', '{:.2f}'),
        ('pk_pct', 'Penalty kill %', '{:.1f}%'),
        ('pk_xg_per2', 'PK expected goals against per 2:00', '{:.2f}'),
        ('times_sh_per_gp', 'Times short-handed per game', '{:.2f}')])]
TRACK_W = 600


def rank_track(ra, rb, ca, cb):
    """League-rank dot track: 32nd at the left, 1st at the right; one dot per team, a hairline between them."""
    W, H, pad = TRACK_W, 18, 10
    x = lambda r: pad + (W - 2 * pad) * (32 - r) / 31  # noqa: E731
    ya, yb = (H / 2 - 4, H / 2 + 4) if ra == rb else (H / 2, H / 2)
    out = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="league ranks">',
           f'<line x1="{pad}" x2="{W - pad}" y1="{H / 2}" y2="{H / 2}" stroke="var(--grid)" stroke-width="2"/>',
           f'<line x1="{x(16.5):.1f}" x2="{x(16.5):.1f}" y1="2" y2="{H - 2}" stroke="var(--axis)" stroke-width="1.5"/>',
           f'<line x1="{x(ra):.1f}" x2="{x(rb):.1f}" y1="{H / 2}" y2="{H / 2}" stroke="var(--ink3)" stroke-width="2"/>']
    for r, c, y in ((ra, ca, ya), (rb, cb, yb)):
        out.append(f'<circle cx="{x(r):.1f}" cy="{y}" r="7" fill="{c}" stroke="var(--surface)" stroke-width="2"/>')
    out.append('</svg>')
    return ''.join(out)


CSS_C = """
.corner{display:grid;grid-template-columns:minmax(0,1fr) 56px minmax(0,1fr);gap:10px;align-items:stretch}
.cc{background:var(--card);border-radius:12px;padding:9px 14px 10px;border-top:4px solid var(--c)}
.cc.l{text-align:right} .cc .nm{font-size:23px;font-weight:900;color:var(--c);display:flex;justify-content:space-between;
align-items:baseline;gap:10px} .cc.l .nm{flex-direction:row-reverse}
.cc .nm small{font-size:15px;color:var(--ink);font-weight:700}
.cc .ln{font-size:14.5px;color:var(--ink2);margin-top:3px;line-height:1.3} .cc .ln b{color:var(--ink)}
.cc .chips{margin-top:5px} .cc.l .chips{justify-content:flex-end} .cc .chip{width:31px;height:20px;font-size:12px}
.vs{display:flex;align-items:center;justify-content:center;font-size:22px;font-weight:900;color:var(--ink3)}
.tape{display:flex;flex-direction:column}
.tg{display:grid;grid-template-columns:150px minmax(0,1fr) 150px;gap:16px;align-items:center}
.tg.hd{font-size:13px;color:var(--ink3);font-weight:800;letter-spacing:1.5px;text-transform:uppercase;padding:3px 0 1px}
.tg.gh{font-size:13px;color:var(--ink);font-weight:800;padding:4px 0 2px}
.tg.hd .c{text-align:center;letter-spacing:0;text-transform:none;font-weight:600;font-size:13px;display:flex;
justify-content:space-between;padding:0 10px}
.tg.hd .r{text-align:right}
.tr{display:grid;grid-template-columns:150px minmax(0,1fr) 150px;gap:16px;align-items:center;border-top:1px solid var(--line);
padding:1px 0 1px}
.tr .v{font-size:20px;font-weight:800;color:var(--ink2);white-space:nowrap}
.tr .v.best{color:var(--ink)} .tr .v small{font-size:13px;color:var(--ink3);font-weight:700;margin:0 4px}
.tr .v.l{text-align:right} .tr .v.best.l::after,.tr .v.best.r::before{content:'';display:inline-block;width:8px;height:8px;
border-radius:50%;background:var(--c);vertical-align:3px;margin:0 6px}
.tr .m{display:flex;flex-direction:column;align-items:center}
.tr .m .lb{font-size:14px;font-weight:700;color:var(--ink2);line-height:1.05;margin-bottom:0}
.tr svg{display:block}
.hc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.hk{background:var(--card);border-radius:14px;padding:10px 14px 11px;display:flex;flex-direction:column;gap:2px;
border-top:4px solid var(--c)}
.hk .t{font-size:15px;font-weight:800;line-height:1.2;display:flex;gap:7px;align-items:baseline;min-height:36px}
.hk .t i{font-style:normal;color:var(--ink3);font-weight:900}
.hk .bnr{display:flex;align-items:baseline;gap:10px;margin-top:4px}
.hk .bn{font-size:46px;font-weight:900;line-height:1;color:var(--ink)}
.hk .rp{font-size:13px;font-weight:800;background:var(--obg);color:var(--ink);border-radius:6px;padding:2px 7px;
white-space:nowrap}
.hk .u{font-size:14px;color:var(--ink);font-weight:700;line-height:1.2}
.hk .x{font-size:12.5px;color:var(--ink2);line-height:1.3;margin-top:4px}
.strip{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.st{font-size:14px;color:var(--ink2);line-height:1.45;border-left:4px solid var(--c);padding-left:10px}
.st b{color:var(--ink);font-weight:700} .st .k{display:inline-block;width:26px;color:var(--ink3);font-weight:800;font-size:12px}
.st .p{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:block}
"""


def lines_strip(F, C, t, n_f=1):
    T = C['T']
    L = T[t]['lines']
    rows = [('F' + str(i + 1), ' – '.join(name_tag(p) for p in l['players'])) for i, l in enumerate(L['forwards'][:n_f])]
    rows.append(('D1', ' – '.join(name_tag(p) for p in L['defence'][0]['players'])))
    if L['pp_units']:
        u = L['pp_units'][0]
        gt = u['games_together']
        rows.append(('PP', ', '.join(name_tag(p) for p in u['players'])
                     + f' <span style="color:var(--ink3)">· {u["toi"]} in {gt} gm{"s" if gt != 1 else ""}</span>'))
    for g in T[t]['goalies'][:2]:
        rows.append(('G', goalie_bits(F, g)))
    return (f'<div class="st" style="--c:{C["col"][t]}">'
            + ''.join(f'<span class="p"><span class="k">{k}</span>{v}</span>' for k, v in rows) + '</div>')


def build_C(F, chosen, theme='dark'):
    C = ctx(F, theme)
    T = C['T']
    away, home = C['away'], C['home']
    ca, ch = C['col'][away], C['col'][home]

    def corner(t, side):
        r = T[t]['recent']
        return (f'<div class="cc {side}" style="--c:{C["col"][t]}"><div class="nm">{esc(T[t]["name"])}'
                f'<small>{record_text(T[t])}</small></div>'
                f'<div class="chips">{chips(T[t])}</div>'
                f'<div class="ln">Last 10 (oldest first): <b>{r["w"]}-{r["l"]}-{r["otl"]}</b>, goals {r["gf"]}-{r["ga"]}'
                f'<br>{rest_text(T[t])}</div>'
                f'<div class="ln">Injury list: <span class="out">{injury_names(T[t])}</span></div></div>')

    tape = [f'<div class="tg hd"><span class="r" style="color:{ca}">{esc(T[away]["name"])}</span>'
            f'<span class="c"><span>32nd</span><span>league rank (1st = best for the team) · middle line = 16th/17th'
            f'</span><span>1st</span></span><span style="color:{ch}">{esc(T[home]["name"])}</span></div>']
    for grp, rows in TAPE:
        tape.append(f'<div class="tg gh"><span></span><span style="text-align:center">{esc(grp)}</span><span></span></div>')
        for m, lab, fmt in rows:
            sa, sh = T[away]['season'][m], T[home]['season'][m]
            ra, rh = T[away]['season_ranks'][m], T[home]['season_ranks'][m]
            ba, bh = ra < rh, rh < ra
            tape.append(
                f'<div class="tr"><span class="v l{" best" if ba else ""}" style="--c:{ca}">'
                f'<small>{ordinal(ra)}</small>{fmt.format(sa)}</span>'
                f'<span class="m"><span class="lb">{esc(lab)}'
                f'{" (fewer = better)" if not HIGHER_BETTER[m] else ""}</span>{rank_track(ra, rh, ca, ch)}</span>'
                f'<span class="v r{" best" if bh else ""}" style="--c:{ch}">{fmt.format(sh)}'
                f'<small>{ordinal(rh)}</small></span></div>')

    cards = []
    for i, k in enumerate(chosen):
        hero = key_hero(F, k)
        if hero:
            val, unit, t, rk = hero
            cards.append(f'<div class="hk" style="--c:{C["col"][t]}"><div class="t"><i>{i + 1}</i>{esc(k["title"])}</div>'
                         f'<div class="bnr"><span class="bn">{esc(val)}</span>'
                         + (f'<span class="rp">{t} · {ordinal(rk)} of 32</span>' if rk else f'<span class="rp">{t}</span>')
                         + f'</div><div class="u">{esc(unit)}</div><div class="x">{esc(k["text"])}</div></div>')
        else:
            cards.append(f'<div class="hk"><div class="t"><i>{i + 1}</i>{esc(k["title"])}</div>'
                         f'<div class="x">{esc(k["text"])}</div></div>')
    body = (header(F, C)
            + f'<div class="corner">{corner(away, "l")}<div class="vs">VS</div>{corner(home, "r")}</div>'
            + '<div><div class="sec">Tale of the tape<span>dot = league rank of 32 · brighter value = the better '
              'rank of the two</span></div>'
            + f'<div class="tape">{"".join(tape)}</div></div>'
            + '<div><div class="sec">Keys to the game<span>facts from this season, not predictions</span></div>'
            + f'<div class="hc">{"".join(cards)}</div></div>'
            + f'<div><div class="sec">Lines, pairs, goalies<span>F1/D1 last game · PP last {F["meta"]["lines_games"]} '
              f'games · G: starts in last {F["meta"]["recent_n"]}, season sv%, last 5 starts sv%, GSAx</span></div>'
            + f'<div class="strip">{lines_strip(F, C, away)}{lines_strip(F, C, home)}</div></div>')
    return page(F, C, body, CSS_C, theme, 'C')


# ------------------------------------------------------------------------------------------------ D: coach's card
STRIP_W = 870


def nice_ticks(lo, hi, n=5):
    span = hi - lo
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    t0 = math.ceil(lo / step) * step
    out = []
    t = t0
    while t <= hi + 1e-9:
        out.append(round(t, 6))
        t += step
    return out, step


def league_strip(values, hi_team, color, fmt, league_val, higher_better, label_txt, rank):
    """All 32 teams as dots on one value axis (emphasis: the highlighted team in its colour, the rest grey)."""
    W, pad, r = STRIP_W, 14, 6.5
    vals = list(values.values())
    lo, hi = min(vals), max(vals)
    span = hi - lo
    lo, hi = lo - span * 0.04, hi + span * 0.04
    x = lambda v: pad + (W - 2 * pad) * (v - lo) / (hi - lo)  # noqa: E731
    # 1-D dodge: highlighted team in lane 0 first, then the rest in the nearest free lane (0, -1, +1, -2, ...)
    lanes = {}
    placed = []
    order = [hi_team] + sorted((t for t in values if t != hi_team), key=lambda t: values[t])
    for t in order:
        for k in (0, -1, 1, -2, 2, -3, 3):
            if all(abs(x(values[t]) - px) >= 2 * r + 1.5 for px, lk in placed if lk == k):
                lanes[t] = k
                placed.append((x(values[t]), k))
                break
    nl = max(abs(k) for k in lanes.values())
    top = 22
    cy = top + (nl + 0.5) * (2 * r + 1.5)
    H = int(cy + (nl + 0.5) * (2 * r + 1.5) + 20)
    ticks, step = nice_ticks(lo, hi, 6)
    dec = 0 if step >= 1 else (1 if step >= 0.1 else 2)
    out = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label_txt)}">']
    out.append(f'<line x1="{pad}" x2="{W - pad}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="var(--grid)" stroke-width="1.5"/>')
    lx = x(league_val)
    for t in ticks:
        if abs(x(t) - lx) > 70:
            out.append(f'<text x="{x(t):.1f}" y="{H - 3}" text-anchor="middle" class="tk">{t:.{dec}f}'
                       f'{"%" if fmt.endswith("%") else ""}</text>')
    out.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{top - 4}" y2="{H - 18}" stroke="var(--axis)" stroke-width="2"/>')
    for t in order[::-1]:
        if t == hi_team:
            continue
        yy = cy + lanes[t] * (2 * r + 1.5)
        out.append(f'<circle cx="{x(values[t]):.1f}" cy="{yy:.1f}" r="{r}" fill="#52525b" fill-opacity="0.85"/>')
    hx = x(values[hi_team])
    out.append(f'<circle cx="{hx:.1f}" cy="{cy:.1f}" r="{r + 3}" fill="{color}" stroke="var(--surface)" stroke-width="2.5"/>')
    lab = f'{hi_team} {fmt.format(values[hi_team])} · {ordinal(rank)}'
    anchor = 'start' if hx < W * 0.5 else 'end'
    out.append(f'<text x="{hx + (-8 if anchor == "start" else 8):.1f}" y="{top - 7}" text-anchor="{anchor}" class="hl">'
               f'{esc(lab)}</text>')
    out.append(f'<line x1="{hx:.1f}" x2="{hx:.1f}" y1="{top - 3}" y2="{cy - r - 3:.1f}" stroke="{color}" stroke-width="2"/>')
    # league label sits on the tick row, centred on its line (ticks too close to it are dropped above)
    out.append(f'<text x="{lx:.1f}" y="{H - 3}" text-anchor="middle" class="lgt">league {fmt.format(league_val)}</text>')
    out.append('</svg>')
    return ''.join(out)


CSS_D = """
.kd{display:grid;grid-template-columns:70px minmax(0,1fr);gap:12px;border-top:1px solid var(--line);padding-top:18px}
.kd:first-of-type{border-top:none;padding-top:8px}
.kd .num{font-size:68px;font-weight:900;color:var(--ink3);line-height:.9}
.kd .tt{font-size:32px;font-weight:900;line-height:1.1}
.kd .tx{font-size:18px;color:var(--ink2);line-height:1.32;margin-top:6px}
.kd .sl{font-size:13px;font-weight:800;color:var(--ink3);letter-spacing:1.2px;text-transform:uppercase;margin-top:8px;
display:flex;justify-content:space-between;width:870px}
.kd svg{display:block;margin-top:2px}
.tk{font-size:12.5px;fill:var(--ink3);font-weight:600} .hl{font-size:16px;font-weight:800;fill:var(--ink)}
.lgt{font-size:13px;fill:var(--ink2);font-weight:700} .bt{font-size:12.5px;fill:var(--ink3);font-weight:800}
.ice{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.ic{background:var(--card);border-radius:12px;padding:9px 14px 10px;border-top:4px solid var(--c)}
.ic .h{font-size:15px;color:var(--ink2);font-weight:600;margin-bottom:3px} .ic .h b{color:var(--ink);font-size:17px}
.ic .lr{font-size:15px} .ic .lr .t small{font-size:12.5px;color:var(--ink3);font-weight:700}
.ic .inj{font-size:14px;color:var(--ink2);margin-top:4px;line-height:1.3}
"""


def build_D(F, chosen, theme='dark'):
    C = ctx(F, theme)
    T, E = C['T'], F['extras']
    away, home = C['away'], C['home']
    role = {'opp': F['meta']['opp'], 'team': F['meta']['team']}
    blocks = []
    for i, k in enumerate(chosen):
        spec = KEY_SPEC.get(k['category'])
        strips = ''
        if spec:
            for m, rl, lab in spec['strips'][:1]:      # one mini-chart per key: a 30-second read
                t = role[rl]
                f2 = '{:.1f}%' if m.endswith(('pct', 'share')) else '{:.2f}'
                values = {tm: v[m] for tm, v in E['league_table'].items()}
                strips += (f'<div class="sl"><span>{esc(lab)}, all 32 teams</span>'
                           f'<span>{"better →" if HIGHER_BETTER[m] else "← better"}</span></div>'
                           + league_strip(values, t, C['col'][t], f2, F['league'][m], HIGHER_BETTER[m], lab,
                                          T[t]['season_ranks'][m]))
        blocks.append(f'<div class="kd"><div class="num">{i + 1}</div><div><div class="tt">{esc(k["title"])}</div>'
                      f'<div class="tx">{esc(k["text"])}</div>{strips}</div></div>')

    def ice(t):
        L = T[t]['lines']
        lg = [f for f in T[t]['recent']['form'] if f['game_id'] == L['last_game']]
        lg_txt = f"{fdate(lg[0]['date'])} {'vs' if lg[0]['home'] else 'at'} {lg[0]['opp']}" if lg else str(L['last_game'])

        def row(k, names, tm=''):
            return (f'<div class="lr"><span class="k">{k}</span><span class="p">{names}</span>'
                    f'<span class="t">{tm}</span></div>')
        rows = [row(f'F{j + 1}', ' – '.join(name_tag(p) for p in l['players']), l['toi'])
                for j, l in enumerate(L['forwards'][:2])]
        rows += [row(f'D{j + 1}', ' – '.join(name_tag(p) for p in l['players']), l['toi'])
                 for j, l in enumerate(L['defence'][:2])]
        if L['pp_units']:
            u = L['pp_units'][0]
            gt = u['games_together']
            rows.append(row('PP', ', '.join(name_tag(p) for p in u['players']),
                            f'{u["toi"]} <small>in {gt} gm{"s" if gt != 1 else ""}</small>'))
        for g in T[t]['goalies'][:2]:
            rows.append(f'<div class="lr gr"><span class="k">G</span><span class="p">{goalie_bits(F, g)}</span>'
                        f'<span class="t">{fdate(g["last_start"]) if g["last_start"] else "-"}</span></div>')
        r = T[t]['recent']
        return (f'<div class="ic lines" style="--c:{C["col"][t]}"><div class="h"><b>{esc(T[t]["name"])}</b> · '
                f'{record_text(T[t])} · last 10 {r["w"]}-{r["l"]}-{r["otl"]}</div>'
                f'<div class="h">Last game {lg_txt} · 5v5 time together · PP: last {F["meta"]["lines_games"]} '
                f'games</div>{"".join(rows)}'
                f'<div class="inj">Injury list: <span class="out">{injury_names(T[t])}</span></div></div>')

    body = (header(F, C)
            + '<div class="sec">Three things to know<span>facts from this season, not predictions · '
              'grey dots = the other 31 teams, line = league average</span></div>'
            + ''.join(blocks)
            + f'<div><div class="sec">Who is on the ice<span>G: starts in last {F["meta"]["recent_n"]} · season sv% · '
              f'last 5 starts sv% · GSAx · last start</span></div>'
            + f'<div class="ice">{ice(away)}{ice(home)}</div></div>')
    return page(F, C, body, CSS_D, theme, 'D')


BUILDERS = {'B': build_B, 'C': build_C, 'D': build_D}


def build(F, chosen, template, theme='dark'):
    return BUILDERS[template](F, chosen, theme)
