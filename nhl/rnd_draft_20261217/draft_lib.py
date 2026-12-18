#!/usr/bin/env python3
"""Shared loader for the NHL draft research (2026-12-17): picks + career pages from build_dataset.py's cache -> pandas.

Used by analyze_dataset.py (e_computed_tables.md) and predictors.py (f_predictor_tables.md). No network calls.

Key rules (documented in e_computed_tables.md / f_predictors.md):
- Classes 2005-2019. Outcome = NHL regular-season GP in season start years Y..Y+6 (first 7 seasons after a June-Y draft).
- The 2 FORFEIT rows (no player) are dropped. 8 players were drafted twice: the earlier (lapsed) selection is dropped,
  the later one kept, so each player appears once.
- Season rows: gameTypeId 2 (regular season) only. Rows with no gamesPlayed field are ignored.
- Each leagueAbbrev is mapped to a GROUP (e.g. 'Sweden J20') and a FAMILY (e.g. 'Europe junior (U20)'). International
  tournaments, all-star/select events and club cups are flagged TOURNAMENT and never count as a player's league.
  USNTDP rows are recognised by league (U-18, U-17, USDP, NTDP, USNTDP Juniors) or by the team name in USHL/NAHL rows
  (USNTDP, U.S. National U18/U17 Team, USAHNTDP), and all USNTDP rows in a season are combined into one 'USNTDP' line.
- Draft-season league = the non-tournament group with the most games in the season ending in the draft year
  (2014-15 for the 2015 draft), summing rows of the same group (trades). Ties: more points, then first listed.
"""
import glob
import gzip
import json
import os
from collections import defaultdict
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
FIRST_CLASS, LAST_CLASS, WINDOW = 2005, 2019, 7

# ---- league mapping: leagueAbbrev -> (group, family) -------------------------------------------------------------
FAM_CHL, FAM_USHL, FAM_NTDP, FAM_NCAA = "CHL", "USHL", "USNTDP", "NCAA"
FAM_JRA, FAM_USHS, FAM_USJR, FAM_MIDGET = "Canadian junior A", "US high school/prep", "US junior (other)", "NA midget/prep/junior B"
FAM_EUTOP, FAM_EU2, FAM_EULOW = "Europe men's top league", "Europe men's 2nd tier", "Europe men's lower tier"
FAM_EUJR, FAM_EU18 = "Europe junior (U20)", "Europe U18"
FAM_NAPRO = "NA pro (AHL/minor)"


def _m(fam, group, *abbrevs):
    return {a: (group, fam) for a in abbrevs}


