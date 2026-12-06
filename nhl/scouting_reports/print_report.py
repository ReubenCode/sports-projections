"""Template P: the print-first pre-scout. Two US Letter pages (816 x 1056 CSS px each), light only, built for a
black-and-white laser printer and a tablet.

  page 1  coach summary: header strip (last 5 + 5-on-5 trend), three keys, lines and pairs with zone starts,
          goalie snapshot, players to know, injuries
  page 2  detail: opposing goalie goals-against by location, power play / penalty kill units with chances per 2:00,
          faceoffs by center / zone / dot, 5-on-5 shot maps for and against, matchup notes

Design rules (the print design spec (available on request)): white paper, ink type, hairline rules instead of
cards, agate tables (three horizontal rules, no verticals, no zebra), IBM Plex Sans with tabular numbers, Source Serif 4
for the title and the keys, line-art half rinks, one grey ramp for density, every number with its sample.
No model output or win probabilities: facts from this season only.
"""
import datetime as dt
import html
import math
import os

from keys import ordinal

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 816, 1056          # US Letter at 96 CSS px per inch


def esc(s):
    return html.escape(str(s))


def fdate(s, fmt='%b %-d'):
    return dt.date.fromisoformat(s).strftime(fmt)


def pct1(x):
    return f'{x:.1f}'


def sv3(x):
    return f'{x:.3f}'.lstrip('0') if x is not None else '-'


def wl(w, n):
    """win % with the sample: '58 <n>211</n>'"""
    if not n:
        return '<span class="na">-</span>'
    return f'{100 * w / n:.0f}<span class="n">{n}</span>'


def mmss(sec):
    sec = int(round(sec))
    return f'{sec // 60}:{sec % 60:02d}'


def et_from_utc(s):
    t = dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc)
    return (t - dt.timedelta(hours=5)).strftime('%b %-d, %-I:%M %p ET')


# ---------------------------------------------------------------------------------------------------- rink line art
# Offensive half-zone, attack UP the page. Feet: x = 25 (blue line) .. 100 (end boards), y = -42.5 .. 42.5.
# Page: left edge = shooter's LEFT (y = +42.5), as he faces the net he attacks.

class Rink:
    def __init__(self, width, pad=4):
        self.k = (width - 2 * pad) / 85.0
        self.pad = pad
        self.w = width
        self.h = 2 * pad + 75 * self.k

    def P(self, x, y):
        return self.pad + (42.5 - y) * self.k, self.pad + (100 - x) * self.k

    def boards(self):
        P, r = self.P, 28 * self.k
        x0, y0 = P(25, 42.5)
        x1, _ = P(25, -42.5)
        _, ytop = P(100, 0)
        return (f'M{x0:.1f},{y0:.1f} L{x0:.1f},{ytop + r:.1f} A{r:.1f},{r:.1f} 0 0 1 {x0 + r:.1f},{ytop:.1f} '
                f'L{x1 - r:.1f},{ytop:.1f} A{r:.1f},{r:.1f} 0 0 1 {x1:.1f},{ytop + r:.1f} L{x1:.1f},{y0:.1f}')

    def lines(self):
        k, P = self.k, self.P
        out = []
        st = 'fill="none" stroke="#8a8a8a" stroke-width="0.7"'
        r = 28 * k
        x0, y0 = P(25, 42.5)
        x1, _ = P(25, -42.5)
        _, ytop = P(100, 0)
        # boards: straight sides, rounded corners (28 ft radius), end boards
        out.append(f'<path d="{self.boards()}" {st}/>')
        # blue line (heavier), goal line (clipped by the corner curve)
        out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y0:.1f}" stroke="#555" stroke-width="1.6"/>')
        gy = P(89, 0)[1]
        dy = (ytop + r) - gy
        dx = r - math.sqrt(max(r * r - dy * dy, 0))
        out.append(f'<line x1="{x0 + dx:.1f}" y1="{gy:.1f}" x2="{x1 - dx:.1f}" y2="{gy:.1f}" {st}/>')
        # crease (6 ft semicircle) and net (4 x 6 ft behind the line)
        cx, cy = P(89, 0)
        out.append(f'<path d="M{cx - 6 * k:.1f},{cy:.1f} A{6 * k:.1f},{6 * k:.1f} 0 0 0 {cx + 6 * k:.1f},{cy:.1f}" {st}/>')
        nx, ny = P(93, 3)
        out.append(f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{6 * k:.1f}" height="{4 * k:.1f}" {st}/>')
        # faceoff circles + dots
        for yy in (22, -22):
            fx, fy = P(69, yy)
            out.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{15 * k:.1f}" {st}/>')
            out.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{1 * k:.1f}" fill="#8a8a8a"/>')
        # 20-ft arc around the net = "inner slot" (dashed): the report's close-range definition
        a0 = P(89 - 20, 0)
        pts = []
        for i in range(0, 181, 6):
            t = math.radians(i)
            px, py = P(89 - 20 * math.sin(t), 20 * math.cos(t))
            pts.append(f'{px:.1f},{py:.1f}')
        out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#111" stroke-width="0.8" '
                   f'stroke-dasharray="2.5 2"/>')
        del a0
        return out


