"""HTML for the one-page report (1080 x 1350 CSS px). theme='dark' for X/LinkedIn, 'light' for print."""
import datetime as dt
import html

from keys import ordinal

# team colours = data-viz categorical slots validated together (validate_palette.js, both modes): blue + orange.
# Slot order is fixed by home/away, never by rank: away = orange, home = blue.
COL = {'dark': {'home': '#338ced', 'away': '#e76624'}, 'light': {'home': '#257de0', 'away': '#e0621f'}}


def esc(s):
    return html.escape(str(s))


def fdate(s, fmt='%b %-d'):
    return dt.date.fromisoformat(s).strftime(fmt)


def h2h_text(F):
    team = F['meta']['team']
    h2h = F['h2h']
    if not h2h:
        return 'First meeting this season'
    hs = '; '.join(f"{team} {'won' if h['res_for_team'] == 'W' else 'lost'} "
                   f"{max(h['team_score'], h['opp_score'])}-{min(h['team_score'], h['opp_score'])}"
                   f"{'' if h['end'] == 'REG' else ' (' + h['end'] + ')'} "
                   f"{'at ' + h['home'] if h['home'] != team else 'at home'} ({fdate(h['date'])})" for h in h2h)
    return f'Season series: {hs}'


def source_text(F):
    """The footer source line (shared by every template)."""
    T = F['teams']
    order = [F['game']['away'], F['game']['home']]
    through = fdate(F['meta']['through'])
    gp = ', '.join(f"{a} {T[a]['season']['gp']} GP" for a in order)
    inj_t = dt.datetime.strptime(F['meta']['injuries_fetched_utc'], '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc)
    inj_et = (inj_t - dt.timedelta(hours=5)).strftime('%b %-d %-I:%M %p ET')
    return (f"Public NHL data through {through} ({gp}): play-by-play, shift charts (API + NHL HTML "
            f"time-on-ice reports), NHL stats API. xG and GSAx: our public play-by-play shot model (fit 2017-23, scaled so league xG = league goals this season). Ranks of 32, "
            f"1st = best. Injury list: ESPN, {inj_et}. Small samples: PP%, PK% and save % move a lot by chance.")


def dotplot(rows, colors, labels, theme):
    """rows: [(label, {abbr: season value}, {abbr: last-10 value})]. One shared 0-100 share axis zoomed to the data."""
    W, row_h, left, right = 984, 40, 250, 26
    vals = [v for _, s, l in rows for v in list(s.values()) + list(l.values()) if v is not None]
    lo = min(45, 5 * int((min(vals) - 4) // 5))
    hi = max(55, 5 * int(-(-(max(vals) + 4) // 5)))
    x = lambda v: left + (W - left - right) * (v - lo) / (hi - lo)  # noqa: E731
    H = 24 + row_h * len(rows)
    grid = 'var(--grid)'
    out = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="5-on-5 share dot plot">']
    for t in range(lo, hi + 1, 5):
        out.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="20" y2="{H - 4}" stroke="{grid}" stroke-width="1"/>')
        out.append(f'<text x="{x(t):.1f}" y="15" text-anchor="middle" class="ax">{t}%</text>')
    out.append(f'<line x1="{x(50):.1f}" x2="{x(50):.1f}" y1="20" y2="{H - 4}" stroke="var(--axis)" stroke-width="2"/>')
    for i, (lab, sea, l10) in enumerate(rows):
        cy = 24 + row_h * i + row_h / 2
        out.append(f'<text x="0" y="{cy + 7:.1f}" class="rl">{esc(lab)}</text>')
        order = sorted(sea, key=lambda a: sea[a])
        for a in sea:
            c = colors[a]
            if l10.get(a) is not None:
                out.append(f'<line x1="{x(sea[a]):.1f}" x2="{x(l10[a]):.1f}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="{c}" '
                           f'stroke-width="2" stroke-opacity="0.55"/>')
                out.append(f'<circle cx="{x(l10[a]):.1f}" cy="{cy:.1f}" r="7" fill="var(--surface)" stroke="{c}" '
                           f'stroke-width="2.5"/>')
            out.append(f'<circle cx="{x(sea[a]):.1f}" cy="{cy:.1f}" r="10" fill="{c}" stroke="var(--surface)" '
                       f'stroke-width="2"/>')
        # value labels: lower value labelled on the left of its dot, higher on the right (no collisions)
        for j, a in enumerate(order):
            v = sea[a]
            far = min(v, l10.get(a, v) or v) if j == 0 else max(v, l10.get(a, v) or v)
            if j == 0:
                out.append(f'<text x="{x(far) - 16:.1f}" y="{cy + 7:.1f}" text-anchor="end" class="vl">'
                           f'{esc(a)} {v:.1f}</text>')
            else:
                out.append(f'<text x="{x(far) + 16:.1f}" y="{cy + 7:.1f}" class="vl">{esc(a)} {v:.1f}</text>')
    out.append('</svg>')
    return ''.join(out)


CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=block');
:root{--surface:#0c0c0f;--card:#16161a;--line:#27272a;--grid:#232328;--axis:#52525b;--ink:#fafafa;--ink2:#a1a1aa;
--ink3:#71717a;--bad:#f87171;--badbg:#3f1212;--w:#34d399;--wbg:#063b2c;--l:#f87171;--lbg:#3a1010;--o:#d4d4d8;--obg:#2a2a2e}
body.light{--surface:#ffffff;--card:#f4f4f5;--line:#d4d4d8;--grid:#e4e4e7;--axis:#71717a;--ink:#18181b;--ink2:#3f3f46;
--ink3:#52525b;--bad:#b91c1c;--badbg:#fee2e2;--w:#047857;--wbg:#d1fae5;--l:#b91c1c;--lbg:#fee2e2;--o:#3f3f46;--obg:#e4e4e7}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;background:var(--surface);color:var(--ink);font-family:Inter,sans-serif}
.page{width:1080px;height:1350px;overflow:hidden;padding:24px 44px 16px;display:flex;flex-direction:column;gap:9px}
.kick{display:flex;justify-content:space-between;font-size:17px;font-weight:800;letter-spacing:2.5px;color:var(--ink3)}
h1{font-size:42px;font-weight:900;letter-spacing:-0.5px;line-height:1.05;margin-top:4px}
h1 .a{color:var(--away)} h1 .h{color:var(--home)} h1 .at{color:var(--ink3);font-weight:700}
.sub{font-size:18px;color:var(--ink2);font-weight:600;margin-top:6px}
.sec{font-size:15px;font-weight:800;letter-spacing:2.5px;color:var(--ink3);text-transform:uppercase;margin-bottom:4px;
display:flex;justify-content:space-between;align-items:baseline}
.sec span{letter-spacing:0;text-transform:none;font-weight:600;font-size:15px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.card{background:var(--card);border-radius:14px;padding:10px 16px;border-top:4px solid var(--c)}
.tn{font-size:24px;font-weight:800;display:flex;justify-content:space-between;align-items:baseline}
.tn small{font-size:17px;color:var(--ink2);font-weight:600}
.ln{font-size:17px;color:var(--ink2);margin-top:5px;line-height:1.3}
.ln b{color:var(--ink);font-weight:700}
.chips{display:flex;gap:5px;margin-top:7px}
.chip{width:38px;height:24px;border-radius:6px;font-size:14px;font-weight:800;display:flex;align-items:center;
justify-content:center}
.chip.W{background:var(--wbg);color:var(--w)} .chip.L{background:var(--lbg);color:var(--l)}
.chip.OTL{background:var(--obg);color:var(--o)}
.out{color:var(--bad);font-weight:700}
svg text{font-family:Inter,sans-serif} .ax{font-size:14px;fill:var(--ink3);font-weight:600}
.rl{font-size:18px;fill:var(--ink);font-weight:700} .vl{font-size:17px;fill:var(--ink);font-weight:700}
.legend{display:flex;gap:22px;font-size:15px;color:var(--ink2);font-weight:600;align-items:center;margin-top:2px}
.legend i{display:inline-block;width:14px;height:14px;border-radius:50%;margin-right:6px;vertical-align:-2px}
.legend i.ring{background:transparent;border:2.5px solid var(--ink2);width:12px;height:12px}
.legend i.dot{background:var(--ink2)}
table{width:100%;border-collapse:collapse;font-size:18px}
th{font-size:14px;color:var(--ink3);font-weight:700;text-align:right;padding:0 0 4px;letter-spacing:.3px}
th:first-child,td:first-child{text-align:left}
td{padding:5px 0;border-top:1px solid var(--line);text-align:right;font-weight:700;white-space:nowrap}
td small{font-size:14px;color:var(--ink3);font-weight:600;margin-left:3px}
td.tm{font-weight:800} td.tm i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;background:var(--c)}
.shooters{font-size:14px;color:var(--ink2);margin-top:5px;line-height:1.35}
.lines{font-size:16px;line-height:1.25}
.lr{display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:6px;padding:1px 0;border-top:1px solid var(--line);align-items:baseline}
.lr:first-of-type{border-top:none}
.lr .k{font-size:13px;color:var(--ink3);font-weight:800}
.lr .p{font-weight:600;white-space:nowrap;overflow:hidden}
.lr .t{font-size:15px;color:var(--ink2);font-weight:700;white-space:nowrap}
.tag{font-size:11px;font-weight:800;color:var(--bad);background:var(--badbg);border-radius:4px;padding:1px 4px;margin-left:3px;
vertical-align:2px}
.lh{font-size:15px;color:var(--ink2);font-weight:600;margin-bottom:3px}
.g{font-size:17px;line-height:1.3;color:var(--ink2)} .g b{color:var(--ink)}
.keys{display:flex;flex-direction:column;gap:5px}
.key{display:grid;grid-template-columns:38px 1fr;gap:10px;align-items:start}
.key .n{width:34px;height:34px;border-radius:50%;background:var(--ink);color:var(--surface);font-weight:900;font-size:19px;
display:flex;align-items:center;justify-content:center}
.key .kt{font-size:19px;font-weight:800;line-height:1.2}
.key .kx{font-size:16px;color:var(--ink2);line-height:1.24;margin-top:1px}
.foot{margin-top:auto;border-top:1px solid var(--line);padding-top:9px;display:flex;justify-content:space-between;gap:24px;
align-items:flex-end}
.foot .src{font-size:13px;color:var(--ink3);line-height:1.35;max-width:820px}
.foot .u{font-size:20px;font-weight:800;color:var(--ink);white-space:nowrap}
.cl{font-size:15px;color:var(--ink2);line-height:1.15;margin-left:8px} .cl b{color:var(--ink)}
.chips{align-items:center}
.lr.gr .p small{font-size:14px;color:var(--ink2);font-weight:600;margin-left:4px}
.lh b{color:var(--ink)}
.gleg{font-size:13px;color:var(--ink3);margin-top:5px}
"""


def build(F, chosen, theme='dark'):
    team, opp = F['meta']['team'], F['meta']['opp']
    home, away = F['game']['home'], F['game']['away']
    col = {home: COL[theme]['home'], away: COL[theme]['away']}
    T = F['teams']
    order = [away, home]
    g = F['game']
    when = dt.date.fromisoformat(g['date']).strftime('%A, %b %-d')
    through = fdate(F['meta']['through'])

    def team_card(a):
        t = T[a]
        rec, sa = t['record'], t['record']['standings_api']
        r = t['recent']
        chips = ''.join(f'<div class="chip {f["res"]}">{"OT" if f["res"] == "OTL" else f["res"]}</div>'
                        for f in r['form'])
        rest = t['rest']
        played = rest['last_game_state'] in ('OFF', 'FINAL')
        rest_txt = (f"{'Last game' if played else 'Plays'} {fdate(rest['last_game_date'], '%a %-m/%-d')} "
                    f"{'vs' if rest['last_home'] else 'at'} {rest['last_opp']}, "
                    + ('<b>then a back-to-back</b>' if rest['back_to_back'] else
                       f"then {rest['days_since'] - 1} day{'s' if rest['days_since'] != 2 else ''} off"))
        outs = [i for i in t['injuries'] if i['status'] in ('Out', 'Injured Reserve')]
        dtd = [i for i in t['injuries'] if i['status'] == 'Day-To-Day']
        out_txt = ', '.join(esc(i['name'].split(' ', 1)[1]) for i in outs) or 'none listed'
        if dtd:
            out_txt += ' · day-to-day: ' + ', '.join(esc(i['name'].split(' ', 1)[1]) for i in dtd)
        return (f'<div class="card" style="--c:{col[a]}"><div class="tn">{esc(t["name"])}'
                f'<small>{rec["w"]}-{rec["l"]}-{rec["otl"]} · {rec["pts"]} pts · {ordinal(sa["div_seq"])} '
                f'{esc(sa["division"])}</small></div>'
                f'<div class="chips">{chips}</div>'
                f'<div class="ln">Last 10 (oldest first): <b>{r["w"]}-{r["l"]}-{r["otl"]}</b>, goals {r["gf"]}-{r["ga"]}</div>'
                f'<div class="ln">{rest_txt}</div>'
                f'<div class="ln">Injury list: <span class="out">{out_txt}</span></div></div>')

    h2h_txt = h2h_text(F)

    # 5v5 dot plot
    rows = [('Unblocked attempts (FF%)', 'ff_pct'), ('Expected goals (xGF%)', 'xgf_pct'), ('Goals (GF%)', 'gf5_pct')]
    plot_rows = [(lab, {a: T[a]['season'][k] for a in order}, {a: T[a]['last_n'][k] for a in order})
                 for lab, k in rows]
    svg = dotplot(plot_rows, col, None, theme)
    ranks_txt = ' · '.join(
        f"{a}: FF {ordinal(T[a]['season_ranks']['ff_pct'])}, xGF {ordinal(T[a]['season_ranks']['xgf_pct'])}, "
        f"shooting + save % {T[a]['season']['pdo']:.1f}" for a in order)

    # special teams table
    def st_row(a):
        s, r = T[a]['season'], T[a]['season_ranks']
        return (f'<tr><td class="tm" style="--c:{col[a]}"><i></i>{a}</td>'
                f'<td>{s["pp_pct"]:.1f}%<small>{ordinal(r["pp_pct"])}</small></td>'
                f'<td>{s["pp_xg_per2"]:.2f}<small>{ordinal(r["pp_xg_per2"])}</small></td>'
                f'<td>{s["pp_opp_per_gp"]:.1f}<small>{ordinal(r["pp_opp_per_gp"])}</small></td>'
                f'<td>{s["pk_pct"]:.1f}%<small>{ordinal(r["pk_pct"])}</small></td>'
                f'<td>{s["pk_xg_per2"]:.2f}<small>{ordinal(r["pk_xg_per2"])}</small></td>'
                f'<td>{s["times_sh_per_gp"]:.1f}<small>{ordinal(r["times_sh_per_gp"])}</small></td></tr>')
    shooters = '<br>'.join(
        f"{a} PP attempts: " + ', '.join(
            f"{esc(p['name'])}" + (' (out)' if p.get('injury_status') in ('Out', 'Injured Reserve') else '')
            + f" {p['attempts']}" for p in T[a]['pp_top_shooters'])
        + f" (of {T[a]['pp_attempts_total']}) · {T[a]['season']['pp_close_share']:.0f}% of unblocked ones "
        f"from within 20 ft (league {F['league']['pp_close_share']:.0f}%)" for a in order)

    # lines
    def name_html(p):
        tag = ''
        if p.get('injury_status') in ('Out', 'Injured Reserve'):
            tag = '<span class="tag">' + ('IR' if p['injury_status'] == 'Injured Reserve' else 'OUT') + '</span>'
        elif p.get('injury_status') == 'Day-To-Day':
            tag = '<span class="tag">DTD</span>'
        return esc(p['name']) + tag

    def row(k, names, t, cls=''):
        return f'<div class="lr {cls}"><span class="k">{k}</span><span class="p">{names}</span><span class="t">{t}</span></div>'

    def lines_card(a):
        L = T[a]['lines']
        lg = [f for f in T[a]['recent']['form'] if f['game_id'] == L['last_game']]
        lg_txt = (f"{fdate(lg[0]['date'])} {'vs' if lg[0]['home'] else 'at'} {lg[0]['opp']}" if lg else str(L['last_game']))
        rows_ = [row(f'F{i + 1}', ' – '.join(name_html(p) for p in l['players']), l['toi'])
                 for i, l in enumerate(L['forwards'])]
        rows_ += [row(f'D{i + 1}', ' – '.join(name_html(p) for p in l['players']), l['toi'])
                  for i, l in enumerate(L['defence'])]
        if L['pp_units']:
            u = L['pp_units'][0]
            rows_.append(row('PP', ', '.join(name_html(p) for p in u['players']), u['toi']))
        n = F['meta']['recent_n']
        for g_ in T[a]['goalies'][:2]:
            l5 = f"{g_['last5_sv_pct']:.3f}".lstrip('0') if g_['last5_sv_pct'] is not None else '-'
            sv = f"{g_['sv_pct']:.3f}".lstrip('0')
            rows_.append(row('G', f"{esc(g_['name'].split(' ', 1)[1])} <small>{g_['starts_last_n_team_games']} of {n} GS · "
                                  f"{sv} · L5 {l5} · {g_['gsax']:+.1f}</small>",
                             fdate(g_['last_start']) if g_['last_start'] else '-', 'gr'))
        return (f'<div class="card lines" style="--c:{col[a]}"><div class="lh"><b>{a}</b> · last game {lg_txt}</div>'
                + ''.join(rows_) + '</div>')

    keys_html = ''.join(f'<div class="key"><div class="n">{i + 1}</div><div><div class="kt">{esc(k["title"])}</div>'
                        f'<div class="kx">{esc(k["text"])}</div></div></div>' for i, k in enumerate(chosen))

    src = source_text(F)

    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Scouting report {away} at {home}</title>
<style>{CSS}:root{{--home:{col[home]};--away:{col[away]}}}</style></head>
<body class="{theme}"><div class="page">
<div><div class="kick"><span>OPPONENT SCOUTING REPORT</span><span>DATA THROUGH {through.upper()}</span></div>
<h1><span class="a">{esc(T[away]['name'])}</span> <span class="at">at</span> <span class="h">{esc(T[home]['name'])}</span></h1>
<div class="sub">{when} · {esc(g['start_et'])} · {esc(g['venue'])} · {esc(h2h_txt)}</div></div>
<div class="two">{team_card(away)}{team_card(home)}</div>
<div><div class="sec">5-on-5: share of the game<span>dot = season · ring = last 10 · 50% = even</span></div>{svg}
<div class="legend">{ranks_txt}</div></div>
<div><div class="sec">Special teams<span>season · per 2:00 = per two minutes of PP / PK time</span></div>
<table><tr><th></th><th>PP%</th><th>PP xG per 2:00</th><th>PPs drawn / game</th><th>PK%</th><th>PK xG against per 2:00</th>
<th>Times short / game</th></tr>{''.join(st_row(a) for a in order)}</table>
<div class="shooters">{shooters}</div></div>
<div><div class="sec">Lines, pairs, goalies<span>5v5 time together, last game · PP = top unit of those who dressed, last {F['meta']['lines_games']} games</span></div>
<div class="two">{lines_card(away)}{lines_card(home)}</div>
<div class="gleg">G = goalie: starts in last {F['meta']['recent_n']} team games · season sv% · last 5 starts sv% · GSAx (goals saved above expected, all strengths) · date of last start</div></div>
<div><div class="sec">Keys to the game<span>facts from this season, not predictions</span></div><div class="keys">{keys_html}</div></div>
<div class="foot"><div class="src">{esc(src)}</div><div class="u">sports-projections</div></div>
</div></body></html>"""