LEAGUE = {}
for d in (
    _m(FAM_CHL, "OHL", "OHL"), _m(FAM_CHL, "WHL", "WHL"), _m(FAM_CHL, "QMJHL", "QMJHL"),
    _m(FAM_USHL, "USHL", "USHL"),
    _m(FAM_NTDP, "USNTDP", "U-18", "U-17", "USDP", "NTDP", "USNTDP Juniors", "USNDT", "U.S. National U18 Team"),
    _m(FAM_NCAA, "NCAA", "NCAA", "ECAC", "WCHA", "CCHA", "H-East", "Hockey East", "Big Ten", "Big-10", "BIG10", "NCHC", "AHA",
       "CHA", "Atlantic Hockey", "NCAA-2", "US WEST"),
    _m(FAM_JRA, "Canadian junior A", "BCHL", "AJHL", "OPJHL", "ON-Jr.A", "OJHL", "CCHL", "CJHL", "SJHL", "MJHL", "QJHL",
       "QJAAAHL", "MJAHL", "MJrHL", "NOJHL", "SIJHL", "OJAHL", "CSJHL"),
    _m(FAM_USHS, "US high school/prep", "UMHSEL", "UMHSEHL", "UMWEHL", "USHS-Prep", "MNHP-HS"),
    _m(FAM_USJR, "US junior (other)", "NAHL", "EJHL", "EmJHL", "AtJHL", "MtJHL", "EHL", "USPHL", "NCDC", "USPHL Premier", "MNJHL",
       "NA3HL"),
    _m(FAM_MIDGET, "NA midget/prep/junior B", "QAAA", "QMAAA", "QM18AAA", "AMHL", "SMHL", "SMAAAHL", "GTHL", "MMHL", "MU18HL",
       "BCMML", "BCEHL U18", "ALLIANCE U18", "GNML", "NSMHL", "NSMMHL", "NBPEIMMHL", "EMHA", "AEHL U18", "TCQ-W", "CSSHL",
       "CSSHL U18", "T1EHL", "T1EHL 16U", "T1EHL 18U", "MWEHL", "HPHL", "HPHL 16U", "AYHL", "AYHL 16U", "AYHL 18U", "MHSL U18",
       "MHSL U16", "18U AAA", "16U AAA", "NAPHL", "NAPHL 18U", "EHF 18U Elite", "ECEL 16U", "ECEL 18U", "EJEPL 16U",
       "USPHL 18U", "USPHL 16U", "MAHL", "GLHL", "EHL Midget", "CAHS", "CISAA", "PSHF U18", "Other", "KIJHL", "VIJHL", "PIJHL",
       "OJHL-B", "OJHL-C", "OJHL-D", "GOJHL", "ON-Jr.B", "OHA-B", "MJBHL", "CHA Jr. B", "PJHL", "MPHL", "Midget", "Bantam",
       "GTMMHL", "AMBHL", "T1EBHL", "T1EMBHL", "SBAAHL", "WBAAA", "PCBHL", "GTHL U16"),
    # Sweden
    _m(FAM_EUTOP, "SHL", "SHL", "Sweden", "Elitserien", "SweHL"),
    _m(FAM_EU2, "HockeyAllsvenskan", "Sweden-2", "HockeyAllsvenskan", "Allsvenskan", "Sweden-Q"),
    _m(FAM_EULOW, "Sweden 3rd tier", "Sweden-3", "HockeyEttan", "Division 1", "Division 2"),
    _m(FAM_EUJR, "Sweden J20", "Swe-Jr.", "J20 SuperElit", "SuperElit", "J20 Nationell", "J20 Elit", "20 Elit", "J20 Region",
       "J20 Div.1"),
    _m(FAM_EU18, "Sweden J18", "Swe-U18", "J18 Elit", "J18 Allsvenskan", "J18 Nationell", "J18 Region", "J18 Div.1", "U16 Elit"),
    # Finland
    _m(FAM_EUTOP, "Liiga", "Liiga", "SM-liiga", "SM-Liiga", "Finland"),
    _m(FAM_EU2, "Mestis", "Finland-2", "Mestis"),
    _m(FAM_EULOW, "Finland 3rd+ tier", "Finland-3", "Finland-4", "Finland-5", "Suomi-sarja"),
    _m(FAM_EUJR, "Finland U20", "Fin-Jr.", "U20 SM-liiga", "U20 SM-sarja", "Jr. A SM-liiga", "U20 Mestis"),
    _m(FAM_EU18, "Finland U18", "Fin-U18", "U18 SM-sarja", "U18 Mestis", "Fin-U17", "U17 SM-sarja", "Jr. C SM-sarja"),
    # Russia
    _m(FAM_EUTOP, "KHL", "KHL", "Rus-KHL", "Russia"),
    _m(FAM_EU2, "VHL", "Russia-2", "VHL"),
    _m(FAM_EULOW, "Russia 3rd tier (farm)", "Russia-3", "Russia3"),
    _m(FAM_EUJR, "Russia junior (MHL)", "MHL", "Russia-Jr.", "NMHL", "Russia-Jr. B", "Rus-Jr.B", "Rus-Jr. B"),
    _m(FAM_EU18, "Russia U18", "Russia U17", "Russia U18", "Rus-U18", "Russia U16"),
    # Czechia / Slovakia
    _m(FAM_EUTOP, "Czech Extraliga", "CzRep", "Czechia", "Czech"),
    _m(FAM_EU2, "Czech 2nd tier", "CzRep-2", "Czechia2", "Czech2", "CzRep-Q"),
    _m(FAM_EULOW, "Czech 3rd tier", "CzRep-3", "Czechia3"),
    _m(FAM_EUJR, "Czech U20", "CzRep-Jr.", "Czechia U20", "Czech U20", "Czechia U19"),
    _m(FAM_EU18, "Czech U18", "CzR-U18", "Czechia U18", "Czech U18", "CzR-U17", "Czech U16"),
    _m(FAM_EUTOP, "Slovak Extraliga", "Slovakia"),
    _m(FAM_EU2, "Slovak 2nd tier", "Slovak-2", "Slovakia2"),
    _m(FAM_EUJR, "Slovak U20", "Slovak-Jr.", "Slovakia U20"),
    _m(FAM_EU18, "Slovak U18", "Svk-U18", "Slovakia U18"),
    # Switzerland / Germany / Austria
    _m(FAM_EUTOP, "Swiss NL", "Swiss", "NLA", "NL", "National League"),
    _m(FAM_EU2, "Swiss 2nd tier", "Swiss-2", "NLB", "SL"),
    _m(FAM_EULOW, "Swiss 3rd tier", "Swiss-3", "MyHL"),
    _m(FAM_EUJR, "Swiss U20", "Swiss-Jr.", "Elite Jr. A", "U20-Elit"),
    _m(FAM_EU18, "Swiss U18", "Swiss-U18", "Swiss-U17", "Elite Novizen", "U17-Elit"),
    _m(FAM_EUTOP, "DEL", "Germany", "DEL"),
    _m(FAM_EU2, "DEL2", "German-2", "DEL2"),
    _m(FAM_EULOW, "Germany 3rd tier", "German-3", "Germany3"),
    _m(FAM_EUJR, "Germany junior", "Ger-Jr.", "DNL"),
    _m(FAM_EUTOP, "Austria ICEHL", "ICEHL", "EBEL", "Austria"),
    # other Europe
    _m(FAM_EUTOP, "Europe other men", "Denmark", "Norway", "Latvia", "Belarus", "Slovenia", "EIHL", "Ligue Magnus", "EEHL", "Poland",
       "Kazakhstan", "Italy", "France", "Hungary"),
    _m(FAM_EULOW, "Europe other men lower", "Belarus Vysshaya", "Den-2", "Norway-2", "Latvia2", "Belarus-2", "Denmark2", "EPIHL",
       "EEHL-B", "AlpsHL", "Erste Liga"),
    _m(FAM_EUJR, "Europe other junior", "Norway-Jr.", "Latvia-Jr.", "Sloven-Jr.", "Den Jr.", "Austria Jr.", "Austria-Jr.",
       "Denmark U20", "France U22", "ICEYSL", "RBHS-Jr."),
    _m(FAM_EU18, "Europe other U18", "France U18", "Austria-U18", "Aust-U18", "Latvia-U18", "Nor-U18", "Norway-U17", "Nor-U17",
       "Den-U17", "ICEJL", "RBHRCU18"),
    # North American pro (post-draft network only)
    _m(FAM_NAPRO, "AHL", "AHL"),
    _m(FAM_NAPRO, "ECHL", "ECHL"),
    _m(FAM_NAPRO, "NA minor pro/senior", "CHL", "SPHL", "LNAH", "IHL", "UHL", "FHL"),
    _m("Canadian university", "U Sports", "USports", "CIS"),
    _m("NHL", "NHL", "NHL"),
):
    LEAGUE.update(d)

