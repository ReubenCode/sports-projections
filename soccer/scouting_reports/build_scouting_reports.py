#!/usr/bin/env python3
"""build_scouting_reports.py -- Premier League pre-match scouting reports for the free soccer research section.

    python soccer/scouting_reports/build_scouting_reports.py                      # fixtures in the next 4 days
    python soccer/scouting_reports/build_scouting_reports.py --from 2026-12-12 --to 2026-12-14
    ... --offline        no API call (cached data only)          ... --dry-run   build + check, publish nothing
    ... --work DIR       where facts.json / methods.md / report HTML, PDF, PNG go (default soccer/scouting_reports/scouting_work)

FACTS ONLY (owner 12/10; same doctrine as the NHL pre-scouts, research/SOPS.md 3): each report describes how one club has
played in this season's league matches through the last finished match, with sample sizes. No win %, no projected goals
or totals, no betting words, no "AI", and nothing is called a "tendency" (a separate preregistered study decides which
numbers repeat: docs/soccer_scouting_research_2026-12-10.md section 3b).

Per fixture: two reports (one on each club, neutral wording), each two US Letter pages in template P
(research/soccer/scouting_print.py). Data: API-Football (research/soccer/scouting_data.py: 2 calls + 1 per 20 newly
finished matches a run) and football-data.co.uk E0.csv as the second source. Facts: research/soccer/scouting_compute.py.

Checks (research/soccer/scouting_compute.py docstring, V1-V6). A failed V5 cross-check stops the whole run; a match that
fails V1-V4 stops the reports of both clubs in it; a report whose print check fails (render.mjs: any text cut off, a page
taller than Letter, after 4 densities) or whose PDF is not exactly 2 pages is not published. Any failure: exit 1 (the
daily job alerts), the last good files stay.

Writes (under $PE_RESEARCH_DATA, default <repo>/data/research):
  $PE_RESEARCH_DATA/soccer/scouting/<slug>.json           per fixture: meta + both reports' HTML + PDF names
  $PE_RESEARCH_DATA/soccer/scouting/pdf/<slug>-<club>.pdf each report's two-page PDF
  $PE_RESEARCH_DATA/soccer/scouting/index.json            every published fixture + the next fixtures + the CSS
  <work>/<slug>/                                           facts.json, methods.md, report_<club>.html/.pdf/.png
slug = <London date>-<home club slug>-v-<away club slug>. Fixture pages are kept all season (dated archive); a fixture
that has kicked off is never rebuilt.
Python 3.9-safe.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import scouting_compute as C  # noqa: E402
import scouting_data as D  # noqa: E402
import scouting_print as PR  # noqa: E402

GENERATOR_VERSION = "soccer-scouting-1"
RENDER = REPO / "nhl" / "scouting_reports" / "render.mjs"
OUT = D.DATA_ROOT / "soccer" / "scouting"
PDF_DIR = OUT / "pdf"
WORK_DEFAULT = HERE / "scouting_work"
WINDOW_DAYS = 4
ROUND_MAX_DAYS = 7     # the default window extends to the end of the next round, at most this many days ahead
UPCOMING = {"NS", "TBD"}
# research/RULES.md 1: no betting words, no probabilities, no "AI"; owner 12/10: nothing called a tendency yet
BANNED = re.compile(r"\b(odds|betting|bets?|wagers?|picks?|parlays?|sportsbooks?|probabilit\w*|win %|AI|tendenc\w*|"
                    r"predicted|projected)\b", re.I)


def log(s=""):
    print(s, flush=True)


def clubs():
    """Display names / slugs (shared with the league ratings generator, which is not part of this public copy; without
    it the API names are used)."""
    try:
        from build_league_ratings import CLUBS
    except ImportError:
        return {}
    return CLUBS


def write_json_atomic(path, obj, check=None, **dump_kw):
    """Write obj as JSON to path via path.tmp + os.replace. check(obj_read_back) may raise to refuse the write (the old
    file stays). Returns the size in bytes."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    dump_kw.setdefault('separators', (',', ':'))
    with open(tmp, 'w') as f:
        json.dump(obj, f, **dump_kw)
    try:
        with open(tmp) as f:
            back = json.load(f)
        if check is not None:
            check(back)
    except Exception:
        os.remove(tmp)
        raise
    os.replace(tmp, path)
    return os.path.getsize(path)


