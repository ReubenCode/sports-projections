# Label map (PREREG s4 / s6 step 5), 2026-12-18, written after the freeze and before `run`

`undrafted.py labels` listed 48 unmapped labels (none flagged as an international event) plus one mapped group with no frozen
factor (Czech 3rd tier). Each label was mapped **by its name to an existing group** in `label_map_undrafted.json` (no new
group, no new factor), or left unmapped. As in study A (RESULTS s4), I looked only at the label, the team names, the seasons
and games counts (`labels/label_teams.py` -> `labels/label_teams.txt`); no points, names, ratings or careers. No label
has a same-team row in the same season, so none is a sub-schedule (no double counting). Where study A already mapped a
sibling label, the same group is used.

## Mapped (43)

| Label | -> existing group | Reason (name; teams) |
|---|---|---|
| Jr. B SM-sarja, Jr. B SM-sarja Q, Jr. B2 SM-sarja, Jr. B I-divisioona | Finland U18 | Finnish "Jr. B" = U18 (teams "... U18"/"U17"); Q = its qualifier, B2 / I-divisioona = lower U18 levels (U18 Mestis, Jr. C SM-sarja already in the group) |
| Jr. A Mestis | Finland U20 | Finnish "Jr. A" = U20, 2nd level (U20 Mestis already in the group) |
| T1EHL U18, T1EHL U16 | NA midget/prep/junior B | Tier 1 Elite Hockey League (T1EHL, T1EHL 18U/16U already in the group) |
| HPHL U18, HPHL U16 | NA midget/prep/junior B | HPHL (HPHL, HPHL 16U already there; study A mapped HPHL 18U) |
| SCTA, SCTA U18, ETAHL, OEMHL | NA midget/prep/junior B | Ontario midget AAA leagues (teams "Midget AAA" / "U18 AAA"; study A mapped ETAHL U18) |
| HCMAA, RAMHL | NA midget/prep/junior B | midget AA leagues (teams "Midget AA") |
| MWJHL, EOJHL, KJHL | NA midget/prep/junior B | Canadian junior B leagues (Waterloo Siskins, Ottawa Jr. Canadians, Norway House North Stars; GOJHL / ON-Jr.B / MJBHL already in the group) |
| ON-Jr.C, COJCHL | NA midget/prep/junior B | Ontario junior C (OJHL-C already in the group) |
| CHL T1 | Canadian junior A | Central Canada Hockey League Tier 1 (Cornwall Colts, Nepean Raiders; CCHL already in the group). Not the "CHL" minor-pro label |
| CSHL, NPHL, USPHL Elite | US junior (other) | US tier III junior leagues (St. Louis Jr. Blues, Coeur d'Alene Lakers, Florida Bulldogs; NA3HL, USPHL already in the group) |
| AH | NCAA | Atlantic Hockey (Canisius, RIT; "Atlantic Hockey", "AHA" already in the group) |
| MHL B | Russia junior (MHL) | MHL second level (NMHL / Russia-Jr. B already in the group) |
| Russia2 | VHL | same label as Russia-2 without the dash |
| Germany2 | DEL2 | German 2nd tier (German-2 already in the group) |
| German-5 | Germany 3rd tier | German lower men's tier (study A mapped Germany4 there) |
| Junioren-BL, DNL2 | Germany junior | German U20 / U19 leagues below DNL (study A mapped DNL U20 there) |
| Jugend-BL | Europe other U18 | German U18 league; no German U18 group (study A mapped Germany U17 there) |
| Sweden-4, Division 3 | Sweden 3rd tier | Swedish lower men's divisions (Division 1/2 in the group; study A mapped Division 4 there) |
| Norway2 | Europe other men lower | same as Norway-2 |
| France3 | Europe other men lower | French 3rd men's tier (France in the "other men" group) |
| France U20 | Europe other junior | French junior (France U22 already in the group) |
| Denmark U17, Latvia U18 | Europe other U18 | same as Den-U17 / Latvia-U18 |
| Czech U20 2, Czech U18 2 | Czech U20, Czech U18 | lower Czech junior divisions (study A mapped Czechia U20 2 / 3) |
| Czech3, Czechia4 | Czech 3rd tier | Czech 3rd / 4th tier; **this group has no frozen factor, so these games still count as no-factor games** (same effect as unmapped; 3 rows, 6 GP) |

## Left unmapped (5)

- DHL Cup (2 rows, 35 GP): a cup; study A left it unmapped as an event.
- TV-Pucken (3 rows, 24 GP): Swedish district-team U16 tournament (teams are districts); an event, not a league.
- MNHP (1 row, 3 GP): Minnesota select-camp teams; study A left it unmapped.
- GMHL (1 row, 40 GP): Greater Metro Hockey League, an independent junior league outside Hockey Canada; by name it is
  neither junior A nor junior B, so no existing group fits.
- MDHL (1 row, 8 GP): the name gives no league identity (team "MDHL Blue"); no group by name.