def rink_dots(points, width, label_l=True):
    """Goals as solid ink dots on line art."""
    R = Rink(width)
    out = [f'<svg width="{R.w:.0f}" height="{R.h:.0f}" viewBox="0 0 {R.w:.1f} {R.h:.1f}" role="img">']
    out += R.lines()
    off = 0
    for x, y in points:
        if x < 25:
            off += 1
            continue
        px, py = R.P(x, y)
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.6" fill="#111" stroke="#fff" stroke-width="0.8"/>')
    out.append('</svg>')
    return '\n'.join(out), off


SIDES = '<div class="sides"><span>shooter\'s left</span><span>blue line</span><span>right</span></div>'


HEX_FT = 4.0
RAMP = ['#e6e6e6', '#c8c8c8', '#969696', '#5e5e5e', '#1e1e1e']   # light -> ink, holds in greyscale


def hexbin(points, gp):
    """Pointy-top hexes (side HEX_FT feet) laid out in page orientation: u = -y (across), v = 100 - x (down).
    Returns {(q, r): (x, y, attempts per game)} for zone attempts (x >= 25), centres back in rink feet."""
    s = HEX_FT
    cnt = {}
    for x, y, _g in points:
        if x < 25:
            continue
        u, v = -y, 100 - x
        fq = (math.sqrt(3) / 3 * u - v / 3) / s
        fr = (2 / 3 * v) / s
        fs = -fq - fr
        q, r, z = round(fq), round(fr), round(fs)
        dq, dr, dz = abs(q - fq), abs(r - fr), abs(z - fs)
        if dq > dr and dq > dz:
            q = -r - z
        elif dr > dz:
            r = -q - z
        cnt[(q, r)] = cnt.get((q, r), 0) + 1
    out = {}
    for (q, r), n in cnt.items():
        u = s * math.sqrt(3) * (q + r / 2)
        v = s * 1.5 * r
        out[(q, r)] = (100 - v, -u, n / gp)
    return out


def ramp_bins(vmax):
    return [vmax * f for f in (0.2, 0.4, 0.6, 0.8)]


def rink_hex(points, gp, width, bins, uid):
    R = Rink(width)
    hx = hexbin(points, gp)
    out = [f'<svg width="{R.w:.0f}" height="{R.h:.0f}" viewBox="0 0 {R.w:.1f} {R.h:.1f}" role="img">',
           f'<clipPath id="c{uid}"><path d="{R.boards()} Z"/></clipPath><g clip-path="url(#c{uid})">']
    s = HEX_FT * R.k
    for (q, r), (x, y, v) in hx.items():
        i = sum(v > b for b in bins)
        px, py = R.P(x, y)
        pts = ' '.join(f'{px + s * math.cos(math.radians(a)):.1f},{py + s * math.sin(math.radians(a)):.1f}'
                       for a in range(-30, 330, 60))
        out.append(f'<polygon points="{pts}" fill="{RAMP[i]}" stroke="#fff" stroke-width="0.6"/>')
    out.append('</g>')
    out += R.lines()
    out.append('</svg>')
    return '\n'.join(out)


def ramp_legend(bins, tail=''):
    labs = [f'&lt;{bins[0]:.2f}'] + [f'{a:.2f}-{b:.2f}' for a, b in zip(bins, bins[1:])] + [f'&gt;{bins[-1]:.2f}']
    cells = ''.join(f'<span class="sw" style="background:{c}"></span><span class="swl">{l}</span>'
                    for c, l in zip(RAMP, labs))
    return f'<div class="legend">attempts per game in each 4-ft cell: {cells}<span class="swl">{tail}</span></div>'


