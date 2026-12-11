"""scouting_compute.py -- the facts behind the Premier League scouting reports (research/soccer/build_scouting_reports.py).

Everything here is DESCRIPTIVE: what each club has done in this season's league matches through the data cut-off, with
the sample size beside it. No model, no forecast, no probabilities. Facts are not called tendencies: whether a stat
repeats enough to be one is a separate preregistered study (docs/soccer_scouting_research_2026-12-10.md section 3b).

Inputs: the API-Football fixture detail JSON (events, lineups, statistics, players) of every finished league match
(scouting_data.py) and the football-data.co.uk E0.csv for the cross-check.

Validation (validate(); any FAIL stops the reports of the clubs involved, the run exits 1):
  V1 goals in the events (Goal minus "Missed Penalty"; own goals are listed under the benefiting club) = the final score.
     Provider artefact handled first, by a fixed rule: a Goal event with NO player that sits within one minute of a VAR
     "Goal cancelled" / "Penalty cancelled" event of the same club is the cancelled goal left in the feed: dropped (seen
     twice in 2026-27: fixtures 1557377 and 1557428; listed in methods.md). Any other mismatch = FAIL.
  V2 both clubs' Ball Possession sums to 100 (+-1) = else FAIL.
  V3 Shots on Goal <= Total Shots and Passes accurate <= Total passes, per club per match = else FAIL.
  V4 lineups: 11 in each startXI, formation digits sum to 10, every starter has minutes in the player feed = else FAIL.
  V5 cross-check with football-data.co.uk (second source): shots, shots on target, corners, fouls, yellow and red cards,
     per club per match, exact agreement. FAIL if fewer than FD_MIN_COVER of the matches can be paired, the overall
     exact agreement is under FD_MIN_ALL, or any one stat is under FD_MIN_STAT. Disagreements are listed; the report
     keeps the API value (the primary source). xG is compared too (football-data now carries xG), reported, not gated.
  V6 format drift (research/audit_soccer_player_props_20261210 section 3): since late October some matches list every
     squad player as a starter in the PLAYER feed and count blocked shots in the players' shot totals. Detected per club
     per match: player feed with != 11 non-substitutes, OR team Blocked Shots > 0 and the players' shots add up to Total
     Shots (blocked included). Handling: starters, formations and the XI come from the LINEUPS feed (11 every match,
     checked in V4), never from the player feed's substitute flag; players' shot totals from drifted club-matches are
     left out (the shots column counts unblocked shots in clean club-matches only; the number left out is printed);
     minutes, key passes, goals and assists are kept (minutes match the lineups, key passes per club-match are the same
     level in drifted and clean rows, goals and assists come from the events).
Python 3.9-safe.
"""
import collections
import datetime as dt
import math
import statistics as st
from zoneinfo import ZoneInfo

LONDON = ZoneInfo("Europe/London")
EASTERN = ZoneInfo("America/New_York")
PERIODS = ["0-15", "16-30", "31-45+", "46-60", "61-75", "76-90+"]
SPLIT_MIN_N = 7            # home/away splits shown only where that side has >= 7 matches
FD_MIN_COVER = 0.85
FD_MIN_ALL = 0.97
FD_MIN_STAT = 0.90
FD_NAMES = {"Hull City": "Hull", "Manchester City": "Man City", "Manchester United": "Man United",
            "Nottingham Forest": "Nott'm Forest", "Newcastle United": "Newcastle", "Wolverhampton Wanderers": "Wolves",
            "Leicester City": "Leicester", "Ipswich Town": "Ipswich", "Leeds United": "Leeds", "Sheffield United": "Sheffield United",
            "Luton Town": "Luton", "West Ham United": "West Ham", "Tottenham Hotspur": "Tottenham"}
# three-letter club codes for the tight form strip (API-Football team id -> code); unknown id = first 3 letters
CODES = {33: "MUN", 34: "NEW", 35: "BOU", 36: "FUL", 39: "WOL", 40: "LIV", 41: "SOU", 42: "ARS", 44: "BUR", 45: "EVE",
         46: "LEI", 47: "TOT", 48: "WHU", 49: "CHE", 50: "MCI", 51: "BHA", 52: "CRY", 55: "BRE", 57: "IPS", 60: "WBA",
         62: "SHU", 63: "LEE", 64: "HUL", 65: "NFO", 66: "AVL", 70: "MID", 71: "NOR", 746: "SUN", 1346: "COV", 1359: "LUT"}
FD_STATS = [("shots", "Total Shots", "S"), ("sot", "Shots on Goal", "ST"), ("corners", "Corner Kicks", "C"),
            ("fouls", "Fouls", "F"), ("yellow", "Yellow Cards", "Y"), ("red", "Red Cards", "R")]