def club_info(tid, api_name):
    c = clubs().get(tid)
    if c:
        return {"slug": c[0], "name": c[1], "short": c[2]}
    slug = re.sub(r"[^a-z0-9]+", "-", api_name.lower()).strip("-")
    log(f"NOTE: club {tid} {api_name} not in CLUBS; slug {slug}")
    return {"slug": slug, "name": api_name, "short": api_name}


def round_no(r):
    m = re.search(r"(\d+)\s*$", r or "")
    return int(m.group(1)) if m else None


def pdf_pages(path):
    with open(path, "rb") as f:
        return len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", f.read()))


def render(page, out, w, h, margin0):
    args = ["node", str(RENDER), str(page), str(out), str(w), str(h), "1"] + (["margin0"] if margin0 else [])
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, (r.stderr or "").strip()


def compact_work(outdir):
    """Daily job: keep the audit trail small (gzip facts.json, methods.md, the report HTML; drop the PNG and the PDF
    copy, which is published)."""
    import gzip
    for p in list(outdir.iterdir()):
        if p.suffix in (".json", ".md", ".html"):
            with open(p, "rb") as f, gzip.open(str(p) + ".gz", "wb") as g:
                g.write(f.read())
            p.unlink()
        elif p.suffix in (".png", ".pdf"):
            p.unlink()


def build_report(R, outdir, tag, png=True):
    """HTML + print-checked PDF (+ PNG of both pages) of one report. Returns (density, rc, err)."""
    page = outdir / f"report_{tag}.html"
    for density in range(4):
        page.write_text(PR.build(R, density=density))
        rc, err = render(page, outdir / f"report_{tag}.pdf", 816, 1056, True)
        if rc != 3:   # 0 = fits; anything but 3 (layout: cut-off/overflow) is a renderer failure a tighter density
            break     # cannot fix, so stop at once (12/10 box run: 4 failed renders per report, 369 s)
    if rc == 0 and png:
        rc2, err2 = render(page, outdir / f"report_{tag}.png", 816, 2112, False)
        if rc2 != 0:
            rc, err = rc2, "PNG: " + err2
    return density, rc, err


