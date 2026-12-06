"""Verified Rays roster facts for the /research/mlb tables. Every line comes from the MLB Stats API, read 2026-12-05:
- hitters: mlb_projections/rays_skill_luck_20261205/RESULTS.md section "2027 status" (blind-audited PASS) and rays_status.txt
- pitchers: the Rays transactions list in mlb_projections/rays_skill_luck_20261205/rays_status.txt (2026-10-01..2026-12-05)
- 40-man: mlb_projections/rnd_mlb_pitcher_marcel_20261205/rays_40man_20261205.csv (whole 40-man, hitters and pitchers)
"left" = the player is no longer with the Rays by a verified transaction. Nothing here is a contract or a depth chart.
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
FORTY = os.path.join(HERE, "..", "rnd_mlb_pitcher_marcel_20261205", "rays_40man_20261205.csv")

# player_id: (note, left?)
HITTERS = {
    656775: ("Elected free agency 11/2; signed with Texas 11/30", True),
    663743: ("Traded to Boston 11/18", True),
    663611: ("Elected free agency 11/2", True),
    622761: ("Elected free agency 10/29", True),
    641584: ("Released 9/22", True),
    686554: ("Elected free agency 10/29; minor-league deal with the White Sox 11/30", True),
    676439: ("Traded to the Dodgers 8/3 (160 PA with the Rays)", True),
    689414: ("Acquired from Miami 8/3 (145 PA with the Rays)", False),
    683766: ("Acquired from San Francisco 11/20", False),
    669261: ("Acquired from the Dodgers 8/3; no 2026 MLB games; added to the 40-man 11/2", False),
}
PITCHERS = {
    607259: ("Elected free agency 11/2", True),
    642547: ("Elected free agency 10/29", True),
    642121: ("Elected free agency 11/20", True),
    669947: ("Released 11/19", True),
    669169: ("Outrighted to Triple-A Durham 11/2", False),
    571510: ("Signed by the Rays 12/1", False),
    605488: ("Signed by the Rays 12/1", False),
    641793: ("Minor-league deal with the Rays 12/1", False),
    544150: ("Minor-league deal with the Rays 12/1", False),
    671109: ("Minor-league deal with the Rays 12/1", False),
    686752: ("Missed 2026 (60-day injured list); activated 11/2", False),
    670955: ("Missed 2026 (60-day injured list); activated 11/2", False),
}


def forty_man():
    return {int(r["player_id"]) for r in csv.DictReader(open(FORTY))}