def ordinal(n):
    n = int(n)
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def local_dt(iso, tz=LONDON):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(tz)


def stat(S, k):
    """A team statistic as a number (None when the API has null). '55%' -> 55.0, '1.51' -> 1.51."""
    for x in S["statistics"]:
        if x["type"] == k:
            v = x["value"]
            if v is None:
                return None
            if isinstance(v, str):
                v = v.strip().rstrip("%")
                return float(v) if v else None
            return float(v)
    return None


def period_of(elapsed, extra):
    e = int(elapsed)
    if e <= 15:
        return 0
    if e <= 30:
        return 1
    if e <= 45:              # 45+x (first-half stoppage) stays in 31-45+
        return 2
    if e <= 60:
        return 3
    if e <= 75:
        return 4
    return 5


def tkey(e):
    return (int(e["time"]["elapsed"]), int(e["time"].get("extra") or 0))


# ------------------------------------------------------------------------------------------------ one match, normalised
def phantom_goals(events):
    """Goal events with no player within 1 minute of a VAR cancellation of the same club (rule V1)."""
    cancels = [e for e in events if e["type"] == "Var" and e["detail"] in ("Goal cancelled", "Penalty cancelled")]
    out = []
    for i, e in enumerate(events):
        if e["type"] != "Goal" or e["detail"] == "Missed Penalty" or (e.get("player") or {}).get("id"):
            continue
        if any(c["team"]["id"] == e["team"]["id"] and abs(int(c["time"]["elapsed"]) - int(e["time"]["elapsed"])) <= 1
               for c in cancels):
            out.append(i)
    return out