# Test-time label mapping (PREREG sections 2 and 9 step 3, 2026-12-17): labels unknown to the frozen map, each mapped by its
# name to an EXISTING group (no new group, no new factor). Reasons and the labels left unmapped are listed in RESULTS.md.
for _lab, _grp in {
    "U20 Nationell": "Sweden J20", "U20 Div.1": "Sweden J20", "U18 Nationell": "Sweden J18", "U18 Region": "Sweden J18",
    "U18 Div.1": "Sweden J18", "Division 4": "Sweden 3rd tier", "II-divisioona": "Finland 3rd+ tier", "U19 Ylempi": "Finland U20",
    "Czechia U17": "Czech U18", "Czechia U20 2": "Czech U20", "Czechia U20 3": "Czech U20", "Slovakia U20 2": "Slovak U20",
    "Russia U17 2": "Russia U18", "DNL U20": "Germany junior", "Germany4": "Germany 3rd tier", "Germany U17": "Europe other U18",
    "U21-Elit": "Swiss U20", "U20-Top": "Swiss U20", "Austria U20": "Europe other junior", "Austria U18i": "Europe other U18",
    "Austria U17": "Europe other U18", "EBJL": "Europe other U18", "Norway U20": "Europe other junior",
    "Norway U21": "Europe other junior", "Norway U18": "Europe other U18", "Latvia U17": "Europe other U18",
    "Belarus U18": "Europe other U18", "Belarus2": "Europe other men lower", "Ukraine": "Europe other men",
    "Kazakhstan Jastar": "Europe other junior", "Kazakhstan U20": "Europe other junior",
    "U18 AAA": "NA midget/prep/junior B", "PPHL 18U": "NA midget/prep/junior B", "BEAST 18U": "NA midget/prep/junior B",
    "BEAST 16U": "NA midget/prep/junior B", "HPHL 18U": "NA midget/prep/junior B", "NAPHL 16U": "NA midget/prep/junior B",
    "THF 18U": "NA midget/prep/junior B", "WSI U17": "NA midget/prep/junior B", "WYC U17": "NA midget/prep/junior B",
    "EHF 18U": "NA midget/prep/junior B", "ETAHL U18": "NA midget/prep/junior B", "GTHL U18": "NA midget/prep/junior B",
    "NBPEIMU18HL": "NA midget/prep/junior B",
}.items():
    LEAGUE[_lab] = next(v for v in LEAGUE.values() if v[0] == _grp)