# ---------------------------------------------------------------------------------------------------------- pages
CSS = """
@page { size: 8.5in 11in; margin: 0 }
* { box-sizing: border-box; margin: 0; padding: 0 }
html, body { background: #fff; color: #111; }
body { font-family: 'IBM Plex Sans', sans-serif; font-size: 11.5px; line-height: 1.35;
       font-feature-settings: 'tnum' 1, 'lnum' 1; -webkit-print-color-adjust: exact; print-color-adjust: exact }
.page { width: 816px; height: 1056px; padding: 38px 48px 36px; position: relative; overflow: hidden;
        page-break-after: always; break-after: page; display: flex; flex-direction: column }
.page:last-child { page-break-after: auto; break-after: auto }
.mast { display: flex; justify-content: space-between; align-items: baseline; font-size: 10px; letter-spacing: .08em;
        text-transform: uppercase; color: #555; font-weight: 500 }
h1 { font-family: 'Source Serif 4', serif; font-weight: 600; font-size: 27px; line-height: 1.15; margin-top: 3px;
     letter-spacing: -.005em }
.sub { color: #333; font-size: 11.5px; margin-top: 2px }
.rule2 { border-top: 2.5px solid #111; margin-top: 7px }
.rule1 { border-top: 0.75px solid #111 }
.hair { border-top: 0.6px solid #bdbdbd }
h2 { font-size: 11.5px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; margin: 0 0 4px;
     display: flex; justify-content: space-between; align-items: baseline; gap: 10px }
h2 .q { font-weight: 400; text-transform: none; letter-spacing: 0; color: #555; font-size: 10.5px; white-space: nowrap }
.sec { padding-top: 6px; margin-top: 8px; border-top: 0.75px solid #111 }
.sides { display: flex; justify-content: space-between; font-size: 9.5px; color: #444; margin-top: 1px }
.find { font-size: 11.5px; margin: -1px 0 5px; color: #111 }
.find b { font-weight: 700 }
table { border-collapse: collapse; width: 100% }
th { font-size: 9.5px; font-weight: 500; text-transform: uppercase; letter-spacing: .04em; color: #555;
     text-align: right; padding: 3px 0 3px 8px; border-bottom: 0.6px solid #111; vertical-align: bottom;
     white-space: nowrap }
td { text-align: right; padding: 1.8px 0 1.8px 8px; white-space: nowrap; vertical-align: baseline }
th:first-child, td:first-child { padding-left: 0 }
th.l, td.l { text-align: left }
table.ag { border-top: 1px solid #111; border-bottom: 1px solid #111 }
tr.grp td { border-top: 0.6px solid #bdbdbd }
td.lab { font-size: 9.5px; letter-spacing: .06em; color: #555; text-transform: uppercase; width: 30px }
.n { color: #4a4a4a; font-size: 9.5px; margin-left: 3px }
.na { color: #999 }
.g { color: #444 }
.sm { font-size: 10px; color: #555 }
b, .b { font-weight: 700 }
.keys { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0 22px }
.key { font-family: 'Source Serif 4', serif; font-size: 13.5px; line-height: 1.38 }
.key .kh { font-weight: 700; font-size: 14px; line-height: 1.25; margin-bottom: 3px; display: block }
.key .kn { font-family: 'IBM Plex Sans', sans-serif; font-weight: 700; margin-right: 4px }
.cols { display: grid; gap: 0 26px }
.foot { margin-top: auto; padding-top: 6px; border-top: 0.6px solid #bdbdbd; font-size: 9.5px; color: #555;
        line-height: 1.38; display: flex; gap: 18px; justify-content: space-between }
.foot .pg { white-space: nowrap; text-align: right }
.res { font-weight: 400 } .res.W { font-weight: 700 }
.legend { font-size: 9.5px; color: #555; display: flex; align-items: center; flex-wrap: wrap; gap: 2px 0; margin-top: 3px }
.sw { display: inline-block; width: 11px; height: 9px; margin: 0 3px 0 8px; border: 0.5px solid #999 }
.swl { white-space: nowrap }
svg text.rk { font: 9px 'IBM Plex Sans', sans-serif; fill: #555 }
.mapcap { font-size: 10.5px; margin-top: 2px; line-height: 1.3 }
.mapcap b { font-weight: 700 }
.note { font-size: 10.5px; color: #333; line-height: 1.38 }
.inj { font-size: 11px; line-height: 1.45 }
.inj .st { font-size: 9.5px; font-weight: 700; letter-spacing: .06em }
"""


def head(F, page_no, n_pages, compact=False):
    g, T = F['game'], F['teams']
    away, home = g['away'], g['home']
    title = f"{T[away]['place']} {T[away]['name']} at {T[home]['place']} {T[home]['name']}"
    when = dt.date.fromisoformat(g['date']).strftime('%A, %B %-d, %Y')
    if compact:
        return (f'<div class="mast"><span>Opponent scouting report &middot; {esc(away)} at {esc(home)}, '
                f'{fdate(g["date"])} &middot; detail</span><span>Data through {fdate(F["meta"]["through"])} '
                f'&middot; page {page_no} of {n_pages}</span></div><div class="rule1" style="margin-top:5px"></div>')
    h = F['h2h']
    team = F['meta']['team']
    series = '; '.join(
        f"{team} {'won' if x['res_for_team'] == 'W' else 'lost'} {max(x['team_score'], x['opp_score'])}-"
        f"{min(x['team_score'], x['opp_score'])} at {x['home']} ({fdate(x['date'])})" for x in h) or 'first meeting'
    return (f'<div class="mast"><span>Opponent scouting report</span><span>Data through '
            f'{fdate(F["meta"]["through"], "%B %-d")} &middot; page {page_no} of {n_pages}</span></div>'
            f'<h1>{esc(title)}</h1>'
            f'<div class="sub">{when} &middot; {esc(g["start_et"])} &middot; {esc(g["venue"])} &middot; '
            f'Season series: {esc(series)}</div><div class="rule2"></div>')


def strip_table(F, P):
    opp, team = F['meta']['opp'], F['meta']['team']
    T = F['teams']
    rows = []
    for t in (opp, team):
        S = P['last5'][t]
        rec = T[t]['record']
        rk = T[t]['season_ranks']
        se = T[t]['season']
        cells_r = ''.join(f'<td><span class="res {g["res"]}">{"OTL" if g["res"] == "OTL" else g["res"]} {g["gf"]}-{g["ga"]}'
                          f'</span><span class="n">{"v" if g["home"] else "@"} {g["opp"]}</span></td>' for g in S['games'])
        cells_x = ''.join(f'<td>{g["xgf_pct"]:.0f}</td>' for g in S['games'])
        rows.append(
            f'<tr class="grp"><td class="l"><b>{t}</b></td>'
            f'<td class="l sm">result</td>{cells_r}'
            f'<td><b>{S["w"]}-{S["l"]}-{S["otl"]}</b></td><td>{rec["w"]}-{rec["l"]}-{rec["otl"]}</td></tr>'
            f'<tr><td class="l sm">{rec["pts"]} pts, {ordinal(rec["standings_api"]["div_seq"])} '
            f'{esc(rec["standings_api"]["division"])}</td><td class="l sm">5v5 xG share %</td>{cells_x}'
            f'<td><b>{S["xgf_pct"]:.1f}</b></td><td>{se["xgf_pct"]:.1f}<span class="n">{ordinal(rk["xgf_pct"])}</span></td></tr>')
    return ('<table class="ag strip"><thead><tr><th class="l">Team</th><th class="l"></th>'
            '<th colspan="5" style="text-align:center">Last five games, oldest to most recent (score, opponent)</th>'
            '<th>Last 5</th><th>Season</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')