def normalise(d):
    """One finished match -> a compact dict with everything the reports use, plus its validation notes."""
    fx = d["fixture"]
    hid, aid = d["teams"]["home"]["id"], d["teams"]["away"]["id"]
    when = local_dt(fx["date"])
    M = {"id": fx["id"], "kickoff_utc": fx["date"], "date": when.date().isoformat(), "round": d["league"]["round"],
         "home": hid, "away": aid, "names": {hid: d["teams"]["home"]["name"], aid: d["teams"]["away"]["name"]},
         "score": {hid: d["goals"]["home"], aid: d["goals"]["away"]}, "fails": [], "notes": [], "teams": {}}
    ev = d["events"]
    drop = phantom_goals(ev)
    if drop:
        M["notes"].append(f"V1 rule: dropped {len(drop)} player-less Goal event(s) next to a VAR cancellation "
                          f"(minute {', '.join(str(ev[i]['time']['elapsed']) for i in drop)})")
    ev = [e for i, e in enumerate(ev) if i not in set(drop)]
    goals = sorted([e for e in ev if e["type"] == "Goal" and e["detail"] != "Missed Penalty"], key=tkey)
    cnt = collections.Counter(e["team"]["id"] for e in goals)
    if (cnt[hid], cnt[aid]) != (M["score"][hid], M["score"][aid]):
        M["fails"].append(f"V1 goals in events {cnt[hid]}-{cnt[aid]} vs final score {M['score'][hid]}-{M['score'][aid]}")
    M["goals"] = [{"team": e["team"]["id"], "min": int(e["time"]["elapsed"]), "extra": int(e["time"].get("extra") or 0),
                   "period": period_of(e["time"]["elapsed"], e["time"].get("extra")), "detail": e["detail"],
                   "player": (e.get("player") or {}).get("id"), "player_name": (e.get("player") or {}).get("name"),
                   "assist": (e.get("assist") or {}).get("id"), "assist_name": (e.get("assist") or {}).get("name")}
                  for e in goals]
    S = {s["team"]["id"]: s for s in d["statistics"]}
    L = {x["team"]["id"]: x for x in d["lineups"]}
    P = {x["team"]["id"]: x for x in d["players"]}
    poss = [stat(S[t], "Ball Possession") for t in (hid, aid)]
    if None in poss or abs(sum(poss) - 100) > 1:
        M["fails"].append(f"V2 possession {poss} does not sum to 100")
    for t in (hid, aid):
        o = aid if t == hid else hid
        s = {k: stat(S[t], k) for k in ("Total Shots", "Shots on Goal", "Shots off Goal", "Blocked Shots", "Shots insidebox",
                                         "Shots outsidebox", "Fouls", "Corner Kicks", "Offsides", "Ball Possession",
                                         "Yellow Cards", "Red Cards", "Goalkeeper Saves", "Total passes",
                                         "Passes accurate", "expected_goals")}
        z = lambda k: s[k] if s[k] is not None else 0.0  # noqa: E731  API null = none recorded (cards, offsides)
        if z("Shots on Goal") > z("Total Shots"):
            M["fails"].append(f"V3 {M['names'][t]} shots on target {z('Shots on Goal')} > shots {z('Total Shots')}")
        if s["Passes accurate"] is not None and s["Total passes"] is not None and s["Passes accurate"] > s["Total passes"]:
            M["fails"].append(f"V3 {M['names'][t]} accurate passes > passes")
        lu = L.get(t)
        xi = [p["player"] for p in (lu or {}).get("startXI") or []]
        form = (lu or {}).get("formation") or ""
        try:
            fsum = sum(int(x) for x in form.split("-"))
        except ValueError:
            fsum = -1
        if len(xi) != 11 or fsum != 10:
            M["fails"].append(f"V4 {M['names'][t]} lineup: {len(xi)} starters, formation '{form}'")
        pl = (P.get(t) or {}).get("players") or []
        prow = {}
        for p in pl:
            g = p["statistics"][0]
            prow[p["player"]["id"]] = {
                "name": p["player"]["name"], "minutes": g["games"]["minutes"] or 0, "sub_flag": g["games"]["substitute"],
                "pos": g["games"]["position"], "shots": g["shots"]["total"] or 0, "sot": g["shots"]["on"] or 0,
                "key": g["passes"]["key"] or 0, "goals_api": g["goals"]["total"] or 0, "assists_api": g["goals"]["assists"] or 0}
        no_min = [p["name"] for p in xi if not (prow.get(p["id"]) or {}).get("minutes")]
        if no_min:
            M["fails"].append(f"V4 {M['names'][t]} starters without minutes in the player feed: {no_min}")
        n_start_flag = sum(1 for r in prow.values() if r["sub_flag"] is False)
        pl_shots = sum(r["shots"] for r in prow.values())
        drift = n_start_flag != 11 or (z("Blocked Shots") > 0 and pl_shots == z("Total Shots"))
        if drift:
            M["notes"].append(f"V6 drift: {M['names'][t]} player feed lists {n_start_flag} starters; players' shots "
                              f"{pl_shots:.0f} vs team {z('Total Shots'):.0f} incl. {z('Blocked Shots'):.0f} blocked")
        subs = sorted([e for e in ev if e["type"] == "subst" and e["team"]["id"] == t], key=tkey)
        cards = [e for e in ev if e["type"] == "Card" and e["team"]["id"] == t]
        M["teams"][t] = {
            "opp": o, "home": t == hid, "gf": M["score"][t], "ga": M["score"][o], "stats": s,
            "formation": form, "coach": ((lu or {}).get("coach") or {}).get("name"),
            "xi": [{"id": p["id"], "name": p["name"], "pos": p.get("pos"), "grid": p.get("grid")} for p in xi],
            "players": prow, "drift": drift,
            "subs": [{"min": int(e["time"]["elapsed"]), "extra": int(e["time"].get("extra") or 0)} for e in subs],
            "yellow_events": sum(1 for e in cards if e["detail"] == "Yellow Card"),
            "red_events": sum(1 for e in cards if e["detail"] in ("Red Card", "Second Yellow card")),
            "pens": [e["detail"] for e in ev if e["type"] == "Goal" and e["team"]["id"] == t
                     and e["detail"] in ("Penalty", "Missed Penalty")],
        }
    return M