# International / select / cup events: never a player's league. INTL_* feed the separate tournament features.
INTL_U18_TOP = {"WJ18-A", "WJC-18", "Ivan Hlinka Memorial", "Hlinka Gretzky Cup"}
INTL_U20_TOP = {"WJC-A", "WJC-20"}
INTL_MEN = {"WC", "WC-A", "OG"}
INTL_OTHER = {"WJ18-B", "WJC-B", "WJC-18 D1A", "WJC-18 D1B", "WJC-18 D1", "WJC-18 D2A", "WJC-20 D1A", "WJC-20 D1B", "WJC-20 D2A",
              "WC D1A", "WHC-17", "WJAC-19", "EHT", "EYOF", "U17-Dev", "U18-Dev", "USA-S17", "USA-S16", "MNHP-17", "MNHP-16",
              "Exhib.", "JCWC", "Champions HL", "M-Cup", "Memorial Cup", "Spengler Cup", "Continental Cup", "Suomen Cup",
              "RB-Cup", "BelOpen", "WJAC", "U17 WHC", "WHC-17 D1", "Olympics", "Hlinka Gretzky", "WJ18-D1"}
TOURNAMENT = INTL_U18_TOP | INTL_U20_TOP | INTL_MEN | INTL_OTHER
NTDP_TEAMS = ("USNTDP", "U.S. National", "USAHNTDP", "USA U-18", "USA U-17", "US National")
HS_PREFIX = ("High-", "HIGH-", "USHS-")
MINOR_PREFIX = ("Minor-",)


def classify(abbrev, team):
    """(group, family) for a season row, or ('TOURNAMENT', kind) or (None, None) for unmapped."""
    if abbrev in TOURNAMENT or (abbrev or "").startswith(("WJC", "WJ18", "WC ")):
        kind = ("U18 top" if abbrev in INTL_U18_TOP else "U20 top" if abbrev in INTL_U20_TOP else
                "men" if abbrev in INTL_MEN else "other")
        return "TOURNAMENT", kind
    if abbrev in ("USHL", "NAHL", "U-18", "U-17") and any(t in (team or "") for t in NTDP_TEAMS):
        return "USNTDP", FAM_NTDP
    if abbrev in LEAGUE:
        return LEAGUE[abbrev]
    if abbrev and abbrev.startswith(HS_PREFIX):
        canada = abbrev.split("-", 1)[1] in ("ON", "QC", "QU", "AB", "BC", "SK", "MB", "NS", "NB")
        return ("NA midget/prep/junior B", FAM_MIDGET) if canada else ("US high school/prep", FAM_USHS)
    if abbrev and abbrev.startswith(MINOR_PREFIX):
        return "NA midget/prep/junior B", FAM_MIDGET
    return None, None


