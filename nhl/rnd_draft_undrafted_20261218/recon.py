#!/usr/bin/env python3
"""Study queue #2 (undrafted (a)), step 1: data recon, FACTS AND COUNTS ONLY. No network calls.

    ~/MLB2026_venv311/bin/python recon.py      # -> recon/RECON_raw.md (every number quoted in PREREG.md section 0-2)

Reads only read-only snapshots:
  ~/rnd_data_backup/nhl_undrafted_20261218/  (fetch_recon.py: skater bios, records.nhl.com 1963-2004, undrafted landing pages)
  ~/rnd_data_backup/nhl_draft_20261217/      (12/17 snapshot: records.nhl.com 2005-2026, Central Scouting final lists)
and, for the comparison-baseline counts, the first study's committed page_ratings_2005_2026.csv (drafted players only).

NOT done here (PREREG step 2 rule): no rating, no predicted pick, no percentile, no feature vector for any undrafted player.
Season rows are only classified and counted (league label -> group -> does the frozen table have a factor, games played).
"""
import collections
import csv
import gzip
import json
import os
import sys
import unicodedata
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
S1 = os.path.join(HERE, "..", "rnd_draft_20261217")
sys.path.insert(0, S1)
sys.path.insert(0, HERE)
import draft_lib as L  # noqa: E402  (league map + season parsing; used for labels only)
import predictors as P  # noqa: E402  (factor_for only)
import fetch_recon as F  # noqa: E402  (snapshot paths, bios loader, first_eligible_year)

SNAP = F.SNAP
S1_ROOT = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217")
CS_DIR = os.path.join(S1_ROOT, "central_scouting_raw_b")
TODAY = date(2026, 12, 18)
FROZEN = json.load(open(os.path.join(S1, "frozen", "frozen_dev.json")))["factors"]
FAC, NODE = FROZEN["fac"], FROZEN["node"]
OUT = []


def w(*lines):
    OUT.extend(lines)


def md(head, rows):
    return [L.md(head, rows), ""]


def age_on(b, d):
    return (d - b).days / 365.25


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalpha())


def era(fe):
    return "before 1969 (no universal draft)" if fe < 1969 else "1969-2004" if fe < 2005 else "2005-2026 (rated classes)"


def gp_bucket(gp):
    return "1-9" if gp < 10 else "10-99" if gp < 100 else "100-199" if gp < 200 else "200-399" if gp < 400 else "400+"


GPB = ["1-9", "10-99", "100-199", "200-399", "400+"]
POS = {"C": "C", "L": "LW", "R": "RW", "D": "D"}