# ------------------------------------------------------------------------------------------------ cross-check (V5)
def fd_crosscheck(matches, fd):
    """fd: DataFrame of football-data.co.uk E0.csv (only the result and stats columns are read)."""
    idx = {(r.HomeTeam, r.AwayTeam): r for r in fd.itertuples(index=False)}
    agree, total, diffs, xg, unpaired, score_bad = collections.Counter(), collections.Counter(), [], [], [], []
    for M in matches:
        h, a = M["home"], M["away"]
        key = (FD_NAMES.get(M["names"][h], M["names"][h]), FD_NAMES.get(M["names"][a], M["names"][a]))
        r = idx.get(key)
        if r is None:
            unpaired.append(f"{M['date']} {M['names'][h]} v {M['names'][a]}")
            continue
        if (int(r.FTHG), int(r.FTAG)) != (M["score"][h], M["score"][a]):
            score_bad.append(f"{M['date']} {M['names'][h]} v {M['names'][a]}: API {M['score'][h]}-{M['score'][a]}, "
                             f"football-data {int(r.FTHG)}-{int(r.FTAG)}")
        for t, p in ((h, "H"), (a, "A")):
            s = M["teams"][t]["stats"]
            for k, api_k, col in FD_STATS:
                v = s[api_k] or 0
                w = getattr(r, p + col)
                if w != w:          # NaN in the CSV: not comparable
                    continue
                total[k] += 1
                if int(v) == int(w):
                    agree[k] += 1
                else:
                    diffs.append({"match": M["id"], "date": M["date"], "team": M["names"][t], "stat": k,
                                  "api": int(v), "football_data": int(w)})
            fx = getattr(r, p + "xG", None)
            if s["expected_goals"] is not None and fx is not None and fx == fx:
                xg.append((s["expected_goals"], float(fx)))
    n_all = sum(total.values())
    res = {"matches": len(matches), "paired": len(matches) - len(unpaired), "unpaired": unpaired,
           "score_mismatch": score_bad,
           "by_stat": {k: {"agree": agree[k], "n": total[k], "pct": round(100 * agree[k] / total[k], 1) if total[k] else None}
                       for k, _, _ in FD_STATS},
           "all": {"agree": sum(agree.values()), "n": n_all,
                   "pct": round(100 * sum(agree.values()) / n_all, 2) if n_all else None},
           "disagreements": diffs}
    if xg:
        a = [x for x, _ in xg]
        b = [y for _, y in xg]
        ma, mb = st.mean(a), st.mean(b)
        cov = sum((x - ma) * (y - mb) for x, y in xg)
        corr = cov / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
        res["xg"] = {"n": len(xg), "corr": round(corr, 4), "mean_api": round(ma, 3), "mean_football_data": round(mb, 3),
                     "within_0.05": round(sum(1 for x, y in xg if abs(x - y) <= 0.05) / len(xg), 3)}
    fails = []
    if res["paired"] < FD_MIN_COVER * len(matches):
        fails.append(f"V5 only {res['paired']} of {len(matches)} matches found in football-data.co.uk")
    if score_bad:
        fails.append(f"V5 final scores differ from football-data.co.uk: {score_bad}")
    if n_all and sum(agree.values()) < FD_MIN_ALL * n_all:
        fails.append(f"V5 exact agreement {res['all']['pct']}% < {100 * FD_MIN_ALL:.0f}%")
    for k, v in res["by_stat"].items():
        if v["n"] and v["agree"] < FD_MIN_STAT * v["n"]:
            fails.append(f"V5 {k}: exact agreement {v['pct']}% < {100 * FD_MIN_STAT:.0f}%")
    res["fails"] = fails
    return res


# ------------------------------------------------------------------------------------------------ season facts per club
def wdl(gf, ga):
    return "W" if gf > ga else ("D" if gf == ga else "L")