# ---- loading --------------------------------------------------------------------------------------------------------
def first_time_eligible(birth, y):
    """True if 18 by Sept 15 of draft year Y and not yet 19 on that date (born Sept 16, Y-19 .. Sept 15, Y-18)."""
    return date(y - 19, 9, 15) < birth <= date(y - 18, 9, 15)


def season_rows(d):
    """Regular-season rows with a games count, each tagged with group/family."""
    out = []
    for s in d.get("seasonTotals", []):
        if s.get("gameTypeId") != 2 or s.get("gamesPlayed") is None:
            continue
        team = (s.get("teamName") or {}).get("default", "")
        g, fam = classify(s.get("leagueAbbrev"), team)
        out.append({"season": s["season"] // 10000, "abbrev": s.get("leagueAbbrev"), "team": team, "group": g, "family": fam,
                    "gp": s.get("gamesPlayed") or 0, "g": s.get("goals") or 0, "a": s.get("assists") or 0,
                    "pts": s.get("points") or 0})
    return out


# The player pages carry the same league under an old and a new label in some seasons (e.g. 'Sweden-2' and
# 'HockeyAllsvenskan' for the same 51-56 games). Labels in one ALIAS set are never summed: the label with the most games wins.
# TOTAL labels are season totals of their group's other rows (USDP/NTDP = USHL + U-18 schedule; Swe-U18 = J18 Elit + J18
# Allsvenskan): the group's games = max(total label, sum of the component labels).
ALIASES = [
    {"Sweden", "SHL", "Elitserien", "SweHL"}, {"Sweden-2", "HockeyAllsvenskan", "Allsvenskan"},
    {"Swe-Jr.", "J20 SuperElit", "SuperElit"}, {"Finland", "Liiga", "SM-liiga", "SM-Liiga"}, {"Finland-2", "Mestis"},
    {"Fin-Jr.", "U20 SM-liiga", "U20 SM-sarja", "Jr. A SM-liiga"}, {"Fin-U18", "U18 SM-sarja"},
    {"Russia", "KHL", "Rus-KHL"}, {"Russia-2", "VHL"}, {"Russia-3", "Russia3"}, {"Russia-Jr.", "MHL"},
    {"CzRep", "Czechia", "Czech"}, {"CzRep-2", "Czechia2", "Czech2"}, {"CzRep-3", "Czechia3"},
    {"CzRep-Jr.", "Czechia U20", "Czech U20"}, {"CzR-U18", "Czechia U18", "Czech U18"},
    {"Swiss", "NLA", "NL", "National League"}, {"Swiss-2", "NLB", "SL"}, {"Swiss-Jr.", "Elite Jr. A", "U20-Elit"},
    {"Germany", "DEL"}, {"German-2", "DEL2"}, {"German-3", "Germany3"}, {"Ger-Jr.", "DNL"}, {"EBEL", "ICEHL"},
    {"Slovak-Jr.", "Slovakia U20"}, {"Svk-U18", "Slovakia U18"}, {"UMHSEL", "UMHSEHL"}, {"CAHS", "CISAA"},
    {"WJ18-A", "WJC-18"}, {"Ivan Hlinka Memorial", "Hlinka Gretzky Cup"}, {"WJC-A", "WJC-20"}, {"WC", "WC-A"},
]
ALIAS_OF = {a: i for i, s in enumerate(ALIASES) for a in s}
TOTAL_LABELS = {"USNTDP": {"USDP", "NTDP"}, "Sweden J18": {"Swe-U18"}}


def _dedupe_same_label(rows):
    """Drop a row that repeats another row of the same label (same games, points within 2): renamed-team duplicates."""
    keep = []
    for r in rows:
        dup = next((k for k in keep if k["abbrev"] == r["abbrev"] and k["gp"] == r["gp"] and k["gp"] >= 10
                    and abs(k["pts"] - r["pts"]) <= 2 and k["team"] != r["team"]), None)
        if dup is None:
            keep.append(r)
        elif r["pts"] > dup["pts"]:
            keep[keep.index(dup)] = r
    return keep


