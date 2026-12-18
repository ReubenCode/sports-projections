# Step 4: league labels in D+1 / D+2 rows of 2014-2019 skater draftees (labels only; no feature, no metric)

## Unmapped labels (no group in draft_lib): label, rows, games

- FCHL: 3 rows, 40 GP
- WCup: 5 rows, 15 GP  [international event: stays unmapped]
- OGQ: 2 rows, 6 GP
- International-Jr: 1 rows, 3 GP
- U15-Top: 1 rows, 2 GP
- DHL Cup: 1 rows, 1 GP

## Mapped groups with no frozen factor (own or family): group, rows, games

- Czech 3rd tier: 1 rows, 2 GP

Next: map each unmapped label by its name to an EXISTING group in label_map_dplus.json (or leave it out = unmapped), commit, then `dplus.py test`.