def season_facts(tid, ms):
    """ms: this club's finished league matches (normalised), oldest first."""
    T = [m["teams"][tid] for m in ms]
    O = [m["teams"][m["teams"][tid]["opp"]] for m in ms]
    n = len(ms)
    f = {"n": n}
    res = [wdl(t["gf"], t["ga"]) for t in T]
    f.update(w=res.count("W"), d=res.count("D"), l=res.count("L"), gf=sum(t["gf"] for t in T), ga=sum(t["ga"] for t in T))
    f["pts"] = 3 * f["w"] + f["d"]

    def mean(vals):
        vals = [v for v in vals if v is not None]
        return (sum(vals) / len(vals)) if vals else None

    def tot(rows, k):
        return sum((r["stats"][k] or 0) for r in rows)
    f["poss"] = mean([t["stats"]["Ball Possession"] for t in T])
    f["passes"] = mean([t["stats"]["Total passes"] for t in T])
    tp, ta = tot(T, "Total passes"), tot(T, "Passes accurate")
    f["pass_acc"] = 100 * ta / tp if tp else None
    f["opp_passes"] = mean([o["stats"]["Total passes"] for o in O])
    for side, rows in (("for", T), ("against", O)):
        sh = tot(rows, "Total Shots")
        f[f"shots_{side}"] = sh / n
        f[f"sot_{side}"] = tot(rows, "Shots on Goal") / n
        f[f"blocked_{side}"] = tot(rows, "Blocked Shots") / n
        f[f"inbox_{side}"] = 100 * tot(rows, "Shots insidebox") / sh if sh else None
        f[f"inbox_n_{side}"] = int(tot(rows, "Shots insidebox"))
        f[f"shots_n_{side}"] = int(sh)
        xs = [r["stats"]["expected_goals"] for r in rows if r["stats"]["expected_goals"] is not None]
        f[f"xg_{side}"] = (sum(xs) / len(xs)) if xs else None
        f[f"xg_n_{side}"] = len(xs)
        f[f"corners_{side}"] = tot(rows, "Corner Kicks") / n
        f[f"fouls_{side}"] = tot(rows, "Fouls") / n
        f[f"yellow_{side}"] = tot(rows, "Yellow Cards") / n
        f[f"red_total_{side}"] = int(tot(rows, "Red Cards"))
        f[f"offsides_{side}"] = tot(rows, "Offsides") / n
        pens = [p for r in rows for p in r["pens"]]
        f[f"pens_{side}"] = len(pens)
        f[f"pens_scored_{side}"] = sum(1 for p in pens if p == "Penalty")
    f["goals_for_pm"], f["goals_against_pm"] = f["gf"] / n, f["ga"] / n
    f["yellow_total"] = int(tot(T, "Yellow Cards"))
    # game flow (events)
    sf = cf = 0
    after_sf, after_cf = collections.Counter(), collections.Counter()
    by_p = {"for": [0] * 6, "against": [0] * 6}
    for m in ms:
        g = m["goals"]
        for x in g:
            by_p["for" if x["team"] == tid else "against"][x["period"]] += 1
        if g:
            r = wdl(m["teams"][tid]["gf"], m["teams"][tid]["ga"])
            if g[0]["team"] == tid:
                sf += 1
                after_sf[r] += 1
            else:
                cf += 1
                after_cf[r] += 1
    f["scored_first"], f["conceded_first"], f["goalless"] = sf, cf, n - sf - cf
    f["scored_first_pct"] = 100 * sf / n
    f["after_scoring_first"] = {k: after_sf[k] for k in "WDL"}
    f["after_conceding_first"] = {k: after_cf[k] for k in "WDL"}
    f["pts_after_sf"] = 3 * after_sf["W"] + after_sf["D"]
    f["pts_after_cf"] = 3 * after_cf["W"] + after_cf["D"]
    assert sum(by_p["for"]) == f["gf"] and sum(by_p["against"]) == f["ga"], "goals by period do not add up to the score"
    assert sf + cf + (n - sf - cf) == n
    f["goals_by_period"] = by_p
    f["late_for_share"] = 100 * by_p["for"][5] / f["gf"] if f["gf"] else None
    f["late_against_share"] = 100 * by_p["against"][5] / f["ga"] if f["ga"] else None
    f["first_half_for"] = sum(by_p["for"][:3])
    # subs
    firsts = [t["subs"][0]["min"] for t in T if t["subs"]]
    f["first_sub_median"] = st.median(firsts) if firsts else None
    f["first_sub_n"] = len(firsts)
    f["subs_pm"] = sum(len(t["subs"]) for t in T) / n
    f["subs_before_60_pm"] = sum(1 for t in T for s in t["subs"] if s["min"] < 60) / n
    f["halftime_subs"] = sum(1 for t in T for s in t["subs"] if s["min"] in (45, 46) and not s["extra"])
    # shape
    forms = collections.Counter(t["formation"] for t in T)
    f["formations"] = [{"formation": k, "n": v} for k, v in forms.most_common()]
    starts = collections.Counter(p["id"] for t in T for p in t["xi"])
    f["distinct_starters"] = len(starts)
    f["distinct_xis"] = len({frozenset(p["id"] for p in t["xi"]) for t in T})
    f["unchanged_xi"] = sum(1 for a, b in zip(T, T[1:]) if {p["id"] for p in a["xi"]} == {p["id"] for p in b["xi"]})
    f["changes_pm"] = (sum(len({p["id"] for p in b["xi"]} - {p["id"] for p in a["xi"]}) for a, b in zip(T, T[1:]))
                       / (n - 1)) if n > 1 else None
    f["coach_last"] = T[-1]["coach"]
    # home / away splits
    sp = {}
    for side, flag in (("home", True), ("away", False)):
        idx = [i for i, t in enumerate(T) if t["home"] is flag]
        k = len(idx)
        rows_t, rows_o = [T[i] for i in idx], [O[i] for i in idx]
        if not k:
            sp[side] = {"n": 0}
            continue
        r = [wdl(t["gf"], t["ga"]) for t in rows_t]
        xf = [t["stats"]["expected_goals"] for t in rows_t if t["stats"]["expected_goals"] is not None]
        xa = [t["stats"]["expected_goals"] for t in rows_o if t["stats"]["expected_goals"] is not None]
        sp[side] = {"n": k, "w": r.count("W"), "d": r.count("D"), "l": r.count("L"),
                    "ppm": (3 * r.count("W") + r.count("D")) / k,
                    "gf": sum(t["gf"] for t in rows_t) / k, "ga": sum(t["ga"] for t in rows_t) / k,
                    "poss": mean([t["stats"]["Ball Possession"] for t in rows_t]),
                    "shots_for": tot(rows_t, "Total Shots") / k, "shots_against": tot(rows_o, "Total Shots") / k,
                    "xg_for": (sum(xf) / len(xf)) if xf else None, "xg_against": (sum(xa) / len(xa)) if xa else None,
                    "xg_n": min(len(xf), len(xa))}
    f["splits"] = sp
    f["drift_matches"] = sum(1 for t in T if t["drift"])
    return f