def combine(rows):
    """[gp, g, a, pts] for rows of one group in one season, applying the alias/total rules."""
    by_label = {}
    for r in _dedupe_same_label(rows):
        v = by_label.setdefault(r["abbrev"], [0, 0, 0, 0])
        v[0] += r["gp"]; v[1] += r["g"]; v[2] += r["a"]; v[3] += r["pts"]
    best = {}
    for lab, v in by_label.items():  # alias sets: keep the label with the most games
        k = ALIAS_OF.get(lab, lab)
        if k not in best or v[0] > best[k][0]:
            best[k] = v
    return [sum(v[i] for v in best.values()) for i in range(4)], by_label


def season_by_group(rows, start):
    """{group: [gp, g, a, pts, family]} for domestic (non-tournament, mapped) rows of season `start`."""
    groups = defaultdict(list)
    for r in rows:
        if r["season"] == start and r["group"] not in (None, "TOURNAMENT"):
            groups[r["group"]].append(r)
    agg = {}
    for grp, rs in groups.items():
        tot_labels = TOTAL_LABELS.get(grp, set())
        comp, _ = combine([r for r in rs if r["abbrev"] not in tot_labels])
        tot, _ = combine([r for r in rs if r["abbrev"] in tot_labels])
        v = tot if tot[0] > comp[0] else comp
        agg[grp] = v + [rs[0]["family"]]
    return agg


def tournament(rows, start, kind):
    """[gp, pts] at international events of one kind in season `start` (old/new labels of one event not summed)."""
    v, _ = combine([r for r in rows if r["season"] == start and r["group"] == "TOURNAMENT" and r["family"] == kind])
    return v[0], v[3]


def primary(agg):
    if not agg:
        return None
    return max(agg.items(), key=lambda kv: (kv[1][0], kv[1][3]))  # most games, then more points


def load_picks(first=FIRST_CLASS, last=2026):
    picks = []
    for y in range(first, last + 1):
        f = os.path.join(CACHE, f"records_draft_{y}.json")
        if os.path.exists(f):
            picks += json.load(open(f))["data"]
    return picks


def load_landing(pid):
    f = os.path.join(CACHE, "landing", f"{pid}.json.gz")
    return json.load(gzip.open(f)) if os.path.exists(f) else None


def build(last_class=LAST_CLASS, keep_rows=False):
    """One row per drafted player (classes 2005..last_class), with outcome + pre-draft fields. Returns (df, unmapped, rows)."""
    picks = [p for p in load_picks(FIRST_CLASS, last_class) if p.get("playerId")]
    last_sel = {}
    for p in picks:
        k = p["playerId"]
        if k not in last_sel or p["draftYear"] > last_sel[k]["draftYear"]:
            last_sel[k] = p
    dropped = [p for p in picks if last_sel[p["playerId"]] is not p]
    picks = [p for p in picks if last_sel[p["playerId"]] is p]
    recs, unmapped, all_rows = [], defaultdict(int), {}
    for p in picks:
        y, pid = p["draftYear"], p["playerId"]
        pos = p.get("position") or ""
        b = date.fromisoformat(p["birthDate"][:10]) if p.get("birthDate") else None
        r = {"year": y, "overall": p["overallPickNumber"], "round": p["roundNumber"], "team": p.get("triCode"), "pid": pid,
             "name": p.get("playerName"), "pos_raw": pos, "pos": "G" if pos == "G" else "D" if pos == "D" else "F",
             "height": p.get("height"), "weight": p.get("weight"), "country": p.get("countryCode"),
             "shoots": p.get("shootsCatches"), "am_league": p.get("amateurLeague"), "am_club": p.get("amateurClubName")}
        if b:
            r["birth"] = b
            r["age_sep15"] = (date(y, 9, 15) - b).days / 365.25
            r["first_eligible"] = first_time_eligible(b, y)
            r["quarter"] = (b.month - 1) // 3 + 1
        d = load_landing(pid)
        if d is None:
            recs.append(r); continue
        rows = season_rows(d)
        if keep_rows:
            all_rows[pid] = rows
        nhl = [s for s in rows if s["abbrev"] == "NHL"]
        r["gp7"] = sum(s["gp"] for s in nhl if y <= s["season"] <= y + WINDOW - 1)
        r["pts7"] = sum(s["pts"] for s in nhl if y <= s["season"] <= y + WINDOW - 1)
        r["gp_career"] = sum(s["gp"] for s in nhl)
        starts = [s["season"] for s in nhl if s["gp"] > 0]
        r["debut_after"] = (min(starts) - y) if starts else np.nan
        for s in rows:
            if s["season"] in (y - 1, y - 2) and s["group"] is None:
                unmapped[s["abbrev"]] += 1
        for tag, start in (("ds", y - 1), ("d1", y - 2)):
            agg = season_by_group(rows, start)
            pr = primary(agg)
            if pr:
                lg, (gp, g, a, pts, fam) = pr
                r.update({f"{tag}_league": lg, f"{tag}_family": fam, f"{tag}_gp": gp, f"{tag}_g": g, f"{tag}_a": a,
                          f"{tag}_pts": pts, f"{tag}_ngroups": len(agg),
                          f"{tag}_gp_all": sum(v[0] for v in agg.values())})
            if tag == "ds":
                r["ds_agg"] = agg
            else:
                r["d1_agg"] = agg
        # draft-season international tournaments (U18 worlds/Hlinka = 'U18 top'; WJC top division = 'U20 top')
        for kind, key in (("U18 top", "u18"), ("U20 top", "u20"), ("men", "men")):
            r[f"intl_{key}_gp"], r[f"intl_{key}_pts"] = tournament(rows, y - 1, kind)
        r["loaded"] = True
        recs.append(r)
    df = pd.DataFrame(recs)
    for tag in ("ds", "d1"):
        ok = df[f"{tag}_gp"].fillna(0) >= 1
        for k in ("g", "a", "pts"):
            df[f"{tag}_{k}pg"] = np.where(ok, df[f"{tag}_{k}"] / df[f"{tag}_gp"].where(ok), np.nan)
    df.attrs["dropped_first_selections"] = [(p["playerName"], p["draftYear"], p["overallPickNumber"]) for p in dropped]
    return df, dict(unmapped), all_rows