def keys_html(F):
    out = []
    for i, k in enumerate(F['keys']['shown'], 1):
        out.append(f'<div class="key"><span class="kh"><span class="kn">{i}.</span>{esc(k["title"])}</span>'
                   f'{esc(k["text"])}</div>')
    return '<div class="keys">' + ''.join(out) + '</div>'


def lines_table(F, P):
    opp = F['meta']['opp']
    L = F['teams'][opp]['lines']
    Z = P['zone_starts']
    lg = L['last_game']
    last = next(f for f in F['teams'][opp]['recent']['form'] if f['game_id'] == lg)
    rows = []

    def names(u):
        return ' &ndash; '.join(esc(p['name']) + ('<sup>&dagger;</sup>' if p['injury_status'] else '')
                                for p in u['players'])

    def zcells(z):
        n = sum(z.values())
        return (f'<td>{z.get("O", 0)}</td><td>{z.get("N", 0)}</td><td>{z.get("D", 0)}</td>'
                f'<td>{100 * z.get("O", 0) / (z.get("O", 0) + z.get("D", 0)):.0f}<span class="n">{z.get("O", 0) + z.get("D", 0)}</span></td>'
                if n and (z.get('O', 0) + z.get('D', 0)) else
                f'<td>{z.get("O", 0)}</td><td>{z.get("N", 0)}</td><td>{z.get("D", 0)}</td><td class="na">-</td>')
    for kind, lst, zl, lab in (('F', L['forwards'], Z['forwards'], 'F'), ('D', L['defence'], Z['defence'], 'D')):
        for i, u in enumerate(lst):
            cls = ' class="grp"' if i == 0 and kind == 'D' else ''
            rows.append(f'<tr{cls}><td class="lab l">{lab}{i + 1}</td><td class="l">{names(u)}</td>'
                        f'<td><b>{u["toi"]}</b></td><td>{u["toi_window"]}</td><td>{u["games_together"]}</td>'
                        + zcells(zl[i]) + '</tr>')
    hdr = ('<table class="ag"><thead><tr><th class="l"></th><th class="l">Forward lines (L-C-R) and D pairs, '
           f'{"v" if last["home"] else "@"} {last["opp"]} {fdate(last["date"])}</th>'
           f'<th>5v5 TOI<br>{fdate(last["date"])}</th><th>5v5 TOI<br>last 5 GP</th><th>Games<br>together</th>'
           '<th>OZ<br>starts</th><th>NZ</th><th>DZ</th><th>OZ %<br>of O+D</th></tr></thead><tbody>')
    return hdr + ''.join(rows) + '</tbody></table>'


def goalie_table(F, P):
    opp = F['meta']['opp']
    G = F['teams'][opp]['goalies']
    PG = {g['player_id']: g for g in P['goalies']['goalies']}
    rows = []
    for g in G:
        pg = PG[g['player_id']]
        inner = pg['zones']['inner']
        rows.append(f'<tr><td class="l"><b>{esc(g["name"])}</b> <span class="g">catches {pg["catches"]}</span></td>'
                    f'<td>{g["starts"]}</td><td>{g["starts_last_n_team_games"]}</td><td>{fdate(g["last_start"])}</td>'
                    f'<td><b>{sv3(g["sv_pct"])}</b><span class="n">{g["sa"]}</span></td>'
                    f'<td>{sv3(g["last5_sv_pct"])}</td><td>{g["gsax"]:+.1f}</td>'
                    f'<td>{sv3(inner["sv_pct"])}<span class="n">{inner["sog"]}</span></td></tr>')
    lz = P['goalies']['league_zones']['inner']
    return ('<table class="ag"><thead><tr><th class="l">Goalie</th><th>Starts</th><th>Of last<br>10 GP</th>'
            '<th>Last<br>start</th><th>Save %<br>shots</th><th>Sv % last<br>5 starts</th><th>GSAx</th>'
            '<th>Inner slot<br>sv % / shots</th></tr></thead><tbody>' + ''.join(rows)
            + f'<tr class="grp"><td class="l g">League, all goalies</td><td></td><td></td><td></td>'
              f'<td class="g">{sv3(P["goalies"]["league_sv_pct"])}</td><td></td><td class="g">0.0</td>'
              f'<td class="g">{sv3(lz["sv_pct"])}</td></tr></tbody></table>')


def players_table(F, P):
    rows = []
    for p in P['key_players']:
        rows.append(f'<tr><td class="l"><b>{esc(p["full"])}</b></td><td class="l">{p["pos"]}</td><td class="l">{p["shoots"]}</td>'
                    f'<td>{p["gp"]}</td><td>{p["g"]}</td><td>{p["a"]}</td><td><b>{p["pts"]}</b></td><td>{p["pts5"]}</td>'
                    f'<td>{p["ppp"]}</td><td>{p["sog"]}</td><td>{p["pts_l5"]}</td></tr>')
    return ('<table class="ag"><thead><tr><th class="l">Player</th><th class="l">Pos</th><th class="l">Sh</th>'
            '<th>GP</th><th>G</th><th>A</th><th>P</th><th>5v5 P</th><th>PP P</th><th>SOG</th><th>P last 5</th>'
            '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')