def last_matches(tid, ms, k=5):
    out = []
    for m in ms[-k:]:
        t = m["teams"][tid]
        o = t["opp"]
        out.append({"date": m["date"], "opp": o, "opp_name": m["names"][o], "home": t["home"], "gf": t["gf"], "ga": t["ga"],
                    "res": wdl(t["gf"], t["ga"]), "poss": t["stats"]["Ball Possession"], "shots": t["stats"]["Total Shots"],
                    "shots_against": m["teams"][o]["stats"]["Total Shots"], "xg": t["stats"]["expected_goals"],
                    "xg_against": m["teams"][o]["stats"]["expected_goals"], "formation": t["formation"]})
    return out


def players_facts(tid, ms):
    """Per player (this club only): starts (lineups), minutes, goals + assists (events, no own goals), unblocked shots
    in clean club-matches, key passes. Per 90 = shots per 90 over the minutes of the clean club-matches + key passes
    per 90 over all minutes (both sides of the sum on their own sample). Sorted by involvement = per 90 x minutes / 90,
    i.e. key passes + shots scaled from the clean matches to all minutes. Position letter: the lineups feed at the
    player's latest start (the same source as the usual XI), else the player feed."""
    P = {}
    lineup_pos = {}
    shots_left_out = 0
    for m in ms:
        t = m["teams"][tid]
        xi = {p["id"] for p in t["xi"]}
        for p in t["xi"]:
            if p.get("pos"):
                lineup_pos[p["id"]] = p["pos"]
        for pid, r in t["players"].items():
            if not r["minutes"]:
                continue
            q = P.setdefault(pid, {"id": pid, "name": r["name"], "pos": r["pos"], "apps": 0, "starts": 0, "minutes": 0,
                                   "goals": 0, "assists": 0, "pens": 0, "shots": 0, "sot": 0, "key": 0,
                                   "shot_matches": 0, "shot_minutes": 0, "goals_api": 0, "assists_api": 0})
            q["name"], q["pos"] = r["name"], r["pos"] or q["pos"]
            q["apps"] += 1
            q["starts"] += pid in xi
            q["minutes"] += r["minutes"]
            q["key"] += r["key"]
            q["goals_api"] += r["goals_api"]
            q["assists_api"] += r["assists_api"]
            if t["drift"]:
                shots_left_out += 1
            else:
                q["shots"] += r["shots"]
                q["sot"] += r["sot"]
                q["shot_matches"] += 1
                q["shot_minutes"] += r["minutes"]
        for g in m["goals"]:
            if g["team"] != tid or g["detail"] == "Own Goal":
                continue
            if g["player"] in P:
                P[g["player"]]["goals"] += 1
                P[g["player"]]["pens"] += g["detail"] == "Penalty"
            if g["assist"] and g["assist"] in P and g["detail"] != "Penalty":
                P[g["assist"]]["assists"] += 1
    for q in P.values():
        shots90 = 90 * q["shots"] / q["shot_minutes"] if q["shot_minutes"] else 0.0
        key90 = 90 * q["key"] / q["minutes"] if q["minutes"] else 0.0
        q["inv_p90"] = shots90 + key90
        q["involvement"] = q["inv_p90"] * q["minutes"] / 90
        q["pos_feed"] = q["pos"]
        q["pos"] = lineup_pos.get(q["id"]) or q["pos"]
    rows = sorted(P.values(), key=lambda q: (-q["involvement"], -q["minutes"]))
    return rows, shots_left_out


def usual_xi(tid, ms):
    """Starters by number of starts (lineups feed), with the position letter of their latest start. Ties: starts in
    the last five, then league minutes, then name (never insertion order)."""
    c, pos, name, last5, mins = collections.Counter(), {}, {}, collections.Counter(), collections.Counter()
    for i, m in enumerate(ms):
        t = m["teams"][tid]
        for pid, r in t["players"].items():
            mins[pid] += r["minutes"] or 0
        for p in t["xi"]:
            c[p["id"]] += 1
            pos[p["id"]] = p["pos"]
            name[p["id"]] = p["name"]
            if i >= len(ms) - 5:
                last5[p["id"]] += 1
    order = sorted(c, key=lambda k: (-c[k], -last5[k], -mins[k], name[k] or ""))
    return [{"id": k, "name": name[k], "pos": pos[k], "starts": c[k], "starts_last5": last5[k], "minutes": mins[k]}
            for k in order]


