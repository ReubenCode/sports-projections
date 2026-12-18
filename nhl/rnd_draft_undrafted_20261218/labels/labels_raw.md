# Step 5: league labels in the rated seasons of the undrafted population (labels only; no feature, no rating)

## Unmapped labels (no group in draft_lib): label, rows, games

- T1EHL U18: 15 rows, 475 GP
- Jr. B SM-sarja: 16 rows, 280 GP
- T1EHL U16: 7 rows, 224 GP
- MWJHL: 4 rows, 136 GP
- AH: 4 rows, 133 GP
- CHL T1: 2 rows, 114 GP
- HPHL U18: 4 rows, 109 GP
- SCTA: 2 rows, 102 GP
- Russia2: 3 rows, 69 GP
- SCTA U18: 2 rows, 66 GP
- MHL B: 5 rows, 66 GP
- ETAHL: 2 rows, 61 GP
- HCMAA: 2 rows, 50 GP
- CSHL: 1 rows, 48 GP
- Germany2: 1 rows, 46 GP
- Jugend-BL: 3 rows, 42 GP
- GMHL: 1 rows, 40 GP
- EOJHL: 1 rows, 40 GP
- NPHL: 1 rows, 39 GP
- RAMHL: 1 rows, 36 GP
- COJCHL: 1 rows, 36 GP
- ON-Jr.C: 1 rows, 35 GP
- DHL Cup: 2 rows, 35 GP
- Jr. B SM-sarja Q: 4 rows, 31 GP
- Division 3: 2 rows, 29 GP
- KJHL: 1 rows, 29 GP
- Norway2: 2 rows, 28 GP
- OEMHL: 1 rows, 28 GP
- HPHL U16: 1 rows, 25 GP
- TV-Pucken: 3 rows, 24 GP
- DNL2: 1 rows, 20 GP
- Latvia U18: 1 rows, 19 GP
- France U20: 1 rows, 19 GP
- Jr. B I-divisioona: 1 rows, 17 GP
- France3: 1 rows, 17 GP
- Denmark U17: 1 rows, 16 GP
- Jr. A Mestis: 1 rows, 10 GP
- MDHL: 1 rows, 8 GP
- Czech U18 2: 1 rows, 5 GP
- Czech3: 2 rows, 5 GP
- Junioren-BL: 1 rows, 4 GP
- German-5: 1 rows, 3 GP
- Czech U20 2: 1 rows, 3 GP
- USPHL Elite: 1 rows, 3 GP
- MNHP: 1 rows, 3 GP
- Sweden-4: 1 rows, 1 GP
- Jr. B2 SM-sarja: 1 rows, 1 GP
- Czechia4: 1 rows, 1 GP

## Mapped groups with no frozen factor (own or family): group, rows, games

- Czech 3rd tier: 1 rows, 2 GP

Next: map each unmapped label by its name to an EXISTING group in label_map_undrafted.json (or leave it out = unmapped), commit, then `undrafted.py run`.