def injuries_html(F):
    opp, team = F['meta']['opp'], F['meta']['team']
    T = F['teams']
    when = et_from_utc(F['meta']['injuries_fetched_utc'])
    out = []
    oi = T[opp]['injuries']
    miss = T[opp]['lines']['missed_last_game']
    lg = T[opp]['lines']['last_game']
    last = next(f for f in T[opp]['recent']['form'] if f['game_id'] == lg)
    if oi:
        out.append(f'<div><b>{opp}</b>: ' + '; '.join(f'{esc(i["name"])} <span class="st">{esc(i["status"]).upper()}</span>'
                                                       for i in oi) + '</div>')
    else:
        out.append(f'<div><b>{opp}</b>: no players on the ESPN injury list.')
    if miss:
        out[-1] += (f' Dressed in the last 5 games but not {fdate(last["date"])}: '
                    + ', '.join(esc(m['full']) + (f' ({m["injury_status"]})' if m['injury_status'] else '') for m in miss)
                    + (' &mdash; no reason listed.' if not any(m['injury_status'] for m in miss) else '.'))
    out[-1] += '</div>'
    grp = {}
    for i in T[team]['injuries']:
        grp.setdefault(i['status'], []).append(i['name'])
    out.append(f'<div><b>{team}</b> (our lineup): ' + '; '.join(
        f'<span class="st">{esc(s).upper()}</span> {", ".join(esc(n) for n in ns)}' for s, ns in grp.items()) + '.</div>')
    return (f'<div class="inj">{"".join(out)}<div class="sm" style="margin-top:2px">Source: ESPN NHL injury list, '
            f'read {when}. Not confirmed by either club.'
            + (' &dagger; = on the list.' if any(p['injury_status'] for u in T[opp]['lines']['forwards']
                                                 + T[opp]['lines']['defence'] for p in u['players']) else '')
            + '</div></div>')


def footer(F, page_no, n_pages, extra='', short=False):
    T = F['teams']
    order = [F['game']['away'], F['game']['home']]
    gp = ', '.join(f"{a} {T[a]['season']['gp']} GP" for a in order)
    txt = (f"Facts from this season, not predictions. Public NHL data through {fdate(F['meta']['through'])} ({gp}): "
           "play-by-play, shift charts (NHL API + official HTML time-on-ice reports), NHL stats API, NHL rosters. "
           "xG = our public play-by-play shot model, scaled so league xG = league goals this season; GSAx = xG faced "
           "minus goals allowed. Ranks of 32, 1st = best. 5v5 = five skaters a side, both goalies in. " + extra)
    if short:
        txt = f"Facts from this season, not predictions; sources and definitions as page 1. {extra}"
    return (f'<div class="foot"><div>{txt}</div><div class="pg">sports-projections<br>page {page_no} of {n_pages}'
            f'</div></div>')


def page1(F, P):
    opp, team = F['meta']['opp'], F['meta']['team']
    T = F['teams']
    S = P['last5'][opp]
    lg = T[opp]['lines']
    tg = [g for g in T[opp]['goalies']]
    G0, G1 = tg[0], tg[1]
    gl_note = (f'{G0["name"].split()[-1]} started {G0["starts_last_n_team_games"]} and {G1["name"].split()[-1]} '
               f'{G1["starts_last_n_team_games"]} of {opp}\'s last 10; {G1["name"].split()[-1] if G1["last_start"] > G0["last_start"] else G0["name"].split()[-1]} '
               f'had the most recent start ({fdate(max(G0["last_start"], G1["last_start"]))}). Starter not announced; '
               'goals-against map on page 2.')
    fwd = lg['forwards'][0]
    last_d = next(f for f in T[opp]['recent']['form'] if f['game_id'] == lg['last_game'])['date']
    zs1 = P['zone_starts']['forwards'][0]
    body = [head(F, 1, 2),
            '<div class="sec" style="border-top:0;margin-top:6px;padding-top:4px">'
            f'<h2>Last five games <span class="q">5v5 xG share = share of the game\'s 5-on-5 expected goals; 50 = even</span></h2>'
            + strip_table(F, P)
            + f'<div class="note" style="margin-top:3px">Both teams also play {fdate(T[opp]["rest"]["last_game_date"])} '
              f'({opp} {"v" if T[opp]["rest"]["last_home"] else "at"} {T[opp]["rest"]["last_opp"]}, {team} '
              f'{"v" if T[team]["rest"]["last_home"] else "at"} {T[team]["rest"]["last_opp"]}), not in this data. '
              f'One day off for each before this game.</div></div>',
            '<div class="sec"><h2>Keys to the game <span class="q">each tied to a season number with its sample</span></h2>'
            + keys_html(F) + '</div>',
            f'<div class="sec"><h2>{opp} lines and pairs <span class="q">from shift charts; zone starts = 5v5 faceoffs '
            f'with the whole unit on the ice, last 5 games</span></h2>'
            + lines_table(F, P)
            + f'<div class="note" style="margin-top:4px">Top line {" &ndash; ".join(p["name"] for p in fwd["players"])}: '
              f'together in all {fwd["games_together"]} of the last 5 games ({fwd["toi_window"]} at 5v5), '
              f'{zs1.get("O", 0)} offensive-zone and {zs1.get("D", 0)} defensive-zone starts.<br>'
              f'Points leaders who dressed {fdate(last_d)}: ' + ', '.join(
                  f'{p["name"]}&nbsp;{p["pts"]}&nbsp;({p["g"]}&nbsp;G, {p["ppp"]}&nbsp;PP)'
                  for p in P['key_players'])
            + '.</div></div>',
            '<div class="cols" style="grid-template-columns: 1fr; ">'
            f'<div class="sec"><h2>{opp} goalies <span class="q">save % and shots: NHL stats; inner slot = within 20 ft; '
            f'all strengths, no empty net</span></h2>' + goalie_table(F, P)
            + f'<div class="note" style="margin-top:4px">{gl_note}</div></div></div>',
            '<div class="sec"><h2>Injuries and lineup <span class="q">source and time stamp below</span></h2>'
            + injuries_html(F) + '</div>',
            footer(F, 1, 2, 'Lines = most recent game, greedy by 5v5 time together (no player twice); TOI '
                   'together counts 5v5 seconds with exactly 3 F and 2 D on the ice.')]
    return '<section class="page">' + ''.join(body) + '</section>'