# ------------------------------------------------------------------------------------------------ ranks + keys
RANKED = [  # key, label, unit format, category, plain words for higher/lower
    ("poss", "Possession", "{:.1f}%", "ball"),
    ("passes", "Passes per match", "{:.0f}", "ball"),
    ("pass_acc", "Pass accuracy", "{:.1f}%", "ball"),
    ("shots_for", "Shots per match", "{:.1f}", "attack"),
    ("sot_for", "Shots on target per match", "{:.1f}", "attack"),
    ("inbox_for", "Share of shots from inside the box", "{:.1f}%", "attack"),
    ("xg_for", "Expected goals per match", "{:.2f}", "attack"),
    ("goals_for_pm", "Goals per match", "{:.2f}", "attack"),
    ("shots_against", "Shots allowed per match", "{:.1f}", "defence"),
    ("sot_against", "Shots on target allowed per match", "{:.1f}", "defence"),
    ("inbox_against", "Share of shots allowed from inside the box", "{:.1f}%", "defence"),
    ("xg_against", "Expected goals allowed per match", "{:.2f}", "defence"),
    ("goals_against_pm", "Goals allowed per match", "{:.2f}", "defence"),
    ("corners_for", "Corners per match", "{:.1f}", "setpiece"),
    ("corners_against", "Corners allowed per match", "{:.1f}", "setpiece"),
    ("scored_first_pct", "Scored first", "{:.0f}%", "flow"),
    ("late_for_share", "Share of goals scored from the 76th minute", "{:.0f}%", "flow"),
    ("late_against_share", "Share of goals allowed from the 76th minute", "{:.0f}%", "flow"),
    ("fouls_for", "Fouls committed per match", "{:.1f}", "discipline"),
    ("yellow_for", "Yellow cards per match", "{:.2f}", "discipline"),
    ("first_sub_median", "Minute of the first substitution (median)", "{:.0f}", "subs"),
    ("distinct_starters", "Different starters used", "{:.0f}", "shape"),
]
RANK_META = {k: (lab, fmt, cat) for k, lab, fmt, cat in RANKED}


def league_ranks(F):
    """F: {tid: season facts}. Adds f['ranks'][k] = {hi, lo, tie, z} (hi: 1 = highest value of 20) and returns the
    league table of means / sds per metric."""
    L = {}
    for k, _, _, _ in RANKED:
        vals = {t: f[k] for t, f in F.items() if f.get(k) is not None}
        if len(vals) < 2:
            continue
        mu = st.mean(vals.values())
        sd = st.pstdev(vals.values())
        L[k] = {"mean": mu, "sd": sd, "n_teams": len(vals), "min": min(vals.values()), "max": max(vals.values())}
        for t, v in vals.items():
            hi = 1 + sum(1 for x in vals.values() if x > v + 1e-9)
            lo = 1 + sum(1 for x in vals.values() if x < v - 1e-9)
            tie = sum(1 for x in vals.values() if abs(x - v) <= 1e-9) > 1
            F[t].setdefault("ranks", {})[k] = {"hi": hi, "lo": lo, "tie": tie, "z": (v - mu) / sd if sd else 0.0}
    return L


RANK_ENDS = {"first_sub_median": ("latest", "earliest")}  # plain words for the two ends where high/low read oddly


def rank_words(r, n=20, metric=None):
    """'the highest', '2nd-highest', 'joint 3rd-lowest' ... the nearer end of the table."""
    hi_w, lo_w = RANK_ENDS.get(metric, ("highest", "lowest"))
    j = "joint " if r["tie"] else ""
    if r["hi"] <= r["lo"]:
        return f"{j}{'' if r['hi'] == 1 else ordinal(r['hi']) + '-'}{hi_w}"
    return f"{j}{'' if r['lo'] == 1 else ordinal(r['lo']) + '-'}{lo_w}"


STANDOUT_Z = 1.0      # a key is said to "stand out" only at |z| >= 1.0 (population SD over the 20 clubs)
KEY_MIN_GOALS = 15    # a goal-share key (late goals scored / allowed) needs at least this many club goals behind it
KEY_MIN_BINOM_Z = 2.0  # a count-share key must be beyond binomial noise: |p - league rate| / sqrt(rate(1-rate)/n)
                       # >= 2.0 (re-audit 12/10); otherwise it stays in the game-flow section only


def count_share(k, f):
    """(successes, trials) for the count-share measures, else None: late-goal shares (goals from the 76th minute /
    the club's goals on that side) and scoring first (matches the club scored first / matches)."""
    if k == "late_for_share":
        return f["goals_by_period"]["for"][5], f["gf"]
    if k == "late_against_share":
        return f["goals_by_period"]["against"][5], f["ga"]
    if k == "scored_first_pct":
        return f["scored_first"], f["n"]
    return None


