"""scouting_print.py -- template P for the Premier League scouting reports: two US Letter pages (816 x 1056 CSS px each),
light only, for a black-and-white printer and a tablet (research/RULES.md 5; docs/scouting_report_research/
print_design_spec.md). Same look as the NHL template P (nhl/scouting_reports/print_report.py): white paper, ink type,
hairline rules instead of cards, agate tables (three horizontal rules, no verticals, no zebra), IBM Plex Sans with tabular
numbers, Source Serif 4 for the title and the keys, line-art pitch.

  page 1  header, last five league matches (both clubs), three keys, shape (pitch with the latest XI + formations +
          most-used starters), ball and chances table with ranks of 20 and the other club's figure
  page 2  set pieces, discipline and substitutions, game flow (first goal, goals by 15-minute period), home / away
          splits (n >= 7 only), players by involvement, last five matches in detail, what the report does not cover

Facts from this season's league matches only: no forecast, no probabilities, no betting words.
"""
import datetime as dt
import html
import os
import re

from scouting_compute import EASTERN, LONDON, PERIODS, SPLIT_MIN_N, local_dt, ordinal, rank_hi

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FONTS_DIR = os.path.join(REPO, "nhl", "scouting_reports", "fonts")
MODE = {"density": 0}
NA = '<span class="na">-</span>'


def esc(s):
    return html.escape(str(s))


def fdate(s, fmt="%b %-d"):
    return dt.date.fromisoformat(s).strftime(fmt)


def dens():
    return "".join(f" d{i}" for i in range(1, MODE["density"] + 1))


def f1(x, d=1):
    return NA if x is None else f"{x:.{d}f}"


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
h2 { font-size: 11.5px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; margin: 0 0 4px;
     display: flex; justify-content: space-between; align-items: baseline; gap: 10px }