def zone_table(F, P):
    Gd = P['goalies']
    gl = Gd['goalies']
    lz = Gd['league_zones']
    rows = []
    for k, lab in (('inner', 'Inner slot, 20 ft'), ('slot', 'Slot past 20 ft'),
                   ('left', "Left circle, wall"), ('right', "Right circle, wall"),
                   ('high', 'High, to blue line'), ('far', 'Outside the zone')):
        cells = ''
        for g in gl:
            z = g['zones'][k]
            cells += (f'<td>{z["ga"]}<span class="n">/{z["sog"]}</span></td>'
                      f'<td>{sv3(z["sv_pct"])}</td>')
        rows.append(f'<tr><td class="l">{lab}</td>{cells}<td class="g">{sv3(lz[k]["sv_pct"])}</td></tr>')
    tot = ''.join(f'<td><b>{g["ga"]}</b><span class="n">/{g["sog"]}</span></td><td><b>{sv3(g["sv_pct"])}</b></td>'
                  for g in gl)
    rows.append(f'<tr class="grp"><td class="l">All shots</td>{tot}<td class="g">{sv3(Gd["league_sv_pct"])}</td></tr>')
    hdr = ''.join(f'<th>{esc(g["name"].split()[-1])}<br>GA/shots</th><th><br>Sv %</th>' for g in gl)
    return ('<table class="ag"><thead><tr><th class="l">Shot from</th>' + hdr
            + '<th>League<br>sv %</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')


def special_teams(F, P):
    opp = F['meta']['opp']
    T = F['teams'][opp]
    se, rk = T['season'], T['season_ranks']
    S = P['special_teams']
    pp, pk = S['pp'], S['pk']
    ng = len(S['games_used'])

    def nm(u):
        return ', '.join(esc(p['name']) for p in u['players'])

    def first(u, tot):
        return '' if u['first_over'] is None else f'{u["first_over"]}<span class="n">of {tot}</span>'

    def row(lab, u, tot, grp=False):
        return (f'<tr{" class=grp" if grp else ""}><td class="lab l">{lab}</td><td class="l">{nm(u)}</td>'
                f'<td>{mmss(u["sec"])}</td><td>{first(u, tot)}</td><td>{u["att_per2"]:.1f}</td>'
                f'<td>{u["xg_per2"]:.2f}</td><td>{u["g"]}</td></tr>')

    def total(lab, t):
        return (f'<tr><td class="l g" colspan="2">{lab}</td><td>{mmss(t["sec"])}</td><td>{t["starts"]}</td>'
                f'<td>{t["att_per2"]:.1f}</td><td>{t["xg_per2"]:.2f}</td><td>{t["g"]}</td></tr>')
    rows = [row(f'PP{i + 1}', u, pp['starts'], i == 0) for i, u in enumerate(pp['units'])]
    rows.append(total(f'All {opp} power-play time', pp))
    rows += [row(f'PK F{i + 1}', u, pk['starts'], i == 0) for i, u in enumerate(pk['f_pairs'][:2])]
    rows += [row(f'PK D{i + 1}', u, pk['starts']) for i, u in enumerate(pk['d_pairs'][:2])]
    rows.append(total(f'All {opp} short-handed time (shots against)', pk))
    pen = P['penalties']
    drew = ', '.join(f'{esc(p["name"])} {p["n"]}' for p in pen['drawn'][:3])
    took = ', '.join(f'{esc(p["name"])} {p["n"]}' for p in pen['taken'][:3])
    find = (f'<div class="cols" style="grid-template-columns:1fr 1fr;gap:0 26px"><div class="find">'
            f'<b>Power play</b> {se["pp_pct"]:.1f}% ({se["pp_goals"]} of {se["pp_opp"]}), {ordinal(rk["pp_pct"])}; '
            f'{se["pp_xg_per2"]:.2f} xG per 2:00, {ordinal(rk["pp_xg_per2"])}; <b>{se["pp_opp_per_gp"]:.2f}</b> '
            f'power plays a game, {ordinal(rk["pp_opp_per_gp"])}.</div>'
            f'<div class="find"><b>Penalty kill</b> {se["pk_pct"]:.1f}% ({se["times_sh"] - se["pp_ga"]} of '
            f'{se["times_sh"]}), {ordinal(rk["pk_pct"])}; <b>{se["pk_xg_per2"]:.2f}</b> xG against per 2:00, '
            f'{ordinal(rk["pk_xg_per2"])}; short {se["times_sh_per_gp"]:.2f} times a game.'
            '</div></div>')
    return (f'<h2>{opp} special teams <span class="q">season line above the table; units, pairs and rates: last {ng} '
            'games (shift charts)</span></h2>' + find
            + '<table class="ag"><thead><tr><th class="l"></th><th class="l">Unit on the ice</th><th>Time</th>'
              '<th>First out</th><th>Shot attempts<br>per 2:00</th><th>xG<br>per 2:00</th><th>Goals</th></tr></thead>'
              '<tbody>' + ''.join(rows) + '</tbody></table>'
            + f'<div class="note" style="margin-top:3px">Penalties drawn, season: {drew}. Taken: {took}. '
              'Formations: needs video.</div>')