def main():
    bios = F.load_bios()
    # ---- records.nhl.com draft lists 1963-2026 ----------------------------------------------------------------------------
    rec, rec_rows = {}, []
    for d in (os.path.join(SNAP, "records"), os.path.join(S1_ROOT, "cache")):
        for f in sorted(os.listdir(d)):
            if f.startswith("records_draft_"):
                for p in json.load(open(os.path.join(d, f)))["data"]:
                    rec_rows.append(p)
                    if p.get("playerId"):
                        rec.setdefault(p["playerId"], []).append(p)
    years = sorted({p["draftYear"] for p in rec_rows})
    no_pid = [p for p in rec_rows if not p.get("playerId") and (p.get("lastName") or "") != "Forfeited"]
    undr = [b for b in bios if b["draftYear"] is None]
    in_rec = [b for b in undr if b["playerId"] in rec]
    drafted_not_rec = [b for b in bios if b["draftYear"] is not None and b["playerId"] not in rec]
    yr_mis = [b for b in bios if b["draftYear"] is not None and b["playerId"] in rec
              and b["draftYear"] not in {p["draftYear"] for p in rec[b["playerId"]]}]
    # name + birth date match of undrafted skaters to draft rows that carry no playerId (a drafted player the list never linked)
    key_nopid = collections.defaultdict(list)
    for p in no_pid:
        if p.get("birthDate"):
            key_nopid[(norm(p.get("lastName")), p["birthDate"][:10])].append(p)
    nopid_hits = [(b, key_nopid[(norm(b["lastName"]), b["birthDate"][:10])]) for b in undr
                  if (norm(b["lastName"]), b["birthDate"][:10]) in key_nopid]
    supp = sum(1 for p in rec_rows if p.get("supplementalDraft") == "Y")

    w("# Recon (step 1): undrafted NHL skaters, raw counts only (2026-12-18)", "",
      "Made by `recon.py` (no network; snapshots listed in its header). **No rating, predicted pick or percentile was computed "
      "for any undrafted player.** Survivors only: every player here reached the NHL; the many undrafted players who never "
      "did are not in any NHL source and are not counted.", "",
      "## 1. Source and completeness", "",
      f"- Source: `api.nhle.com/stats/rest/en/skater/bios`, career aggregate over all regular seasons 1917-18 to 2026-27 "
      f"(pulled 12/18): **{len(bios):,} skaters** with 1+ NHL regular-season game, each with draftYear/draftRound/draftOverall, "
      f"birth date, debut season (firstSeasonForGameType), position, height/weight (current listing) and career GP. "
      f"Undrafted (draftYear empty): **{len(undr):,}**.",
      f"- Cross-check with records.nhl.com draft lists {years[0]}-{years[-1]} ({len(rec_rows):,} rows, {len(rec):,} with a "
      f"playerId): undrafted in bios but on a list = **{len(in_rec)}**; drafted in bios but on no list = "
      f"**{len(drafted_not_rec)}**; draft year differs = **{len(yr_mis)}**. List rows without a playerId: {len(no_pid):,}; "
      f"of these, {len(nopid_hits)} match an undrafted skater by last name + birth date"
      + (": " + "; ".join(f"{b['skaterFullName']} ({b['birthDate']}) vs {p[0]['playerName']} {p[0]['draftYear']} "
                         f"#{p[0]['overallPickNumber']}" for b, p in nopid_hits) if nopid_hits else "") + ".",
      f"- Rows flagged supplementalDraft = Y on the lists: {supp}. The NHL supplemental draft (college players, 1986-1994) is "
      "not on records.nhl.com, so a player taken only there shows as undrafted. Only first-eligible years before 2005 can be "
      "affected (outside the rated classes). WHA drafts are not counted either.",
      "- Not in the source: goalies (skater report; the rating excludes goalies anyway) and anyone with playoff games only.",
      "- Known examples (all draftYear empty and on no list): see section 6.", "")

    # ---- counts ------------------------------------------------------------------------------------------------------------
    for b in undr:
        b["birth"] = date.fromisoformat(b["birthDate"][:10])
        b["fe"] = F.first_eligible_year(b["birth"])
        b["debut"] = b["firstSeasonForGameType"] // 10000
        b["debut_age"] = age_on(b["birth"], date(b["debut"], 9, 15))
    w("## 2. Counts", "", "### 2a. By era (first draft-eligible year, first study's rule: 18 by Sept 15) and position", "")
    eras = ["before 1969 (no universal draft)", "1969-2004", "2005-2026 (rated classes)"]
    rows = []
    for e in eras:
        s = [b for b in undr if era(b["fe"]) == e]
        c = collections.Counter(POS.get(b["positionCode"], b["positionCode"]) for b in s)
        rows.append([e, len(s), c["C"], c["LW"], c["RW"], c["D"]])
    w(*md(["First eligible year", "undrafted skaters", "C", "LW", "RW", "D"], rows))
    w("### 2b. By debut decade (all skaters vs undrafted)", "")
    allc = collections.Counter(b["firstSeasonForGameType"] // 10000 // 10 * 10 for b in bios)
    uc = collections.Counter(b["debut"] // 10 * 10 for b in undr)
    w(*md(["Debut decade", "all skaters", "undrafted", "undrafted share"],
          [[f"{k}s", allc[k], uc[k], L.pct(uc[k], allc[k])] for k in sorted(allc)]))
    w("### 2c. Draft era only (first eligible 1969+): NHL regular-season games, by era", "")
    rows = []
    for e in eras[1:]:
        s = [b for b in undr if era(b["fe"]) == e]
        c = collections.Counter(gp_bucket(b["gamesPlayed"]) for b in s)
        rows.append([e, len(s)] + [c[g] for g in GPB])
    w(*md(["First eligible", "n"] + [f"GP {g}" for g in GPB], rows))
    core = [b for b in undr if 2005 <= b["fe"] <= 2026]
    w("### 2d. Rated classes (first eligible 2005-2026): by first-eligible year", "")
    rows = []
    for y in range(2005, 2027):
        s = [b for b in core if b["fe"] == y]
        c = collections.Counter(gp_bucket(b["gamesPlayed"]) for b in s)
        rows.append([y, len(s), sum(b["positionCode"] != "D" for b in s), sum(b["positionCode"] == "D" for b in s)]
                    + [c[g] for g in GPB])
    w(*md(["First eligible", "n", "F", "D"] + [f"GP {g}" for g in GPB], rows))
    da = sorted(b["debut_age"] for b in core)
    under21 = [b for b in core if age_on(b["birth"], TODAY) < 21]
    w(f"- Age at NHL debut season (Sept 15), first eligible 2005-2026: median {da[len(da) // 2]:.1f}, "
      f"10th pct {da[len(da) // 10]:.1f}, 90th pct {da[9 * len(da) // 10]:.1f}.",
      f"- Under 21 today (12/18/2026): **{len(under21)}** of {len(core)} (born {min(b['birthDate'] for b in core) if core else '-'}"
      f" to {max(b['birthDate'] for b in core) if core else '-'}). Youngest: "
      + ", ".join(f"born {b['birthDate']}" for b in sorted(core, key=lambda b: b["birth"])[-3:]) + " (no names here).", "")

    # ---- landing pages ----------------------------------------------------------------------------------------------------
    land_dir = os.path.join(SNAP, "landing")
    have = {int(f.split(".")[0]) for f in os.listdir(land_dir)} if os.path.isdir(land_dir) else set()
    want = [b for b in undr if b["fe"] >= 2000]
    w("## 3. Player pages (api-web landing) and the seasons the rating would use", "",
      f"- Pages wanted (undrafted, first eligible 2000+): {len(want)}; in the snapshot: "
      f"{sum(b['playerId'] in have for b in want)}. Rated classes (2005-2026): "
      f"{sum(b['playerId'] in have for b in core)} of {len(core)}.",
      "- Season terms (draft_lib): class Y's draft season = the regular season ending in June of Y (start Y-1); D-1 = start Y-2. "
      "A row counts only if regular season (gameTypeId 2) with a games field; tournaments never count as a league.",
      "- 'Rateable season' below = 10+ games in leagues that have a frozen factor (the first study's production rule), "
      "counted from raw rows only; nothing is computed from the points.", "")
    stats = {}
    unmapped_lab = collections.Counter()
    nofac_lab = collections.Counter()
    fam_ds = collections.Counter()
    for b in want:
        if b["playerId"] not in have:
            continue
        d = json.load(gzip.open(os.path.join(land_dir, f"{b['playerId']}.json.gz")))
        rows_ = L.season_rows(d)
        b["land_h"], b["land_w"] = d.get("heightInInches"), d.get("weightInPounds")
        b["land_draft"] = bool(d.get("draftDetails"))
        info = {}
        for k in (0, 1, 2, 3):              # k = years after first eligibility: class fe+k
            y = b["fe"] + k
            ds = [r for r in rows_ if r["season"] == y - 1]
            d1 = [r for r in rows_ if r["season"] == y - 2]
            dom = [r for r in ds if r["group"] != "TOURNAMENT"]
            agg = L.season_by_group(rows_, y - 1)
            fac_gp = sum(v[0] for g, v in agg.items() if P.factor_for(g, v[4], FAC, NODE) is not None)
            agg1 = L.season_by_group(rows_, y - 2)
            fac_gp1 = sum(v[0] for g, v in agg1.items() if P.factor_for(g, v[4], FAC, NODE) is not None)
            info[k] = {"any": bool(ds), "dom": bool(dom), "unm": any(r["group"] is None for r in dom),
                       "nofac": any(r["group"] not in (None, "TOURNAMENT") and P.factor_for(r["group"], r["family"], FAC, NODE)
                                    is None for r in dom),
                       "ok": fac_gp >= 10, "d1_ok": fac_gp1 >= 10, "dom_gp": sum(r["gp"] for r in dom), "fac_gp": fac_gp}
            if k == 0 and 2005 <= b["fe"] <= 2026:
                for r in dom:
                    if r["group"] is None:
                        unmapped_lab[r["abbrev"]] += 1
                    elif P.factor_for(r["group"], r["family"], FAC, NODE) is None:
                        nofac_lab[f"{r['abbrev']} ({r['group']})"] += 1
                pr = L.primary(agg)
                fam_ds[pr[1][4] if pr else "(no mapped domestic row)"] += 1
        b["seas"] = info
        stats[b["playerId"]] = info
    sub = [b for b in core if "seas" in b]
    w(f"- Landing pages that carry a draftDetails block (a drafted player): "
      f"{sum(1 for b in want if b.get('land_draft'))} of {sum(1 for b in want if 'seas' in b)} (expected 0).", "")

    def share(fn, k=0, s=None):
        s = sub if s is None else s
        c = sum(1 for b in s if fn(b["seas"][k]))
        return f"{c} ({L.pct(c, len(s))})"
    rows = []
    for k, lab in ((0, "first eligible (class Y0)"), (1, "2nd (Y0+1, 1 yr overage)"), (2, "3rd (Y0+2)"), (3, "4th (Y0+3)")):
        s = [b for b in sub if b["fe"] + k <= 2026]
        rows.append([lab, len(s), share(lambda i: i["any"], k, s), share(lambda i: i["dom"], k, s),
                     share(lambda i: i["ok"], k, s), share(lambda i: i["d1_ok"], k, s),
                     share(lambda i: i["ok"] or i["d1_ok"], k, s), share(lambda i: i["unm"] or i["nofac"], k, s)])
    w("### 3a. Rated classes (first eligible 2005-2026): draft-season rows by eligible year", "")
    w(*md(["Class rated", "players (class <= 2026)", "any row in draft season", "domestic league row",
           "10+ GP in leagues with a factor", "D-1: 10+ GP with a factor", "either (first study's carry rule)",
           "a row with no factor / unmapped"], rows))
    rows = []
    for lo, hi in ((2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2026)):
        s = [b for b in want if "seas" in b and lo <= b["fe"] <= hi]
        if s:
            rows.append([f"{lo}-{hi}", len(s), share(lambda i: i["any"], 0, s), share(lambda i: i["ok"], 0, s),
                         share(lambda i: i["ok"] or i["d1_ok"], 0, s)])
    w("### 3b. First-eligible draft season by period (incl. 2000-2004, outside the rated classes)", "")
    w(*md(["First eligible", "players", "any row", "10+ GP with a factor", "either season rateable"], rows))
    w("### 3c. League family of the first-eligible draft season (most games; rated classes)", "")
    w(*md(["Family", "players"], [[k, v] for k, v in fam_ds.most_common()]))
    w("### 3d. Labels in that season the frozen table cannot use (rated classes)", "",
      "Unmapped labels (no group in draft_lib): " + (", ".join(f"{k} ({v})" for k, v in unmapped_lab.most_common()) or "none") + ".",
      "", "Mapped but no factor in frozen_dev.json: " + (", ".join(f"{k} ({v})" for k, v in nofac_lab.most_common()) or "none")
      + ".", "")
    # ---- size listings ------------------------------------------------------------------------------------------------------
    cs = collections.defaultdict(list)
    for f in sorted(os.listdir(CS_DIR)):
        if f.startswith("rank_") and f.endswith(("_1.json", "_2.json")):
            y = int(f.split("_")[1])
            for r in json.load(open(os.path.join(CS_DIR, f)))["rankings"]:
                if r.get("birthDate"):
                    cs[(norm(r.get("lastName")), r["birthDate"][:10])].append((y, r))
    cs_years = sorted({y for v in cs.values() for y, _ in v})
    rows = []
    for lo, hi in ((2005, 2007), (2008, 2026)):
        s = [b for b in sub if lo <= b["fe"] <= hi]
        on = [b for b in s if any(y in range(b["fe"], b["fe"] + 4) for y, _ in cs.get((norm(b["lastName"]), b["birthDate"][:10]), []))]
        hw = [b for b in on if any(r.get("heightInInches") and r.get("weightInPounds")
                                   for y, r in cs[(norm(b["lastName"]), b["birthDate"][:10])])]
        rows.append([f"{lo}-{hi}", len(s), f"{len(on)} ({L.pct(len(on), len(s))})", len(hw),
                     sum(1 for b in s if b.get("land_h") and b.get("land_w"))])
    w("## 4. Height and weight (the rating uses the DRAFT-DAY listing; undrafted players have none)", "",
      f"- Central Scouting final skater lists cached for {cs_years[0]}-{cs_years[-1]} (12/17 snapshot). Match = last name + "
      "birth date, on a list in any of the player's first four eligible years.", "")
    w(*md(["First eligible", "players with pages", "on a CS final list", "with CS height + weight", "NHL page height + weight (today's listing)"], rows))
    # drafted NHL players: draft-day listing vs today's NHL listing (how far today's listing is from a draft-day one)
    bios_by = {b["playerId"]: b for b in bios}
    dh, dw = [], []
    for pid, ps in rec.items():
        p = max(ps, key=lambda x: x["draftYear"])
        b = bios_by.get(pid)
        if b and 2005 <= p["draftYear"] <= 2022 and p.get("height") and p.get("weight") and b.get("height") and b.get("weight") \
                and p.get("position") != "G":
            dh.append(b["height"] - p["height"]); dw.append(b["weight"] - p["weight"])
    dh.sort(); dw.sort()
    w(f"- Drafted NHL skaters, classes 2005-2022 (n {len(dw)}): today's NHL listing minus the draft-day listing: height median "
      f"{dh[len(dh) // 2]:+d} in (10th-90th pct {dh[len(dh) // 10]:+d} to {dh[9 * len(dh) // 10]:+d}), weight median "
      f"{dw[len(dw) // 2]:+d} lb ({dw[len(dw) // 10]:+d} to {dw[9 * len(dw) // 10]:+d}). So using today's listing for an "
      "undrafted player would make him look bigger than he was at 18.", "")
    # ---- age traps -------------------------------------------------------------------------------------------------------
    ov = collections.Counter()
    for p in rec_rows:
        if p.get("birthDate") and 2005 <= p["draftYear"] <= 2026 and p.get("position") != "G":
            ov[min(3, max(0, p["draftYear"] - F.first_eligible_year(date.fromisoformat(p["birthDate"][:10]))))] += 1
    tot = sum(ov.values())
    w("## 5. Age traps", "",
      "- Drafted skaters 2005-2026 by years past first eligibility (records.nhl.com birth dates; the rating's `overage_years`): "
      + ", ".join(f"{k}{'+' if k == 3 else ''}: {v} ({L.pct(v, tot)})" for k, v in sorted(ov.items())) + ".",
      f"- An undrafted player was passed over in every draft he was eligible for. For first eligible 2005-2026, eligible "
      f"classes inside 2005-2026 per player: first-eligible year Y0 always; Y0+1 for {sum(b['fe'] + 1 <= 2026 for b in core)}; "
      f"Y0+2 for {sum(b['fe'] + 2 <= 2026 for b in core)}; Y0+3 for {sum(b['fe'] + 3 <= 2026 for b in core)}.",
      f"- Undrafted skaters first eligible 2002-2004 could enter a rated class (2005-2007) only as 1-3 year overagers: "
      f"{sum(2002 <= b['fe'] <= 2004 for b in undr)} skaters (outside the recommended population).", "")
    # ---- examples --------------------------------------------------------------------------------------------------------
    names = ["Artemi Panarin", "Jonathan Marchessault", "Torey Krug", "Tyler Johnson", "Mark Giordano", "Martin St. Louis"]
    rows = []
    for nm in names:
        for b in [x for x in undr if x["skaterFullName"] == nm]:
            i = b.get("seas", {}).get(0)
            rows.append([nm, b["birthDate"], b["fe"], f"{b['debut']}-{(b['debut'] + 1) % 100:02d}", b["gamesPlayed"],
                         "-" if i is None else ("yes" if i["ok"] else "no") + f" ({i['dom_gp']} dom. GP, {i['fac_gp']} with factor)"])
    w("## 6. Spot checks (adults; facts only, no rating)", "")
    w(*md(["Player", "born", "first eligible", "NHL debut", "NHL GP", "first-eligible draft season rateable"], rows))
    # ---- comparison baseline sizes (drafted players; existing published ratings, counts only) ----------------------------
    pr = list(csv.DictReader(open(os.path.join(S1, "page_ratings_2005_2026.csv"))))
    pr = [r for r in pr if r["pos"] != "G" and r["rated"] == "True"]
    c = collections.Counter(gp_bucket(int(r["gp_career"])) if int(r["gp_career"]) > 0 else "0" for r in pr)
    uc2 = collections.Counter(gp_bucket(b["gamesPlayed"]) for b in core)
    w("## 7. Comparison-baseline sizes (drafted rated skaters 2005-2026 by NHL career GP, from page_ratings_2005_2026.csv)", "")
    w(*md(["Career NHL GP", "drafted rated skaters", "undrafted (first eligible 2005-2026)"],
          [["0", c["0"], "-"]] + [[g, c[g], uc2[g]] for g in GPB]))
    os.makedirs(os.path.join(HERE, "recon"), exist_ok=True)
    open(os.path.join(HERE, "recon", "RECON_raw.md"), "w").write("\n".join(OUT) + "\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