h2 .q { font-weight: 400; text-transform: none; letter-spacing: 0; color: #555; font-size: 10.5px; white-space: nowrap }
.sec { padding-top: 6px; margin-top: 8px; border-top: 0.75px solid #111 }
table { border-collapse: collapse; width: 100% }
th { font-size: 9.5px; font-weight: 500; text-transform: uppercase; letter-spacing: .04em; color: #555;
     text-align: right; padding: 3px 0 3px 8px; border-bottom: 0.6px solid #111; vertical-align: bottom;
     white-space: nowrap }
td { text-align: right; padding: 1.8px 0 1.8px 8px; white-space: nowrap; vertical-align: baseline }
th:first-child, td:first-child { padding-left: 0 }
th.l, td.l { text-align: left }
table.ag { border-top: 1px solid #111; border-bottom: 1px solid #111 }
tr.grp td { border-top: 0.6px solid #bdbdbd }
td.lab { font-size: 9.5px; letter-spacing: .06em; color: #555; text-transform: uppercase }
.n { color: #4a4a4a; font-size: 9.5px; margin-left: 3px }
.na { color: #999 }
.g { color: #444 }
.sm { font-size: 10px; color: #555 }
b, .b { font-weight: 700 }
.keys { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0 22px }
.key { font-family: 'Source Serif 4', serif; font-size: 13px; line-height: 1.38 }
.key .kh { font-weight: 700; font-size: 13.5px; line-height: 1.25; margin-bottom: 3px; display: block }
.key .kn { font-family: 'IBM Plex Sans', sans-serif; font-weight: 700; margin-right: 4px }
.key .kc { font-family: 'IBM Plex Sans', sans-serif; font-size: 9.5px; letter-spacing: .06em; text-transform: uppercase;
           color: #555; display: block; margin-bottom: 1px }
.cols { display: grid; gap: 0 26px }
.foot { margin-top: auto; padding-top: 6px; border-top: 0.6px solid #bdbdbd; font-size: 9.5px; color: #555;
        line-height: 1.38; display: flex; gap: 18px; justify-content: space-between }
.foot .pg { white-space: nowrap; text-align: right }
.res { font-weight: 400 } .res.W { font-weight: 700 }
.note { font-size: 10.5px; color: #333; line-height: 1.38 }
svg text.pl { font: 500 9px 'IBM Plex Sans', sans-serif; fill: #111; paint-order: stroke; stroke: #fff; stroke-width: 3px; stroke-linejoin: round }
svg text.pn { font: 700 8px 'IBM Plex Sans', sans-serif; fill: #fff }
.page.d1 { padding-top: 32px; padding-bottom: 30px }
.page.d1 .sec { margin-top: 6px; padding-top: 5px }
.page.d1 td { padding-top: 1.2px; padding-bottom: 1.2px }
.page.d2 .note { font-size: 10px }
.page.d2 .key { font-size: 12.2px }
.page.d2 td { padding-top: 0.6px; padding-bottom: 0.6px }
.page.d3 h1 { font-size: 24px }
.page.d3 .sec { margin-top: 4px; padding-top: 4px }
.page.d3 .key { font-size: 11.6px }
.page.d3 .foot { font-size: 9.2px }
"""


# ---------------------------------------------------------------------------------------------------------- the pitch
def pitch_svg(xi, formation, width=330):
    """Line-art pitch (105 x 68 m), the club attacking to the RIGHT; the latest XI placed by the provider's grid
    ('row:col': row 1 = goalkeeper, rows forward; col 1 = the team's left, drawn at the top when attacking right)."""
    k = (width - 8) / 105.0
    h = 68 * k + 8
    P = lambda x, y: (4 + x * k, 4 + y * k)  # noqa: E731  metres -> px (x along the pitch, y from the top touchline)
    st = 'fill="none" stroke="#8a8a8a" stroke-width="0.7"'
    out = [f'<svg width="{width}" height="{h:.0f}" viewBox="0 0 {width} {h:.0f}" xmlns="http://www.w3.org/2000/svg" '
           f'role="img" aria-label="Latest starting eleven in a {esc(formation)}">']
    x0, y0 = P(0, 0)
    x1, y1 = P(105, 68)
    out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" {st}/>')
    mx, _ = P(52.5, 0)
    out.append(f'<line x1="{mx:.1f}" y1="{y0:.1f}" x2="{mx:.1f}" y2="{y1:.1f}" {st}/>')
    cx, cy = P(52.5, 34)
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{9.15 * k:.1f}" {st}/>')
    for side in (0, 1):
        bx = 0 if side == 0 else 105 - 16.5
        a, b = P(bx, 34 - 20.16)
        out.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{16.5 * k:.1f}" height="{40.32 * k:.1f}" {st}/>')
        sx = 0 if side == 0 else 105 - 5.5
        a, b = P(sx, 34 - 9.16)
        out.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{5.5 * k:.1f}" height="{18.32 * k:.1f}" {st}/>')
        gx = -2 if side == 0 else 105
        a, b = P(gx, 34 - 3.66)
        out.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{2 * k:.1f}" height="{7.32 * k:.1f}" {st}/>')
    # arrow: direction of attack
    ax, ay = P(88, 2.2)
    out.append(f'<text x="{ax:.1f}" y="{ay + 6:.1f}" class="pl" style="fill:#555;font-size:8.5px">attack &#8594;</text>')
    rows = {}
    for p in xi:
        try:
            r, c = (int(v) for v in (p.get("grid") or "").split(":"))
        except ValueError:
            continue
        rows.setdefault(r, []).append((c, p))
    nr = max(rows) if rows else 1
    for r, lst in rows.items():
        lst.sort(key=lambda t: t[0])
        x = 6 + (r - 1) * (88.0 / max(nr - 1, 1))          # GK at 6 m, the front row at 94 m
        m = len(lst)
        for j, (_, p) in enumerate(lst):
            y = 68 * (j + 1) / (m + 1)
            px, py = P(x, y)
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="#111"/>')
            nm = short_name(p["name"])
            half = len(nm) * 2.6 + 1          # ~5.2 px a character at 9 px Plex Sans 500
            tx, anchor = px, "middle"
            if px - half < 1:                 # keep the goalkeeper's (or any edge) label inside the drawing
                tx, anchor = 1, "start"
            elif px + half > width - 1:
                tx, anchor = width - 1, "end"
            out.append(f'<text x="{tx:.1f}" y="{py + 12:.1f}" text-anchor="{anchor}" class="pl">{esc(nm)}</text>')
    out.append("</svg>")
    return "".join(out)


def short_name(n):
    """'A. Kinsky' -> 'Kinsky'; 'J. P. van Hecke' -> 'van Hecke'; 'Gabriel' -> 'Gabriel'."""
    parts = [x for x in n.split() if not re.fullmatch(r"[A-Z]\.", x)]
    return " ".join(parts) if parts else n


# ---------------------------------------------------------------------------------------------------------- sections
def head(R, page_no, compact=False):
    fx = R["fixture"]
    title = f"{fx['home_name']} v {fx['away_name']}"
    if compact:
        return (f'<div class="mast"><span>Report on {esc(R["scouted"]["short"])} &middot; {esc(fx["home_short"])} v '
                f'{esc(fx["away_short"])}, {fdate(fx["date"])} &middot; detail</span><span>Data through '
                f'{fdate(R["through"])} &middot; page '
                f'{page_no} of 2</span></div><div class="rule1" style="margin-top:5px"></div>')
    k = local_dt(fx["kickoff_utc"])
    ke = local_dt(fx["kickoff_utc"], EASTERN)
    when = k.strftime("%A, %B %-d, %Y")
    t_uk = k.strftime("%-I:%M %p").lower().replace(":00", "")
    t_et = ke.strftime("%-I:%M %p").lower().replace(":00", "")
    meet = R["earlier_meeting"]
    m = (f"Earlier this season: {esc(meet['home_name'])} {meet['hg']}-{meet['ag']} {esc(meet['away_name'])} "
         f"({fdate(meet['date'])})" if meet else "First league meeting this season")
    return (f'<div class="mast"><span>Premier League scouting report on {esc(R["scouted_name"])}</span><span>Data through '
            f'{fdate(R["through"], "%B %-d")} &middot; page {page_no} of 2</span></div>'
            f'<h1>{esc(title)}</h1>'
            f'<div class="sub">{when} &middot; {t_uk} UK ({t_et} ET) &middot; {esc(fx["venue"] or "")} &middot; '
            f'Round {fx["round_no"]} &middot; {m}</div><div class="rule2"></div>')


def strip_table(R):
    rows = []
    for side in ("scouted", "other"):
        T = R[side]
        f = T["season"]
        cells = "".join(
            f'<td><span class="res {g["res"]}">{g["res"]} {g["gf"]}-{g["ga"]}</span>'
            f'<span class="n">{"v" if g["home"] else "at"} {esc(R["codes"][str(g["opp"])])}</span></td>' for g in T["last5"])
        pad = "<td></td>" * (5 - len(T["last5"]))
        l5 = T["last5"]
        w, d, l = (sum(1 for g in l5 if g["res"] == x) for x in "WDL")
        rows.append(f'<tr class="grp"><td class="l"><b>{esc(T["short"])}</b></td>{pad}{cells}'
                    f'<td><b>{w}-{d}-{l}</b></td><td>{f["w"]}-{f["d"]}-{f["l"]}</td><td>{f["pts"]}</td>'
                    f'<td>{f["gf"]}-{f["ga"]}</td><td><b>{ordinal(T["table_place"])}</b></td></tr>')
    return ('<table class="ag"><thead><tr><th class="l">Club</th><th colspan="5" style="text-align:center">Last five league '
            'matches, oldest to most recent (result, score, opponent)</th><th>Last 5<br>W-D-L</th><th>Season<br>W-D-L</th>'
            '<th>Pts</th><th>Goals</th><th>Table</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")


def keys_caption(R):
    """Honest caption for the keys: 'stand out' only for keys at least one standard deviation from the average."""
    shown = R["keys"]["shown"]
    strong = sum(1 for k in shown if k.get("stands_out"))
    lead = "one per area; "
    if strong == len(shown):
        return lead + "all three stand out (1+ SD)"
    if strong == 0:
        return lead + "none is far from the average (all under 1 SD)"
    if strong == 1:
        return lead + "only the first stands out (1+ SD)"
    return lead + f"the first {strong} stand out (1+ SD)"


def keys_html(R):
    out = []
    for i, k in enumerate(R["keys"]["shown"], 1):
        out.append(f'<div class="key"><span class="kc">{esc(k["category_label"])}</span><span class="kh"><span class="kn">'
                   f'{i}.</span>{esc(k["title"])}</span>{esc(k["text"])}</div>')
    return '<div class="keys">' + "".join(out) + "</div>"


def shape_html(R):
    T = R["scouted"]
    f = T["season"]
    lx = T["latest_xi"]
    forms = ", ".join(f'{esc(x["formation"])} in {x["n"]}' for x in f["formations"])
    rows = []
    for p in T["usual_xi"][:11]:
        rows.append(f'<tr><td class="l">{esc(p["name"])}</td><td class="l g">{esc(p["pos"] or "")}</td>'
                    f'<td><b>{p["starts"]}</b></td><td>{p["starts_last5"]}</td></tr>')
    table = ('<table class="ag"><thead><tr><th class="l">Most-used starters</th><th class="l">Pos</th>'
             f'<th>Starts<br>of {f["n"]}</th><th>Of last<br>5</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
    note = (f'Starting shapes as listed by the clubs before kick-off: <b>{forms}</b> of {f["n"]} matches. '
            f'{f["distinct_starters"]} different starters, {f["distinct_xis"]} different XIs; on average '
            f'{f1(f["changes_pm"])} changes to the XI from one league match to the next. Coach at the latest match: '
            f'{esc(f["coach_last"] or "not listed")}.')
    return (f'<div class="cols" style="grid-template-columns: 330px 1fr; gap: 0 20px; align-items:start">'
            f'<div><div class="sm" style="margin-bottom:2px"><b style="color:#111">Latest XI</b>, {esc(lx["formation"])}, '
            f'{"v" if lx["home"] else "at"} {esc(lx["opp_name"])} {fdate(lx["date"])}</div>'
            + pitch_svg(lx["xi"], lx["formation"]) + f'</div><div>{table}</div></div>'
            + f'<div class="note" style="margin-top:4px">{note}</div>')


def rank_cell(T, k):
    r = T["season"].get("ranks", {}).get(k)
    return f'<td class="g">{rank_hi(r)}</td>' if r else f"<td>{NA}</td>"


BALL_ROWS = [  # key, label, decimals, group label
    ("poss", "Possession %", 1, "Ball"), ("passes", "Passes", 0, None), ("pass_acc", "Pass accuracy %", 1, None),
    ("shots_for", "Shots", 1, "For"), ("sot_for", "Shots on target", 1, None),
    ("inbox_for", "Share inside the box %", 1, None), ("xg_for", "Expected goals (xG)", 2, None),
    ("goals_for_pm", "Goals", 2, None),
    ("shots_against", "Shots", 1, "Against"), ("sot_against", "Shots on target", 1, None),
    ("inbox_against", "Share inside the box %", 1, None), ("xg_against", "Expected goals (xG)", 2, None),
    ("goals_against_pm", "Goals", 2, None),
]


def ball_table(R):
    S, O, L = R["scouted"], R["other"], R["league"]
    rows = []
    for k, lab, d, grp in BALL_ROWS:
        cls = ' class="grp"' if grp else ""
        rows.append(f'<tr{cls}><td class="lab l">{grp or ""}</td><td class="l">{lab}</td>'
                    f'<td><b>{f1(S["season"].get(k), d)}</b></td>{rank_cell(S, k)}'
                    f'<td class="g">{f1(L[k]["mean"], d) if k in L else NA}</td>'
                    f'<td>{f1(O["season"].get(k), d)}</td>{rank_cell(O, k)}</tr>')
    sf, of = S["season"], O["season"]
    return ('<table class="ag"><thead><tr><th class="l"></th><th class="l">Per match unless a share</th>'
            f'<th>{esc(S["short"])}</th><th>Rank</th><th>League<br>average</th><th>{esc(O["short"])}</th><th>Rank</th>'
            '</tr></thead><tbody>' + "".join(rows) + "</tbody></table>"
            + f'<div class="sm" style="margin-top:3px">{esc(S["short"])} {sf["n"]} matches ({sf["xg_n_for"]} with xG), '
              f'{esc(O["short"])} {of["n"]} ({of["xg_n_for"]} with xG). Rank of 20, 1st = highest value (for shots and '
              f'goals allowed, 1st = most allowed); = joint. Inside the box = the penalty area, the only shot location '
              f'in this data.</div>')


def footer(R, page_no, extra=""):
    S, O = R["scouted"], R["other"]
    txt = (f"Facts from this season's Premier League matches, not predictions. Data through {fdate(R['through'])} "
           f"({esc(S['short'])} {S['season']['n']}, {esc(O['short'])} {O['season']['n']} matches). "
           f"Match data: API-Football (events, lineups, team and player statistics); team shots, shots on target, corners, "
           f"fouls and cards cross-checked with football-data.co.uk ({R['crosscheck_pct']}% exact). "
           f"xG = the data provider's expected goals. {extra}")
    return (f'<div class="foot"><div>{txt}</div><div class="pg">sports-projections<br>page {page_no} of 2</div></div>')


def page1(R):
    S = R["scouted"]
    body = [head(R, 1),
            '<div class="sec" style="border-top:0;margin-top:6px;padding-top:4px"><h2>Form <span class="q">league '
            'only; table = place on points, goal difference, goals scored</span></h2>' + strip_table(R) + "</div>",
            f'<div class="sec"><h2>Three numbers furthest from the league average <span class="q">'
            f'{esc(keys_caption(R))}</span></h2>' + keys_html(R) + "</div>",
            f'<div class="sec"><h2>{esc(S["short"])}: shape and selection <span class="q">lineups as submitted '
            f'before kick-off; positions inside the match are not in the data</span></h2>' + shape_html(R) + "</div>",
            f'<div class="sec"><h2>Ball and chances <span class="q">{esc(S["short"])} beside the league and '
            f'{esc(R["other"]["short"])}</span></h2>' + ball_table(R) + "</div>",
            footer(R, 1)]
    return f'<section class="page{dens()}">' + "".join(body) + "</section>"


def kv_table(title, rows, cols):
    head_ = "".join(f"<th>{c}</th>" for c in cols)
    body = "".join(f'<tr><td class="l">{a}</td>' + "".join(f"<td>{x}</td>" for x in xs) + "</tr>" for a, *xs in rows)
    return f'<table class="ag"><thead><tr><th class="l">{title}</th>{head_}</tr></thead><tbody>{body}</tbody></table>'


def r_or_na(T, k):
    r = T["season"].get("ranks", {}).get(k)
    return rank_hi(r) if r else NA


def setpiece_discipline(R):
    S, O, L = R["scouted"], R["other"], R["league"]
    s, o = S["season"], O["season"]
    a = kv_table("Set pieces", [
        ("Corners per match", f'<b>{f1(s["corners_for"])}</b> <span class="n">{r_or_na(S, "corners_for")}</span>',
         f'{f1(o["corners_for"])} <span class="n">{r_or_na(O, "corners_for")}</span>', f1(L["corners_for"]["mean"])),
        ("Corners allowed per match", f'<b>{f1(s["corners_against"])}</b> <span class="n">{r_or_na(S, "corners_against")}</span>',
         f'{f1(o["corners_against"])} <span class="n">{r_or_na(O, "corners_against")}</span>', f1(L["corners_against"]["mean"])),
        ("Penalties won (scored)", f'<b>{s["pens_for"]}</b> ({s["pens_scored_for"]})', f'{o["pens_for"]} ({o["pens_scored_for"]})', ""),
        ("Penalties conceded (scored)", f'<b>{s["pens_against"]}</b> ({s["pens_scored_against"]})',
         f'{o["pens_against"]} ({o["pens_scored_against"]})', ""),
        ("Offsides per match", f'<b>{f1(s["offsides_for"])}</b>', f1(o["offsides_for"]), ""),
    ], [esc(R["codes"][str(S["id"])]), esc(R["codes"][str(O["id"])]), "League"])
    b = kv_table("Discipline and substitutions", [
        ("Fouls committed per match", f'<b>{f1(s["fouls_for"])}</b> <span class="n">{r_or_na(S, "fouls_for")}</span>',
         f'{f1(o["fouls_for"])} <span class="n">{r_or_na(O, "fouls_for")}</span>', f1(L["fouls_for"]["mean"])),
        ("Fouls suffered per match", f'<b>{f1(s["fouls_against"])}</b>', f1(o["fouls_against"]), ""),
        ("Yellows per match (total)", f'<b>{f1(s["yellow_for"], 2)}</b> ({s["yellow_total"]})',
         f'{f1(o["yellow_for"], 2)} ({o["yellow_total"]})', f1(L["yellow_for"]["mean"], 2)),
        ("Red cards (total)", f'<b>{s["red_total_for"]}</b>', f'{o["red_total_for"]}', ""),
        ("First sub, median minute", f'<b>{f1(s["first_sub_median"], 0)}</b> <span class="n">{r_or_na(S, "first_sub_median")}</span>',
         f'{f1(o["first_sub_median"], 0)} <span class="n">{r_or_na(O, "first_sub_median")}</span>',
         f1(L["first_sub_median"]["mean"], 0)),
        ("Subs per match (before 60')", f'<b>{f1(s["subs_pm"])}</b> ({f1(s["subs_before_60_pm"])})',
         f'{f1(o["subs_pm"])} ({f1(o["subs_before_60_pm"])})', ""),
    ], [esc(R["codes"][str(S["id"])]), esc(R["codes"][str(O["id"])]), "League"])
    return (f'<div class="cols" style="grid-template-columns: 1fr 1.25fr; gap: 0 24px; align-items:start">'
            f'<div>{a}</div><div>{b}</div></div>'
            '<div class="sm" style="margin-top:3px">Small numbers are ranks of 20 (1st = highest). Penalties from the '
            'match events (scored + missed). Set-piece goals are not in this data.</div>')


def pts(n):
    return f"{n} point" + ("" if n == 1 else "s")


def flow_html(R):
    S, O = R["scouted"], R["other"]
    rows = []
    for T in (S, O):
        f = T["season"]
        gp = f["goals_by_period"]
        for side, lab in (("for", "scored"), ("against", "allowed")):
            cls = ' class="grp"' if side == "for" else ""
            tot = f["gf"] if side == "for" else f["ga"]
            rows.append(f'<tr{cls}><td class="l">{"<b>" + esc(T["short"]) + "</b>" if side == "for" else ""}</td>'
                        f'<td class="l g">{lab}</td>' + "".join(f"<td>{x}</td>" for x in gp[side]) + f"<td><b>{tot}</b></td></tr>")
    tbl = ('<table class="ag"><thead><tr><th class="l">Goals by minute</th><th class="l"></th>'
           + "".join(f"<th>{p}</th>" for p in PERIODS) + '<th>Total</th></tr></thead><tbody>' + "".join(rows)
           + "</tbody></table>")
    notes = []
    for T in (S, O):
        f = T["season"]
        a, b = f["after_scoring_first"], f["after_conceding_first"]
        notes.append(f'<div style="margin-bottom:3px"><b>{esc(T["name"])}</b> scored first in {f["scored_first"]} of '
                     f'{f["n"]} matches ({rank_hi(T["season"]["ranks"]["scored_first_pct"])} of 20) and went '
                     f'{a["W"]}-{a["D"]}-{a["L"]} (W-D-L) in them, {pts(f["pts_after_sf"])}; conceded first in '
                     f'{f["conceded_first"]}: {b["W"]}-{b["D"]}-{b["L"]}, {pts(f["pts_after_cf"])}'
                     + (f'; {f["goalless"]} goalless' if f["goalless"] else "") + ".</div>")
    return (f'<div class="cols" style="grid-template-columns: 1.35fr 1fr; gap: 0 22px; align-items:start"><div>{tbl}'
            '<div class="sm" style="margin-top:3px">Minute of each goal in the match events; 31-45+ and 76-90+ include '
            'stoppage time. Own goals count for the club that benefited.</div></div>'
            f'<div class="note">{"".join(notes)}</div></div>')


def splits_html(R):
    rows = []
    for T in (R["scouted"], R["other"]):
        sp = T["season"]["splits"]
        for side in ("home", "away"):
            x = sp[side]
            first = side == "home"
            lab = f'<b>{esc(T["short"])}</b>' if first else ""
            cls = ' class="grp"' if first else ""
            if x["n"] < SPLIT_MIN_N:
                rows.append(f'<tr{cls}><td class="l">{lab}</td><td class="l">{side}</td>'
                            f'<td>{x["n"]}</td><td class="l g" colspan="8">fewer than {SPLIT_MIN_N} matches: not split</td></tr>')
                continue
            rows.append(f'<tr{cls}><td class="l">{lab}</td><td class="l">{side}</td>'
                        f'<td>{x["n"]}</td><td>{x["w"]}-{x["d"]}-{x["l"]}</td><td>{x["ppm"]:.2f}</td>'
                        f'<td>{x["gf"]:.2f}</td><td>{x["ga"]:.2f}</td><td>{f1(x["poss"])}</td>'
                        f'<td>{x["shots_for"]:.1f}</td><td>{x["shots_against"]:.1f}</td>'
                        f'<td>{f1(x["xg_for"], 2)}</td><td>{f1(x["xg_against"], 2)}</td></tr>')
    return ('<table class="ag"><thead><tr><th class="l">Club</th><th class="l"></th><th>Matches</th><th>W-D-L</th>'
            '<th>Points<br>per match</th><th>Goals<br>for</th><th>Goals<br>against</th><th>Possession<br>%</th>'
            '<th>Shots<br>for</th><th>Shots<br>against</th><th>xG<br>for</th><th>xG<br>against</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table>")


def players_html(R):
    T = R["scouted"]
    rows = []
    for p in T["players"][:10]:
        rows.append(f'<tr><td class="l"><b>{esc(p["name"])}</b></td><td class="l g">{esc(p["pos"] or "")}</td>'
                    f'<td>{p["starts"]}<span class="n">/{p["apps"]}</span></td><td>{p["minutes"]:,}</td>'
                    f'<td>{p["goals"]}{"<span class=n>" + str(p["pens"]) + " pen</span>" if p["pens"] else ""}</td>'
                    f'<td>{p["assists"]}</td><td><b>{p["shots"]}</b></td><td>{p["sot"]}</td><td>{p["key"]}</td>'
                    f'<td>{p["inv_p90"]:.1f}</td></tr>')
    lo = T["shots_left_out"]
    f = T["season"]
    if f["drift_matches"]:
        order = ('Ordered by key passes (passes leading to a shot) + shots, with shots scaled from the counted '
                 'matches to all minutes. ')
        per90 = ('. Per 90 = shots per 90 minutes of the matches whose shots are counted + key passes per 90 of all '
                 'minutes.')
    else:
        order = 'Ordered by shots + key passes (passes leading to a shot). '
        per90 = '. Per 90 = (shots + key passes) per 90 minutes.'
    note = (order + 'Goals and assists from the match events (no own goals; penalties shown). Shots: unblocked only'
            + (f', and left out of {f["drift_matches"]} of {f["n"]} matches where the player feed counted blocked shots '
               f'in its totals ({lo} player rows; methods.md, "format drift")' if f["drift_matches"] else "")
            + per90)
    return ('<table class="ag"><thead><tr><th class="l">Player</th><th class="l">Pos</th><th>Starts<br>/apps</th>'
            '<th>Minutes</th><th>Goals</th><th>Assists</th><th>Shots</th><th>On<br>target</th><th>Key<br>passes</th>'
            '<th>Per 90</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"
            + f'<div class="sm" style="margin-top:3px">{note}</div>')


def last5_detail(R):
    T = R["scouted"]
    rows = []
    for g in T["last5"]:
        rows.append(f'<tr><td class="l">{fdate(g["date"])}</td><td class="l">{"v" if g["home"] else "at"} '
                    f'{esc(g["opp_name"])}</td><td><span class="res {g["res"]}">{g["res"]} {g["gf"]}-{g["ga"]}</span></td>'
                    f'<td>{esc(g["formation"])}</td><td>{f1(g["poss"], 0)}</td><td>{f1(g["shots"], 0)}-{f1(g["shots_against"], 0)}</td>'
                    f'<td>{f1(g["xg"], 2)}-{f1(g["xg_against"], 2)}</td></tr>')
    return ('<table class="ag"><thead><tr><th class="l">Date</th><th class="l">Opponent</th><th>Result</th>'
            '<th>Shape</th><th>Possession %</th><th>Shots<br>for-against</th><th>xG<br>for-against</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table>")


def page2(R):
    S = R["scouted"]
    body = [head(R, 2, compact=True),
            '<div class="sec" style="border-top:0;margin-top:4px;padding-top:2px"><h2>Set pieces, discipline, '
            f'substitutions <span class="q">{esc(S["short"])} first; per match unless a total</span></h2>'
            + setpiece_discipline(R) + "</div>",
            '<div class="sec"><h2>Game flow <span class="q">from the match events: who scored first, and when goals '
            'came</span></h2>' + flow_html(R) + "</div>",
            f'<div class="sec"><h2>Home and away <span class="q">shown only where a club has {SPLIT_MIN_N}+ matches on '
            'that side; per match</span></h2>' + splits_html(R) + "</div>",
            f'<div class="sec"><h2>{esc(S["short"])}: players by involvement <span class="q">league matches this '
            'season</span></h2>' + players_html(R) + "</div>",
            f'<div class="sec"><h2>{esc(S["short"])}: last five matches <span class="q">oldest first</span></h2>'
            + last5_detail(R) + "</div>",
            footer(R, 2, "Not covered (needs event coordinates, video or tracking data): pressing, build-up routes, "
                         "shot maps, set-piece routines and set-piece goals, in-game shape changes, injuries. Every "
                         "number describes matches already played; which of them carry over from one part of a season "
                         "to the next is a separate, still open question.")]
    return f'<section class="page{dens()}">' + "".join(body) + "</section>"


def fonts_css():
    return open(os.path.join(FONTS_DIR, "fonts.css")).read().replace("url(", f"url(file://{FONTS_DIR}/")


def build(R, density=0):
    MODE["density"] = density
    try:
        body = page1(R) + page2(R)
    finally:
        MODE["density"] = 0
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Scouting report on '
            f'{esc(R["scouted_name"])}</title><style>{fonts_css()}{CSS}</style></head><body>{body}</body></html>')


def fragment(R, density=0):
    MODE["density"] = density
    try:
        return page1(R) + page2(R)
    finally:
        MODE["density"] = 0


SITE_RESET = ('{r} table, {r} thead, {r} tbody, {r} tr, {r} th, {r} td {{ background: none; color: inherit; border: 0; '
              'font-size: inherit; letter-spacing: normal; text-transform: none; transition: none; font-weight: inherit }}\n'
              '{r} tbody tr:hover {{ background: none }}\n')


def scoped_css(root=".pe-sr"):
    css = CSS.replace("@page { size: 8.5in 11in; margin: 0 }", "")
    out = [SITE_RESET.format(r=root)]
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        sels = []
        for x in sel.split(","):
            x = x.strip()
            sels.append(root if x in ("html", "body") else f"{root} {x}")
        out.append(", ".join(dict.fromkeys(sels)) + " {" + body + "}")
    return "\n".join(out)