def faceoff_table(F, P):
    opp, team = F['meta']['opp'], F['meta']['team']
    out = []
    inj = {i['name'] for i in F['teams'][team]['injuries']}
    fn = {}
    for t in (opp, team):
        for f in F['teams'][t]['lines']['forwards']:
            for p in f['players']:
                fn[p['id']] = p['full']

    def row(r, first=False):
        return (f'<tr{" class=grp" if first else ""}><td class="l"><b>{esc(r["name"])}</b> <span class="g">{r["shoots"] or ""}</span></td>'
                f'<td><b>{100 * r["w"] / r["n"]:.1f}</b><span class="n">{r["n"]}</span></td>'
                f'<td>{wl(r.get("O_w", 0), r.get("O_n", 0))}</td><td>{wl(r.get("N_w", 0), r.get("N_n", 0))}</td>'
                f'<td>{wl(r.get("D_w", 0), r.get("D_n", 0))}</td>'
                f'<td>{wl(r.get("L_w", 0), r.get("L_n", 0))}</td><td>{wl(r.get("R_w", 0), r.get("R_n", 0))}</td>'
                f'<td>{wl(r.get("DL_w", 0), r.get("DL_n", 0))}</td><td>{wl(r.get("DR_w", 0), r.get("DR_n", 0))}</td>'
                f'<td>{wl(r.get("sh_w", 0), r.get("sh_n", 0))}</td></tr>')
    rows = [row(r) for r in P['faceoffs']['opp'] if r['n'] >= 60]
    T = P['faceoffs']['team']
    hdr = ('<table class="ag"><thead><tr><th class="l">Center <span style="text-transform:none">(shoots)</span></th>'
           '<th>Win %<br>draws</th><th>Off.<br>zone</th><th>Neutral<br>zone</th><th>Def.<br>zone</th>'
           '<th>Left dot<br>both ends</th><th>Right dot<br>both ends</th><th>D-zone<br>left dot</th>'
           '<th>D-zone<br>right dot</th><th>Short-<br>handed</th></tr></thead><tbody>')
    find = (f'<div class="find">{opp} team <b>{100 * T[opp]["w"] / T[opp]["n"]:.1f}%</b> ({T[opp]["w"]} of {T[opp]["n"]}); '
            f'{team} {100 * T[team]["w"] / T[team]["n"]:.1f}% ({T[team]["w"]} of {T[team]["n"]}). '
            'Cells: win % and number of draws; 60+ draws shown.</div>')
    return hdr + ''.join(rows) + '</tbody></table>'