def binom_z(x, n, rate):
    """z of the club's share x/n against the league rate (rate = the mean of the 20 clubs' shares, 0-1)."""
    if not n or rate <= 0 or rate >= 1:
        return 0.0
    return (x / n - rate) / math.sqrt(rate * (1 - rate) / n)


def rank_hi(r):
    return ("=" if r["tie"] else "") + ordinal(r["hi"])


def fmt(k, v):
    return RANK_META[k][1].format(v)


KEY_TITLE = {  # short headings for the keys (the text under each states the full measure)
    "poss": "Possession", "passes": "Passes", "pass_acc": "Pass accuracy", "shots_for": "Shots",
    "sot_for": "Shots on target", "inbox_for": "Shots from inside the box", "xg_for": "Expected goals",
    "goals_for_pm": "Goals scored", "shots_against": "Shots allowed", "sot_against": "Shots on target allowed",
    "inbox_against": "Box shots allowed", "xg_against": "Expected goals allowed", "goals_against_pm": "Goals allowed",
    "corners_for": "Corners won", "corners_against": "Corners allowed", "scored_first_pct": "Scoring first",
    "late_for_share": "Late goals scored", "late_against_share": "Late goals allowed", "fouls_for": "Fouls committed",
    "yellow_for": "Yellow cards", "first_sub_median": "First substitution", "distinct_starters": "Starters used"}
KEY_CATS = {"ball": "Ball", "attack": "Chances created", "defence": "Chances allowed", "setpiece": "Set pieces",
            "flow": "Game flow", "discipline": "Discipline", "subs": "Substitutions", "shape": "Selection"}


def key_candidates(name, f, L, other_name, of):
    """Every ranked metric with |z| as the score; text = fact, n, rank of 20, league average, and the other club's
    figure on the same measure. No advice, no forecast."""
    out = []
    for k, lab, fm, cat in RANKED:
        if k not in f.get("ranks", {}) or f.get(k) is None:
            continue
        r = f["ranks"][k]
        cs = count_share(k, f)
        zb = None
        if cs is not None:
            zb = binom_z(cs[0], cs[1], L[k]["mean"] / 100)
            if abs(zb) < KEY_MIN_BINOM_Z:
                continue
        sample = f"{f['n']} matches"
        if k.startswith("xg_"):
            sample = f"{f['xg_n_' + k.split('_')[1]]} matches with xG"
        if k == "late_for_share":
            if f["gf"] < KEY_MIN_GOALS:
                continue
            sample = f"{f['goals_by_period']['for'][5]} of {f['gf']} goals, 76th minute on"
        if k == "late_against_share":
            if f["ga"] < KEY_MIN_GOALS:
                continue
            sample = f"{f['goals_by_period']['against'][5]} of {f['ga']} goals, 76th minute on"
        if k == "scored_first_pct":
            sample = f"{f['scored_first']} of {f['n']} matches"
        if k == "first_sub_median":
            sample = f"{f['first_sub_n']} matches"
        text = (f"{name}: {fm.format(f[k])} ({sample}), the {rank_words(r, metric=k)} of 20; league average "
                f"{fm.format(L[k]['mean'])}.")
        if of is not None and of.get(k) is not None and k in of.get("ranks", {}):
            text += f" {other_name}: {fm.format(of[k])}, {rank_words(of['ranks'][k], metric=k)}."
        title = f"{KEY_TITLE.get(k, lab)}: {rank_words(r, metric=k)} of 20"
        out.append({"metric": k, "category": cat, "category_label": KEY_CATS[cat], "score": round(abs(r["z"]), 3),
                    "stands_out": abs(r["z"]) >= STANDOUT_Z,
                    "z_binom": None if zb is None else round(zb, 3),
                    "z": round(r["z"], 3), "rank_high": r["hi"], "rank_low": r["lo"], "tie": r["tie"],
                    "value": round(f[k], 3), "league_mean": round(L[k]["mean"], 3), "title": title, "text": text})
    out.sort(key=lambda c: -c["score"])
    return out


def pick_keys(cands, n=3):
    seen, out = set(), []
    for c in cands:
        if c["category"] in seen:
            continue
        out.append(c)
        seen.add(c["category"])
        if len(out) == n:
            break
    return out


def table_places(F, names):
    """League table on points, goal difference, goals scored (then name); 1 = top."""
    order = sorted(F, key=lambda t: (-F[t]["pts"], -(F[t]["gf"] - F[t]["ga"]), -F[t]["gf"], names[t]))
    return {t: i + 1 for i, t in enumerate(order)}