def methods_md(fx, reports, V, run, outdir):
    L = []
    w = L.append
    w(f"# Methods: {fx['home_name']} v {fx['away_name']}, {fx['date']} (Premier League round {fx['round_no']})")
    w("")
    w(f"Generator `research/soccer/build_scouting_reports.py` ({GENERATOR_VERSION}); facts `scouting_compute.py`, print "
      f"`scouting_print.py` (template P), data `scouting_data.py`. Built {run['built']}; data through {run['through']} "
      f"({run['n_matches']} finished league matches). API-Football calls this run: {run['calls']}.")
    w("")
    w("Facts, not predictions. Every number is a count or average over this season's league matches through the data "
      "cut-off, with its sample size. Nothing here is a forecast or a probability, and no number is called a tendency: "
      "a separate preregistered study will decide which of these measures repeat from one part of a season to the next.")
    w("")
    w("## Sources")
    w("- API-Football v3, league 39, season 2026 (`/fixtures?league&season` for the list, `/fixtures?ids=` for each "
      "finished match: events, lineups, team statistics and per-player statistics). Credit: \"Match data: API-Football\".")
    w("- football-data.co.uk `mmz4281/2627/E0.csv` (second source; only the result and team-stat columns are read).")
    w("")
    w("## Definitions")
    w("- Per match = season total / matches played. Possession % = mean of the per-match values. Pass accuracy = accurate "
      "passes / passes over the season. Inside-the-box share = shots from inside the penalty area / all shots (the only "
      "shot location in this data; there is no shot map).")
    w("- xG = the data provider's expected goals per match (team statistic `expected_goals`), averaged over the matches "
      f"that have it. Coverage: {V['xg_coverage']} of {2 * run['n_matches']} club-matches.")
    w("- Ranks are of the 20 current clubs, 1st = highest value; ties share a rank (\"=\" or \"joint\"). League average "
      "= mean of the 20 clubs' values.")
    w("- Keys (\"three numbers furthest from the league average\"): every ranked measure of the club scored by its "
      "distance from the league mean in standard deviations across the 20 clubs (|z|, population SD); the three highest, "
      "at most one per area (ball, chances created, chances allowed, set pieces, game flow, discipline, substitutions, "
      "selection). Each states the value, the sample, the rank of 20, the league average and the other club's figure. "
      f"A key is said to \"stand out\" only at |z| >= {C.STANDOUT_Z:.1f}; the page caption says how many of the three "
      "do. Minimum sample: the late-goal share keys (goals from the 76th minute on, scored or allowed) need at least "
      f"{C.KEY_MIN_GOALS} club goals on that side, otherwise they are left out of the pool; every other key rests on all "
      "of the club's matches. Count shares (late goals scored and allowed as a share of the club's goals, scoring first "
      "as a share of matches) enter the pool only when the club's share is beyond binomial noise: |share - league rate| "
      f"/ sqrt(rate x (1 - rate) / n) >= {C.KEY_MIN_BINOM_Z:.1f}, with the league rate = the mean of the 20 clubs and n "
      "= the club's goals or matches (re-audit 12/10: at 14 matches the noise is larger than the spread between clubs). "
      "Shares below that stay in the game-flow section only. The full pool is in facts.json.")
    w("- Shape: the formation each club submitted with its lineup (lineups feed), the latest XI drawn by the provider's "
      "grid (row 1 = goalkeeper, col 1 = the club's left). In-game changes of shape are not in the data.")
    w("- Game flow, goals by minute: from the match events (elapsed minute; 31-45+ and 76-90+ include stoppage time). "
      "Own goals count for the club that benefited (as the API lists them). Scored first = the club's goal is the first "
      "goal event of the match. Penalties = events `Penalty` (scored) + `Missed Penalty`.")
    w("- Substitutions: events of type `subst` for the club; first substitution = its earliest minute; median over the "
      "matches with a substitution.")
    w("- Players: starts from the lineups feed; minutes and key passes from the player feed; goals and assists from the "
      "events (own goals excluded, assists not counted on penalties); shots = unblocked shots from the player feed in "
      "clean club-matches only (see V6). Per 90 = shots per 90 of the minutes in those clean club-matches + key "
      "passes per 90 of all minutes (each over its own sample; audit 12/10). Ordered by per 90 x minutes / 90 "
      "(= shots + key passes where a club has no drift matches). Position letter: the lineups feed at the player's "
      "latest start (the same source as the most-used starters), else the player feed.")
    w("- Most-used starters: by starts; ties by starts in the last five, then league minutes, then name.")
    w(f"- Home / away: shown only where a club has {C.SPLIT_MIN_N} or more matches on that side.")
    w("")
    w("## Validation (this run)")
    w(f"- V1 goals in events = final score: {V['v1_ok']} of {run['n_matches']} matches after the fixed VAR rule "
      f"(a Goal event with no player within one minute of a VAR \"Goal/Penalty cancelled\" event of the same club is "
      f"dropped). Rule applied in: {', '.join(V['v1_rule']) or 'none'}. Failures: {', '.join(V['v1_fail']) or 'none'}.")
    w(f"- V2 possession sums to 100: {V['v2_ok']} of {run['n_matches']}.")
    w(f"- V3 shots on target <= shots and accurate passes <= passes: {V['v3_ok']} of {2 * run['n_matches']} club-matches. "
      f"(Recorded, not gated: shots = on + off + blocked in {V['shots_parts_ok']}; shots = inside + outside the box in "
      f"{V['shots_box_ok']}.)")
    w(f"- V4 lineups (11 starters, formation sums to 10, every starter has minutes): {V['v4_ok']} of "
      f"{2 * run['n_matches']} club-matches.")
    X = V["crosscheck"]
    w(f"- V5 cross-check with football-data.co.uk: {X['paired']} of {X['matches']} matches paired; exact agreement "
      f"{X['all']['agree']} of {X['all']['n']} values = **{X['all']['pct']}%** "
      f"(thresholds: pairing {100 * C.FD_MIN_COVER:.0f}%, overall {100 * C.FD_MIN_ALL:.0f}%, each stat "
      f"{100 * C.FD_MIN_STAT:.0f}%). By stat: "
      + "; ".join(f"{k} {v['agree']}/{v['n']} ({v['pct']}%)" for k, v in X["by_stat"].items()) + ".")
    if X.get("xg"):
        w(f"  xG (not gated): {X['xg']['n']} club-matches, correlation {X['xg']['corr']} with football-data's xG column, "
          f"means {X['xg']['mean_api']} (API) v {X['xg']['mean_football_data']}, within 0.05 in "
          f"{100 * X['xg']['within_0.05']:.0f}%.")
    if X["disagreements"]:
        w("  Disagreements (the report keeps the API value): " + "; ".join(
            f"{d['date']} {d['team']} {d['stat']} API {d['api']} v {d['football_data']}" for d in X["disagreements"]) + ".")
    if X["unpaired"]:
        w("  Not in football-data.co.uk yet: " + "; ".join(X["unpaired"]) + ".")
    w(f"- V6 format drift (research/audit_soccer_player_props_20261210 section 3): {len(V['drift'])} club-matches where "
      "the player feed lists every squad player as a starter and/or counts blocked shots in the players' totals: "
      + ("; ".join(V["drift"]) if V["drift"] else "none") + ". Handled: starters, formations and the XI come from the "
      "lineups feed (11 every match, V4), never from the player feed's starter flag; players' shot totals from these "
      "club-matches are left out (the report says how many); minutes, key passes, goals and assists are kept (minutes "
      "match the lineups; key passes per club-match are at the same level in drifted and clean rows; goals and assists "
      "come from the events).")
    w("")
    for R in reports:
        S = R["scouted"]
        w(f"## Report on {S['name']}: keys")
        for i, k in enumerate(R["keys"]["shown"], 1):
            w(f"{i}. **{k['title']}** (|z| {k['score']}): {k['text']}")
        w("")
        shown_m = {k["metric"] for k in R["keys"]["shown"]}   # audit 12/10: the pool minus the shown keys (was pool[3:8])
        rest = [k for k in R["keys"]["pool"] if k["metric"] not in shown_m][:5]
        w("Next in the pool (not shown; one key per area): " + "; ".join(f"{k['title']} (|z| {k['score']})" for k in rest) + ".")
        w("")
    w("## Honest limits")
    w(f"- {run['n_matches'] // 10} rounds is a small sample: one match moves a per-match average a lot, and some measures "
      "(goals by 15-minute period, scoring first, penalties, red cards) are counts in single digits.")
    w("- Possession, passes and xG have one source only (the API; football-data carries xG now and agrees closely, "
      "but it is not independent of the provider's model in a way we can verify).")
    w("- Not covered (needs event coordinates, video or tracking): pressing and defensive line, build-up routes, shot "
      "maps, set-piece routines and set-piece goals, in-game shape changes, injuries and availability.")
    w("- Season numbers include matches played before the latest injuries, transfers or coaching changes.")
    (outdir / "methods.md").write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="d_from", default=None, help="first fixture date (London), default today")
    ap.add_argument("--to", dest="d_to", default=None, help=f"last fixture date, default from + {WINDOW_DAYS - 1} days and the rest of the next round")
    ap.add_argument("--season", type=int, default=None)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--work", default=str(WORK_DEFAULT))
    ap.add_argument("--max-calls", type=int, default=D.MAX_CALLS)
    ap.add_argument("--compact-work", action="store_true",
                    help="daily job: no PNG; gzip the work files and drop the work PDF copy after publishing")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    today = now.astimezone(C.LONDON).date()
    d_from = dt.date.fromisoformat(a.d_from) if a.d_from else today
    d_to = dt.date.fromisoformat(a.d_to) if a.d_to else d_from + dt.timedelta(days=WINDOW_DAYS - 1)
    season = a.season or (today.year if today.month >= 7 else today.year - 1)
    work = Path(a.work).resolve()
    api = D.Api(max_calls=a.max_calls, offline=a.offline)
    failed = []
    try:
        stt = D.status(api)
        if stt:
            log(f"API-Football: plan {stt['plan']}, ends {stt['end']}, requests today {stt['requests_today']} of "
                f"{stt['limit_day']}")
        fl = D.fixture_list(api, season)
        league = [f for f in fl if (f["league"]["round"] or "").startswith("Regular Season")]
        finished = [f for f in league if f["fixture"]["status"]["short"] in D.DONE]
        det = D.fixture_details(api, finished, today)
        matches = sorted((C.normalise(det[f["fixture"]["id"]]) for f in finished), key=lambda m: m["kickoff_utc"])
        bad = {m["id"] for m in matches if m["fails"]}
        if bad and not a.offline:       # a failed match may have been corrected by the provider: fetch it once more
            det.update(D.fixture_details(api, [f for f in finished if f["fixture"]["id"] in bad], today, force=bad))
            matches = sorted((C.normalise(det[f["fixture"]["id"]]) for f in finished), key=lambda m: m["kickoff_utc"])
        fd = D.read_csv_text(D.football_data_csv(season, offline=a.offline))
        fd = fd[[c for c in ("Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "HxG", "AxG", "HS", "AS", "HST", "AST", "HF",
                             "AF", "HC", "AC", "HY", "AY", "HR", "AR") if c in fd.columns]]   # results + stats only
    except D.Fail as e:
        log(f"FAILED: {e}")
        sys.exit(1)
    if not matches:
        log("FAILED: no finished league matches")
        sys.exit(1)
    through = matches[-1]["date"]
    log(f"season {season}: {len(league)} league fixtures, {len(matches)} finished, data through {through}; "
        f"API calls so far {api.calls}")

    # ---- validation
    V = {"v1_rule": [], "v1_fail": [], "drift": []}
    V["v1_ok"] = sum(1 for m in matches if not any(x.startswith("V1") for x in m["fails"]))
    V["v2_ok"] = sum(1 for m in matches if not any(x.startswith("V2") for x in m["fails"]))
    V["v3_ok"] = 2 * len(matches) - sum(1 for m in matches for x in m["fails"] if x.startswith("V3"))
    V["v4_ok"] = 2 * len(matches) - sum(1 for m in matches for x in m["fails"] if x.startswith("V4"))
    tainted = set()
    for m in matches:
        for x in m["notes"]:
            if x.startswith("V1"):
                V["v1_rule"].append(f"{m['id']} ({m['date']} {m['names'][m['home']]} v {m['names'][m['away']]})")
            if x.startswith("V6"):
                V["drift"].append(f"{m['date']} {x[len('V6 drift: '):]}")
        for x in m["fails"]:
            if x.startswith("V1"):
                V["v1_fail"].append(f"{m['id']} {x}")
            failed.append(f"match {m['id']} {m['date']} {m['names'][m['home']]} v {m['names'][m['away']]}: {x}")
        if m["fails"]:
            tainted |= {m["home"], m["away"]}
    V["xg_coverage"] = sum(1 for m in matches for t in m["teams"].values() if t["stats"]["expected_goals"] is not None)
    V["shots_parts_ok"] = sum(1 for m in matches for t in m["teams"].values()
                              if (t["stats"]["Total Shots"] or 0) == sum((t["stats"][k] or 0) for k in
                                                                         ("Shots on Goal", "Shots off Goal", "Blocked Shots")))
    V["shots_box_ok"] = sum(1 for m in matches for t in m["teams"].values()
                            if (t["stats"]["Total Shots"] or 0) == (t["stats"]["Shots insidebox"] or 0)
                            + (t["stats"]["Shots outsidebox"] or 0))
    X = C.fd_crosscheck(matches, fd)
    V["crosscheck"] = X
    log(f"validation: V1 {V['v1_ok']}/{len(matches)} (VAR rule in {len(V['v1_rule'])}), V2 {V['v2_ok']}/{len(matches)}, "
        f"V3 {V['v3_ok']}/{2 * len(matches)}, V4 {V['v4_ok']}/{2 * len(matches)}, drift {len(V['drift'])} club-matches; "
        f"football-data: {X['paired']}/{X['matches']} paired, exact {X['all']['pct']}% "
        + ", ".join(f"{k} {v['pct']}%" for k, v in X["by_stat"].items())
        + (f"; xG corr {X['xg']['corr']}" if X.get("xg") else ""))
    if X["fails"]:
        for x in X["fails"]:
            log(f"FAILED: {x}")
        sys.exit(1)

    # ---- season facts for every club, ranks
    ids = sorted({t for m in matches for t in (m["home"], m["away"])})
    api_names = {t: next(m["names"][t] for m in matches if t in m["names"]) for t in ids}
    info = {t: club_info(t, api_names[t]) for t in ids}
    by_club = {t: [m for m in matches if t in (m["home"], m["away"])] for t in ids}
    F = {t: C.season_facts(t, by_club[t]) for t in ids}
    L = C.league_ranks(F)
    places = C.table_places(F, {t: info[t]["name"] for t in ids})
    shorts = {str(t): info[t]["short"] for t in ids}
    codes = {str(t): C.CODES.get(t) or info[t]["short"][:3].upper() for t in ids}

    def club_block(t):
        rows, left = C.players_facts(t, by_club[t])
        last = by_club[t][-1]
        lt = last["teams"][t]
        return {"id": t, "slug": info[t]["slug"], "name": info[t]["name"], "short": info[t]["short"], "season": F[t],
                "table_place": places[t], "last5": C.last_matches(t, by_club[t]), "usual_xi": C.usual_xi(t, by_club[t]),
                "latest_xi": {"date": last["date"], "opp_name": info[lt["opp"]]["name"], "home": lt["home"],
                              "formation": lt["formation"], "xi": lt["xi"]},
                "players": rows, "shots_left_out": left}

    # ---- fixtures in the window
    window = sorted([f for f in league if f["fixture"]["status"]["short"] in UPCOMING
                     and d_from <= C.local_dt(f["fixture"]["date"]).date() <= d_to
                     and C.local_dt(f["fixture"]["date"]) > now.astimezone(C.LONDON)], key=lambda f: f["fixture"]["date"])
    if not a.d_to:
        # 12/10: the default window also takes the rest of the next round (a Monday game sits past today + 3 days
        # when the job runs on Thursday), up to ROUND_MAX_DAYS ahead so a postponed fixture does not stretch it
        upcoming = sorted([f for f in league if f["fixture"]["status"]["short"] in UPCOMING
                           and C.local_dt(f["fixture"]["date"]) > now.astimezone(C.LONDON)],
                          key=lambda f: f["fixture"]["date"])
        rounds = {f["league"]["round"] for f in window} | ({upcoming[0]["league"]["round"]} if upcoming else set())
        have = {f["fixture"]["id"] for f in window}
        extra = [f for f in upcoming if f["league"]["round"] in rounds and f["fixture"]["id"] not in have
                 and d_from <= C.local_dt(f["fixture"]["date"]).date() <= d_from + dt.timedelta(days=ROUND_MAX_DAYS)]
        if extra:
            window = sorted(window + extra, key=lambda f: f["fixture"]["date"])
            d_to = max(d_to, max(C.local_dt(f["fixture"]["date"]).date() for f in extra))
    log(f"fixtures {d_from} .. {d_to}: {len(window)}")
    built_at = now.strftime("%Y-%m-%d %H:%M UTC")
    run = {"built": built_at, "through": through, "n_matches": len(matches), "calls": api.calls}
    os.makedirs(PDF_DIR, exist_ok=True)
    published = []
    for f in window:
        h, aw = f["teams"]["home"]["id"], f["teams"]["away"]["id"]
        k = C.local_dt(f["fixture"]["date"])
        fx = {"id": f["fixture"]["id"], "date": k.date().isoformat(), "weekday": k.strftime("%A"),
              "kickoff_utc": f["fixture"]["date"], "venue": (f["fixture"].get("venue") or {}).get("name"),
              "round": f["league"]["round"], "round_no": round_no(f["league"]["round"]),
              "home": info[h]["slug"], "away": info[aw]["slug"], "home_name": info[h]["name"], "away_name": info[aw]["name"],
              "home_short": info[h]["short"], "away_short": info[aw]["short"]}
        slug = f"{fx['date']}-{fx['home']}-v-{fx['away']}"
        if {h, aw} & tainted:
            failed.append(f"{slug}: not built (a match of one of the clubs failed validation)")
            log(f"  {slug}: NOT built (validation)")
            continue
        prev = [m for m in matches if {m["home"], m["away"]} == {h, aw}]
        meet = None
        if prev:
            m = prev[-1]
            meet = {"date": m["date"], "home_name": info[m["home"]]["name"], "away_name": info[m["away"]]["name"],
                    "hg": m["score"][m["home"]], "ag": m["score"][m["away"]]}
        outdir = work / slug
        outdir.mkdir(parents=True, exist_ok=True)
        reports, ok = [], True
        blocks = {h: club_block(h), aw: club_block(aw)}
        for scouted, other in ((aw, h), (h, aw)):    # the away club first (the home side's report), as the NHL pages
            S, O = blocks[scouted], blocks[other]
            pool = C.key_candidates(S["short"], S["season"], L, O["short"], O["season"])
            R = {"fixture": fx, "through": through, "scouted_name": S["name"], "short": shorts, "codes": codes,
                 "scouted": S, "other": O,
                 "league": L, "keys": {"shown": C.pick_keys(pool), "pool": pool}, "earlier_meeting": meet,
                 "crosscheck_pct": X["all"]["pct"]}
            try:
                density, rc, err = build_report(R, outdir, S["slug"], png=not a.compact_work)
            except Exception:  # noqa: BLE001
                failed.append(f"{slug} report on {S['name']}: " + traceback.format_exc().strip().splitlines()[-1])
                ok = False
                break
            if rc != 0:
                failed.append(f"{slug} report on {S['name']}: print check failed (exit {rc}): {err[:300]}")
                ok = False
                break
            n = pdf_pages(outdir / f"report_{S['slug']}.pdf")
            if n != 2:
                failed.append(f"{slug} report on {S['name']}: PDF has {n} pages")
                ok = False
                break
            R["density"] = density
            reports.append(R)
            log(f"  {slug}: report on {S['short']} ok (density {density}; keys: "
                + "; ".join(x["title"] for x in R["keys"]["shown"]) + ")")
        if not ok:
            log(f"  {slug}: NOT published ({failed[-1]})")
            continue
        facts = {"meta": {"generator": GENERATOR_VERSION, "built": built_at, "through": through, "season": season,
                          "n_matches_league": len(matches), "api_calls_run": api.calls,
                          "sources": ["API-Football v3 league 39 (fixtures, events, lineups, statistics, players)",
                                      "football-data.co.uk mmz4281/2627/E0.csv (cross-check)"]},
                 "fixture": fx, "earlier_meeting": meet,
                 "league": {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in L.items()},
                 "validation": {k: v for k, v in V.items()},
                 "reports": [{"scouted": R["scouted"]["slug"], "for": R["other"]["slug"], "keys": R["keys"],
                              "clubs": {"scouted": R["scouted"], "other": R["other"]}, "print_density": R["density"]}
                             for R in reports]}
        (outdir / "facts.json").write_text(json.dumps(facts, indent=1, default=str))
        methods_md(fx, reports, V, run, outdir)
        frags = {R["scouted"]["slug"]: PR.fragment(R, R["density"]) for R in reports}
        words = [f"{c}: {m.group(0)}" for c, x in frags.items() for m in [BANNED.search(re.sub(r"<[^>]+>", " ", x))] if m]
        if words:
            failed.append(f"{slug}: banned word(s) in the report text: {words}")
            log(f"  {slug}: NOT published ({failed[-1]})")
            continue
        if a.dry_run:
            published.append(slug)
            continue
        rep_meta = []
        for R in reports:       # PDFs staged as <name>.new; nothing live changes until the fixture passed every check
            name = f"{slug}-{R['scouted']['slug']}.pdf"
            shutil.copyfile(outdir / f"report_{R['scouted']['slug']}.pdf", PDF_DIR / (name + ".new"))
            rep_meta.append({"scouted": R["scouted"]["slug"], "scouted_name": R["scouted"]["name"],
                             "for": R["other"]["slug"], "keys": [x["title"] for x in R["keys"]["shown"]],
                             "html": frags[R["scouted"]["slug"]],
                             "pdf": {"file": name, "kb": round(os.path.getsize(PDF_DIR / (name + ".new")) / 1024),
                                     "pages": 2}})
        doc = dict(fx, slug=slug, through=through, built=built_at, n_matches={
            fx["home"]: F[h]["n"], fx["away"]: F[aw]["n"]}, reports=rep_meta)

        def check_doc(d, slug=slug):
            assert d["slug"] == slug and len(d["reports"]) == 2, "two reports expected"
            for r in d["reports"]:
                assert len(r["html"]) > 5000, "report HTML too short"
                assert (PDF_DIR / r["pdf"]["file"]).exists(), f"missing PDF {r['pdf']['file']}"
        try:
            for r in rep_meta:      # PDFs first (a published page never links a missing file), then the page
                os.replace(PDF_DIR / (r["pdf"]["file"] + ".new"), PDF_DIR / r["pdf"]["file"])
            write_json_atomic(str(OUT / f"{slug}.json"), doc, check=check_doc)
            published.append(slug)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{slug}: write failed: {e}")
            for r in rep_meta:
                p = PDF_DIR / (r["pdf"]["file"] + ".new")
                if p.exists():
                    p.unlink()
        if a.compact_work:
            compact_work(outdir)

    # ---- index: every fixture file present + the next fixtures
    if not a.dry_run:
        games = []
        for fn in sorted(os.listdir(OUT)):
            if not fn.endswith(".json") or fn == "index.json":
                continue
            d = json.load(open(OUT / fn))
            games.append({k: d[k] for k in ("slug", "id", "date", "weekday", "kickoff_utc", "venue", "round", "round_no",
                                             "home", "away", "home_name", "away_name", "home_short", "away_short",
                                             "through", "built")}
                         | {"reports": [{"scouted": r["scouted"], "scouted_name": r["scouted_name"], "for": r["for"],
                                         "keys": r["keys"], "pdf": r["pdf"]["file"]} for r in d["reports"]]})
        games.sort(key=lambda g: (g["kickoff_utc"], g["slug"]))
        nxt = sorted([f for f in league if f["fixture"]["status"]["short"] in UPCOMING
                      and C.local_dt(f["fixture"]["date"]) > now.astimezone(C.LONDON)], key=lambda f: f["fixture"]["date"])
        nxt_round = nxt[0]["league"]["round"] if nxt else None
        sched = []
        for f in nxt:
            if f["league"]["round"] != nxt_round:
                continue
            k = C.local_dt(f["fixture"]["date"])
            h, aw = f["teams"]["home"]["id"], f["teams"]["away"]["id"]
            hi = info.get(h) or club_info(h, f["teams"]["home"]["name"])
            ai = info.get(aw) or club_info(aw, f["teams"]["away"]["name"])
            sched.append({"id": f["fixture"]["id"], "date": k.date().isoformat(), "kickoff_utc": f["fixture"]["date"],
                          "home": hi["slug"], "away": ai["slug"], "home_name": hi["name"], "away_name": ai["name"],
                          "venue": (f["fixture"].get("venue") or {}).get("name"),
                          "slug": f"{k.date().isoformat()}-{hi['slug']}-v-{ai['slug']}"})
        idx = {"built": built_at, "through": through, "season": f"{season}-{(season + 1) % 100:02d}", "games": games,
               "next_round": {"round": nxt_round, "round_no": round_no(nxt_round), "fixtures": sched},
               "css": PR.scoped_css(".pe-sr"), "generator": GENERATOR_VERSION,
               "refresh": "bash scripts/research_soccer_daily.sh (step scouting) or "
                          "research/soccer/build_scouting_reports.py --from <date> --to <date>"}

        def check_index(x):
            assert x["css"], "empty CSS"
            for g in x["games"]:
                assert (OUT / f"{g['slug']}.json").exists(), f"index lists a missing fixture {g['slug']}"
        write_json_atomic(str(OUT / "index.json"), idx, check=check_index)
        log(f"wrote {OUT}: {len(games)} fixtures in the index; next round {round_no(nxt_round)} ({len(sched)} fixtures)")
    log(f"published {len(published)} of {len(window)} fixtures; API-Football calls this run: {api.calls}")
    for x in api.log:
        log(f"  call: {x}")
    if failed:
        log(f"{len(failed)} problem(s) FAILED:\n  " + "\n  ".join(failed))
        sys.exit(1)
    log("scouting reports OK")


if __name__ == "__main__":
    main()