def page2(F, P):
    opp, team = F['meta']['opp'], F['meta']['team']
    T = F['teams']
    Gd = P['goalies']
    MW, HW = 150, 136
    maps = []
    for g in Gd['goalies']:
        svg, off = rink_dots(g['goal_points'], MW)
        maps.append(f'<div><div class="mapcap"><b>{esc(g["name"].split()[-1])}</b> {g["ga"]} goals, '
                    f'{g["rebound_goals"]} rebounds</div>{svg}{SIDES}</div>')
    gm = Gd['goalies']
    sm = F['extras']['shot_map']
    gp = T[opp]['season']['gp']
    rates = [v[2] for side in ('for', 'against') for v in hexbin(sm[opp][side]['points'], gp).values()]
    vmax = sorted(rates)[int(0.97 * (len(rates) - 1))]
    bins = ramp_bins(vmax)
    L = F['league']
    se, rk = T[opp]['season'], T[opp]['season_ranks']
    hexes = []
    for side, lab, share, n, close, r in (
            ('for', f'{opp} attempts', se['close5_for_share'], se['ff5f'], se['close5f'], rk['close5_for_share']),
            ('against', f'Against {opp}', se['close5_against_share'], se['ff5a'], se['close5a'],
             rk['close5_against_share'])):
        out_n = sm[opp][side]['n_outside_zone']
        hexes.append(f'<div><div class="mapcap"><b>{lab}</b>: {n}</div>'
                     + rink_hex(sm[opp][side]['points'], gp, HW, bins, side) + SIDES
                     + f'<div class="sm">20 ft: <b>{share:.1f}%</b> ({close}), {ordinal(r)}</div></div>')
    g0, g1 = gm[0], gm[1]
    lz = Gd['league_zones']
    gfind = (f'{g0["name"].split()[-1]} has allowed {g0["zones"]["slot"]["ga"]} goals on {g0["zones"]["slot"]["sog"]} '
             f'slot shots from past 20 ft ({sv3(g0["zones"]["slot"]["sv_pct"])}; league {sv3(lz["slot"]["sv_pct"])}); '
             f'{g1["name"].split()[-1]} {g1["zones"]["slot"]["ga"]} on {g1["zones"]["slot"]["sog"]} '
             f'({sv3(g1["zones"]["slot"]["sv_pct"])}).')
    body = [head(F, 2, 2, compact=True),
            f'<div class="sec" style="border-top:0;margin-top:4px;padding-top:2px"><h2>{opp} goalies: where goals '
            'went in <span class="q">all strengths, no empty net; shooter attacking up the page; dashed arc = 20 ft'
            '</span></h2>'
            f'<div class="find">{gfind}</div>'
            f'<div class="cols" style="grid-template-columns: {MW}px {MW}px 1fr; gap: 0 16px; align-items:start">'
            + ''.join(maps) + f'<div>{zone_table(F, P)}<div class="sm" style="margin-top:3px">No puck placement on the '
            'net in the feed (glove, blocker, high, low): needs video.</div></div></div></div>',
            '<div class="sec">' + special_teams(F, P) + '</div>',
            f'<div class="sec"><h2>{opp} faceoffs by center <span class="q">season, all strengths, 60+ draws; cells = '
            'win % and draws; left/right = as the center faces the net he attacks</span></h2>' + faceoff_table(F, P) + '</div>',
            f'<div class="sec"><h2>{opp} 5-on-5 shot locations <span class="q">unblocked attempts, season '
            f'({gp} GP); one shared scale; league within 20 ft {L["close5_for_share"]:.1f}%</span></h2>'
            f'<div class="cols" style="grid-template-columns: {HW}px {HW}px 1fr; gap: 0 16px; align-items:start">'
            + ''.join(hexes) + '<div>' + matchup_notes(F, P) + '</div></div>'
            + ramp_legend(bins, f'; not drawn: {sm[opp]["for"]["n_outside_zone"]} for and '
                                f'{sm[opp]["against"]["n_outside_zone"]} against from outside the zone') + '</div>',
            footer(F, 2, 2, 'Units: man-advantage seconds, periods 1-3; attempts (incl. blocked) go to the unit '
                   'on the ice at that second; first out = on '
                   'the ice when the PP or PK began. Slot = between the faceoff dots, top of the circles in. Save % '
                   'by zone over a third of a season moves a lot by chance.',
                   short=True)]
    return '<section class="page">' + ''.join(body) + '</section>'


def matchup_notes(F, P):
    opp, team = F['meta']['opp'], F['meta']['team']
    T = F['teams']
    se, rk = T[opp]['season'], T[opp]['season_ranks']
    ts, tr = T[team]['season'], T[team]['season_ranks']
    FT = P['faceoffs']['team']
    inj = {i['name'] for i in T[team]['injuries']}
    us = [r for r in P['faceoffs']['us'] if r['n'] >= 100 and r['full'] not in inj]
    items = [
        ('Shot location', f'{team} allows the lowest share of 5v5 attempts from within 20 ft '
                          f'({ts["close5_against_share"]:.1f}%, {ordinal(tr["close5_against_share"])}); '
                          f'{opp} takes the {ordinal(33 - rk["close5_for_share"])}-lowest share '
                          f'({se["close5_for_share"]:.1f}%).'),
        ('Our PP v their PK', f'{team} PP {ts["pp_pct"]:.1f}% ({ordinal(tr["pp_pct"])}), '
                              f'{ts["pp_xg_per2"]:.2f} xG/2:00 ({ordinal(tr["pp_xg_per2"])}); {opp} PK allows '
                              f'{se["pk_xg_per2"]:.2f} ({ordinal(rk["pk_xg_per2"])}).'),
        ('Their PP v our PK', f'{opp} PP {se["pp_pct"]:.1f}% ({ordinal(rk["pp_pct"])}); {team} PK '
                              f'{ts["pk_pct"]:.1f}% ({ordinal(tr["pk_pct"])}), {ts["pk_xg_per2"]:.2f} xG against/2:00 '
                              f'({ordinal(tr["pk_xg_per2"])}).'),
        ('Faceoffs', f'{opp} {100 * FT[opp]["w"] / FT[opp]["n"]:.1f}%, {team} {100 * FT[team]["w"] / FT[team]["n"]:.1f}%. '
                     'Our centers (100+ draws, not on the injury list): ' + ', '.join(
                         f'{esc(r["name"])} {100 * r["w"] / r["n"]:.1f}% ({r["n"]})' for r in us) + '.'),
    ]
    return ('<div class="note"><div class="b" style="font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;'
            'margin:14px 0 3px">Our matchup</div>'
            + ''.join(f'<div style="margin-bottom:4px"><b>{a}.</b> {b}</div>' for a, b in items) + '</div>')


def build(F, pages=(1, 2), zoom=None):
    """zoom: CSS zoom for the tablet PNG (1024 / 816 fills a 1024-px-wide portrait iPad screen)."""
    fonts = open(os.path.join(HERE, 'fonts', 'fonts.css')).read().replace('url(', f'url(file://{HERE}/fonts/')
    P = F['print']
    body = ''.join({1: page1, 2: page2}[p](F, P) for p in pages)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Opponent scouting report</title>'
            f'<style>{fonts}{CSS}{"body{zoom:" + str(zoom) + "}" if zoom else ""}</style></head>'
            f'<body>{body}</body></html>')