def slot_bucket(overall, rnd):
    if rnd == 1:
        return "1" if overall == 1 else "2-5" if overall <= 5 else "6-10" if overall <= 10 else "11-20" if overall <= 20 else "21+ (rest of rd 1)"
    return f"Round {rnd}"




SLOT_ORDER = ["1", "2-5", "6-10", "11-20", "21+ (rest of rd 1)"] + [f"Round {i}" for i in range(2, 8)]


# ---- small statistics helpers (numpy only; statsmodels is not installed in the venv) ---------------------------------
def logit_fit(X, y, w=None, ridge=1e-8, iters=100):
    """Maximum-likelihood logistic regression by Newton steps. X must include an intercept column.
    Returns (beta, covariance, log-likelihood)."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        H = (X * (w * p * (1 - p))[:, None]).T @ X + ridge * np.eye(X.shape[1])
        g = X.T @ (w * (y - p)) - ridge * b
        step = np.linalg.solve(H, g)
        b += step
        if np.max(np.abs(step)) < 1e-9:
            break
    p = np.clip(1 / (1 + np.exp(-X @ b)), 1e-12, 1 - 1e-12)
    ll = float(np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))))
    return b, np.linalg.inv(H), ll


def logit_predict(X, b):
    return 1 / (1 + np.exp(-np.clip(np.asarray(X, float) @ b, -30, 30)))


def slot_expectation(df, outcome="reg", by_pos=True):
    """Expected probability of `outcome` from draft slot alone: logistic on log(pick) and its square, fitted per position
    group (F / D / G) on classes 2005-2019. Used to turn subgroup hit rates into observed / expected."""
    out = pd.Series(np.nan, index=df.index)
    groups = df.groupby("pos") if by_pos else [("all", df)]
    for _, d in groups:
        lp = np.log(d["overall"].values)
        X = np.column_stack([np.ones(len(d)), lp, lp ** 2])
        b, _, _ = logit_fit(X, d[outcome].values)
        out.loc[d.index] = logit_predict(X, b)
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def spearman(a, b):
    a = pd.Series(a).rank().values; b = pd.Series(b).rank().values
    return float(np.corrcoef(a, b)[0, 1])


def md(head, rows):
    out = ["| " + " | ".join(str(h) for h in head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def pct(k, n, d=0):
    return f"{100 * k / n:.{d}f}%" if n else "-"
