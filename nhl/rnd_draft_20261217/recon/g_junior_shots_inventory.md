# G. Junior shots inventory (read-only, 2026-12-17)

Data: NHL landing JSON for all 4,751 draftees 2005-2026 (103,698 regular-season rows, gameTypeId 2). Inventory only; shots were NOT tested against draft order or careers. Scratch code: /tmp/claude-1000/s/629580727338/scratchpad/shots_inventory/inv.py.

## Headline
The extra fields are NOT broadly present for junior leagues. `shots` exists mainly on NHL (92% of rows) and AHL (26%). In junior/amateur leagues it appears only in a few league-seasons: OHL 2015-16 (52% of rows), QMJHL 2010-14, USHL 2008-15, WHL 2014-15 (15 rows, junk). Zero rows with shots in NCAA, SHL, KHL, Liiga, MHL, VHL, NLA, Czechia, J20, U20 SM-sarja, NTDP/USDP, WJC-20. plusMinus/powerPlayGoals are present for CHL/USHL/NCAA/KHL etc. in most rows (but PPG is a goal-split, not a volume stat; Swedish junior leagues carry neither).

## 1. Coverage by league (all seasons >= 2003-04; regular season; "present" = key exists, ">0" = key exists and shots > 0)
| league | RS rows | shots present | shots>0 | plusMinus present | PPG present |
|---|---|---|---|---|---|
| AHL | 13227 | 26% | 25% | 90% | 32% |
| NHL | 12782 | 92% | 89% | 92% | 92% |
| ECHL | 4130 | 5% | 5% | 83% | 28% |
| OHL | 3641 | 3% | 3% | 90% | 47% |
| WHL | 3436 | 0% | 0% | 89% | 48% |
| KHL | 3079 | 0% | 0% | 80% | 0% |
| NCAA | 2735 | 0% | 0% | 91% | 0% |
| USHL | 2138 | 18% | 18% | 87% | 31% |
| SHL | 2052 | 0% | 0% | 92% | 0% |
| QMJHL | 1988 | 18% | 18% | 86% | 48% |
| Champions HL | 1565 | 0% | 0% | 100% | 0% |
| Liiga | 1455 | 0% | 0% | 86% | 0% |
| WJC-20 | 1291 | 0% | 0% | 91% | 0% |
| WC | 1213 | 0% | 0% | 90% | 0% |
| EHT | 1044 | 0% | 0% | 98% | 0% |
| HockeyAllsvenskan | 1020 | 0% | 0% | 89% | 0% |
| DEL | 932 | 0% | 0% | 92% | 0% |
| WJC-18 | 923 | 0% | 0% | 90% | 0% |
| Czechia | 870 | 0% | 0% | 87% | 0% |
| WJC-A | 855 | 17% | 17% | 46% | 46% |
| NL | 810 | 0% | 0% | 93% | 0% |
| Swe-Jr. | 762 | 0% | 0% | 0% | 0% |
| MHL | 745 | 0% | 0% | 76% | 0% |
| VHL | 738 | 0% | 0% | 85% | 0% |
| WHC-17 | 688 | 0% | 0% | 3% | 0% |
| Swe-U18 | 668 | 0% | 0% | 0% | 0% |
| Sweden | 648 | 0% | 0% | 1% | 0% |
| WC-A | 601 | 44% | 43% | 74% | 74% |
| WJ18-A | 592 | 20% | 20% | 38% | 38% |
| QC Int PW | 576 | 0% | 0% | 0% | 0% |
| USports | 533 | 0% | 0% | 54% | 0% |
| WCHA | 528 | 1% | 1% | 1% | 45% |
| Slovakia | 528 | 0% | 0% | 78% | 0% |
| J20 Nationell | 527 | 0% | 0% | 79% | 0% |
| H-East | 454 | 1% | 1% | 3% | 50% |
| Hlinka Gretzky Cup | 431 | 0% | 0% | 42% | 0% |
| J20 SuperElit | 428 | 0% | 0% | 92% | 0% |
| Finland | 423 | 0% | 0% | 1% | 0% |
| U16 Div.1 | 403 | 0% | 0% | 2% | 0% |
| J18 Region | 396 | 0% | 0% | 45% | 0% |
| J18 Elit | 386 | 0% | 0% | 69% | 0% |
| OG | 370 | 42% | 40% | 91% | 42% |
| High-MN | 368 | 0% | 0% | 0% | 0% |
| NTDP | 358 | 0% | 0% | 44% | 0% |
| CCHA | 356 | 0% | 0% | 0% | 37% |
| BCHL | 356 | 0% | 0% | 12% | 18% |
| ICEHL | 339 | 0% | 0% | 89% | 0% |
| WSI U15 | 337 | 0% | 0% | 0% | 0% |
| AMBHL | 336 | 0% | 0% | 46% | 0% |
| Brick Invitational | 332 | 0% | 0% | 0% | 0% |
| U18 SM-sarja | 331 | 0% | 0% | 0% | 0% |
| J18 Allsvenskan | 325 | 0% | 0% | 91% | 0% |
| USHS-Prep | 324 | 0% | 0% | 15% | 0% |
| Fin-Jr. | 310 | 0% | 0% | 0% | 0% |
| Spengler Cup | 307 | 0% | 0% | 100% | 0% |
| EIHL | 305 | 0% | 0% | 66% | 0% |
| LNAH | 304 | 0% | 0% | 72% | 0% |
| TV-Pucken | 301 | 0% | 0% | 9% | 0% |
| U20 SM-sarja | 300 | 0% | 0% | 80% | 0% |
| ECAC | 296 | 0% | 0% | 1% | 54% |
| U16 SM | 293 | 0% | 0% | 14% | 0% |
| Sweden-2 | 290 | 0% | 0% | 1% | 0% |
| Russia U16 | 289 | 0% | 0% | 22% | 0% |
| NAHL | 284 | 4% | 4% | 36% | 41% |
| USHS-MN | 278 | 0% | 0% | 19% | 0% |
| Czechia2 | 272 | 0% | 0% | 70% | 0% |
| DEL2 | 268 | 0% | 0% | 90% | 0% |
| Russia U17 | 263 | 0% | 0% | 23% | 0% |
| WJAC-19 | 257 | 0% | 0% | 0% | 0% |
| J18 Nationell | 256 | 0% | 0% | 85% | 0% |
| Mestis | 252 | 0% | 0% | 74% | 0% |
| HockeyEttan | 250 | 0% | 0% | 85% | 0% |
| USA-S17 | 248 | 0% | 0% | 0% | 0% |
| Fin-U18 | 244 | 0% | 0% | 0% | 0% |
| EBEL | 239 | 0% | 0% | 94% | 0% |
| U-18 | 239 | 0% | 0% | 0% | 2% |
| USA-S15 | 238 | 0% | 0% | 0% | 0% |
| Minor-ON | 222 | 0% | 0% | 0% | 0% |
| AMHL | 216 | 0% | 0% | 12% | 0% |
| Russia U18 | 216 | 0% | 0% | 23% | 0% |
| CzRep | 211 | 0% | 0% | 0% | 0% |
| Denmark | 210 | 0% | 0% | 60% | 0% |
| AJHL | 207 | 0% | 0% | 6% | 14% |
| U20 SM-liiga | 207 | 0% | 0% | 93% | 0% |
| U16 SM-sarja | 206 | 0% | 0% | 0% | 0% |
| Ivan Hlinka Memorial | 196 | 0% | 0% | 74% | 0% |
| CzRep-Jr. | 194 | 0% | 0% | 0% | 0% |
| U-17 | 193 | 0% | 0% | 0% | 1% |
| QAAA | 189 | 0% | 0% | 0% | 1% |
| Norway | 181 | 0% | 0% | 80% | 0% |
| USA-S16 | 180 | 0% | 0% | 0% | 0% |
| U16 Elit | 177 | 0% | 0% | 6% | 0% |
| Memorial Cup | 176 | 0% | 0% | 100% | 0% |
| WSI U12 | 174 | 0% | 0% | 0% | 0% |
| Finland-2 | 173 | 0% | 0% | 0% | 0% |
| CSSHL U15 | 171 | 0% | 0% | 0% | 0% |
| 16U AAA | 168 | 0% | 0% | 18% | 0% |
| WSI U13 | 165 | 0% | 0% | 0% | 0% |
| GTHL | 163 | 0% | 0% | 1% | 1% |
| Russia-Jr. | 162 | 1% | 1% | 2% | 1% |
| OJHL | 159 | 0% | 0% | 5% | 6% |
| CSSHL U18 | 153 | 0% | 0% | 0% | 0% |
| T1EHL | 146 | 0% | 0% | 1% | 1% |
| High-MA | 145 | 0% | 0% | 0% | 0% |
| CzR-U17 | 142 | 0% | 0% | 0% | 0% |
| Czechia U20 | 140 | 0% | 0% | 76% | 0% |
| QMAAA | 136 | 0% | 0% | 95% | 0% |
| USDP | 134 | 0% | 0% | 11% | 0% |
| WSI U14 | 132 | 0% | 0% | 0% | 0% |
| OGQ | 128 | 0% | 0% | 95% | 0% |
| Ligue Magnus | 127 | 0% | 0% | 94% | 0% |
| International | 121 | 0% | 0% | 46% | 0% |
| Rus-KHL | 120 | 0% | 0% | 0% | 0% |
| Czechia U17 | 119 | 0% | 0% | 79% | 0% |
| Swiss | 118 | 0% | 0% | 2% | 0% |
| J18 Div.1 | 118 | 0% | 0% | 6% | 0% |
| GTHL U16 | 117 | 0% | 0% | 6% | 0% |
| 14U AAA | 115 | 0% | 0% | 3% | 0% |
| WCup | 113 | 0% | 0% | 92% | 0% |
| SMHL | 112 | 0% | 0% | 12% | 1% |
| UMHSEHL | 112 | 0% | 0% | 4% | 0% |
| M-Cup | 110 | 0% | 0% | 95% | 0% |
| 15U AAA | 106 | 0% | 0% | 8% | 0% |
| NCHC | 105 | 2% | 2% | 2% | 96% |
| Czech U16 | 105 | 0% | 0% | 76% | 0% |
| Germany | 104 | 0% | 0% | 2% | 0% |
| Olympics | 103 | 73% | 68% | 73% | 74% |
| Russia-3 | 102 | 0% | 0% | 0% | 0% |
| Russia | 101 | 0% | 0% | 0% | 0% |

Shots present means the key exists; shots=0 with the key present is rare (NHL 3%, AHL 2%, junior ~1%), so missing and zero are distinguishable (missing = key absent). All leagues in the list not shown here (>=30 rows) have 0% shots (checked: NCAA, SHL, KHL, Liiga, MHL, VHL, J20, NTDP, USDP, BCHL, Swe-Jr., etc.).

Per-season detail for leagues that carry shots:

**OHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2003-04: 40, 0%/0%, 75%, 72%; 2004-05: 82, 0%/0%, 82%, 82%; 2005-06: 125, 0%/0%, 86%, 86%; 2006-07: 184, 0%/0%, 83%, 83%; 2007-08: 185, 0%/0%, 79%, 79%; 2008-09: 181, 0%/0%, 82%, 82%; 2009-10: 187, 0%/0%, 84%, 84%; 2010-11: 188, 0%/0%, 89%, 89%; 2011-12: 191, 0%/0%, 90%, 90%; 2012-13: 185, 0%/0%, 91%, 91%; 2013-14: 166, 0%/0%, 93%, 93%; 2014-15: 173, 0%/0%, 93%, 89%; 2015-16: 182, 52%/52%, 93%, 52%; 2016-17: 180, 0%/0%, 94%, 0%; 2017-18: 164, 0%/0%, 95%, 0%; 2018-19: 160, 0%/0%, 92%, 0%; 2019-20: 155, 0%/0%, 92%, 0%; 2021-22: 148, 0%/0%, 95%, 0%; 2022-23: 182, 0%/0%, 95%, 0%; 2023-24: 174, 0%/0%, 95%, 0%; 2024-25: 171, 0%/0%, 95%, 0%; 2025-26: 149, 0%/0%, 93%, 0%; 2026-27: 81, 0%/0%, 88%, 0%

**WHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2003-04: 54, 0%/0%, 69%, 61%; 2004-05: 96, 0%/0%, 89%, 89%; 2005-06: 139, 0%/0%, 84%, 83%; 2006-07: 176, 0%/0%, 88%, 88%; 2007-08: 174, 0%/0%, 87%, 87%; 2008-09: 164, 0%/0%, 81%, 82%; 2009-10: 167, 0%/0%, 87%, 87%; 2010-11: 171, 0%/0%, 91%, 91%; 2011-12: 158, 0%/0%, 91%, 91%; 2012-13: 165, 0%/0%, 93%, 90%; 2013-14: 157, 0%/0%, 94%, 92%; 2014-15: 167, 10%/9%, 93%, 81%; 2015-16: 160, 0%/0%, 92%, 62%; 2016-17: 148, 0%/0%, 95%, 0%; 2017-18: 161, 0%/0%, 93%, 0%; 2018-19: 127, 0%/0%, 87%, 0%; 2019-20: 138, 0%/0%, 88%, 0%; 2020-21: 122, 0%/0%, 89%, 0%; 2021-22: 159, 0%/0%, 90%, 0%; 2022-23: 158, 0%/0%, 92%, 0%; 2023-24: 144, 0%/0%, 94%, 0%; 2024-25: 140, 0%/0%, 93%, 0%; 2025-26: 106, 0%/0%, 91%, 0%; 2026-27: 62, 0%/0%, 87%, 0%

**QMJHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2003-04: 21, 0%/0%, 76%, 76%; 2004-05: 46, 0%/0%, 67%, 67%; 2005-06: 70, 0%/0%, 77%, 77%; 2006-07: 105, 0%/0%, 79%, 79%; 2007-08: 113, 0%/0%, 86%, 85%; 2008-09: 105, 0%/0%, 81%, 81%; 2009-10: 117, 0%/0%, 85%, 85%; 2010-11: 92, 85%/85%, 85%, 85%; 2011-12: 92, 12%/12%, 88%, 88%; 2012-13: 103, 89%/89%, 89%, 89%; 2013-14: 106, 86%/86%, 86%, 86%; 2014-15: 100, 82%/82%, 83%, 82%; 2015-16: 91, 0%/0%, 92%, 65%; 2016-17: 95, 0%/0%, 88%, 0%; 2017-18: 73, 0%/0%, 89%, 0%; 2018-19: 82, 0%/0%, 90%, 0%; 2019-20: 95, 0%/0%, 93%, 0%; 2020-21: 91, 0%/0%, 93%, 0%; 2021-22: 79, 0%/0%, 95%, 0%; 2022-23: 78, 0%/0%, 94%, 0%; 2023-24: 69, 0%/0%, 88%, 0%; 2024-25: 59, 0%/0%, 86%, 0%; 2025-26: 70, 0%/0%, 81%, 0%; 2026-27: 28, 0%/0%, 71%, 0%

**USHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2003-04: 11, 0%/0%, 55%, 45%; 2004-05: 31, 0%/0%, 77%, 77%; 2005-06: 36, 0%/0%, 83%, 83%; 2006-07: 51, 0%/0%, 76%, 76%; 2007-08: 51, 0%/0%, 86%, 86%; 2008-09: 49, 2%/2%, 84%, 84%; 2009-10: 71, 11%/11%, 44%, 44%; 2010-11: 90, 21%/21%, 89%, 89%; 2011-12: 82, 57%/54%, 76%, 76%; 2012-13: 101, 93%/92%, 95%, 93%; 2013-14: 114, 89%/88%, 92%, 89%; 2014-15: 122, 77%/76%, 88%, 77%; 2015-16: 106, 21%/21%, 88%, 21%; 2016-17: 107, 0%/0%, 89%, 0%; 2017-18: 119, 0%/0%, 90%, 0%; 2018-19: 146, 0%/0%, 92%, 0%; 2019-20: 112, 0%/0%, 91%, 0%; 2020-21: 129, 0%/0%, 95%, 0%; 2021-22: 124, 0%/0%, 92%, 0%; 2022-23: 137, 0%/0%, 92%, 0%; 2023-24: 135, 0%/0%, 92%, 0%; 2024-25: 137, 0%/0%, 91%, 0%; 2025-26: 61, 0%/0%, 82%, 0%; 2026-27: 11, 0%/0%, 73%, 0%

**AHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2005-06: 19, 0%/0%, 100%, 100%; 2006-07: 68, 0%/0%, 90%, 90%; 2007-08: 181, 0%/0%, 87%, 87%; 2008-09: 297, 0%/0%, 88%, 88%; 2009-10: 397, 0%/0%, 85%, 85%; 2010-11: 510, 88%/87%, 88%, 88%; 2011-12: 571, 89%/87%, 90%, 89%; 2012-13: 674, 90%/88%, 91%, 90%; 2013-14: 659, 88%/86%, 89%, 88%; 2014-15: 681, 90%/89%, 91%, 90%; 2015-16: 748, 86%/84%, 90%, 86%; 2016-17: 726, 0%/0%, 90%, 0%; 2017-18: 749, 0%/0%, 90%, 0%; 2018-19: 772, 0%/0%, 91%, 0%; 2019-20: 720, 0%/0%, 90%, 0%; 2020-21: 662, 0%/0%, 89%, 0%; 2021-22: 817, 0%/0%, 89%, 0%; 2022-23: 812, 0%/0%, 89%, 0%; 2023-24: 811, 0%/0%, 90%, 0%; 2024-25: 846, 0%/0%, 89%, 0%; 2025-26: 842, 0%/0%, 89%, 0%; 2026-27: 665, 0%/0%, 92%, 0%

**NHL** (season: rows, shots present/ shots>0, +/- present, PPG present)

2005-06: 4, 100%/75%, 100%, 100%; 2006-07: 23, 96%/96%, 96%, 96%; 2007-08: 72, 92%/85%, 92%, 92%; 2008-09: 141, 94%/88%, 94%, 94%; 2009-10: 214, 94%/88%, 94%, 94%; 2010-11: 315, 93%/89%, 93%, 93%; 2011-12: 388, 94%/89%, 94%, 94%; 2012-13: 400, 93%/88%, 93%, 93%; 2013-14: 502, 91%/88%, 91%, 91%; 2014-15: 575, 92%/88%, 92%, 92%; 2015-16: 665, 92%/90%, 92%, 92%; 2016-17: 713, 92%/89%, 92%, 92%; 2017-18: 755, 93%/91%, 93%, 93%; 2018-19: 811, 93%/91%, 93%, 93%; 2019-20: 815, 92%/91%, 92%, 92%; 2020-21: 841, 92%/90%, 92%, 92%; 2021-22: 979, 91%/88%, 91%, 91%; 2022-23: 952, 91%/89%, 91%, 91%; 2023-24: 915, 91%/89%, 91%, 91%; 2024-25: 962, 91%/88%, 91%, 91%; 2025-26: 948, 91%/89%, 91%, 91%; 2026-27: 792, 92%/89%, 92%, 92%

## 2. Draft season (D) and D-1, skaters, main league = max-GP regular-season row
(D = season ending in draft year, e.g. class 2020 -> 2019-20.)

| class | D shots | D n | D-1 shots | D-1 n |
|---|---|---|---|---|
| 2005 | 0% | 207 | 0% | 207 |
| 2006 | 0% | 186 | 0% | 186 |
| 2007 | 0% | 191 | 0% | 191 |
| 2008 | 0% | 187 | 0% | 187 |
| 2009 | 0% | 189 | 0% | 189 |
| 2010 | 0% | 189 | 0% | 189 |
| 2011 | 10% | 189 | 1% | 189 |
| 2012 | 0% | 186 | 11% | 186 |
| 2013 | 20% | 190 | 14% | 190 |
| 2014 | 18% | 188 | 16% | 188 |
| 2015 | 25% | 187 | 22% | 187 |
| 2016 | 27% | 192 | 26% | 192 |
| 2017 | 0% | 196 | 0% | 196 |
| 2018 | 0% | 188 | 0% | 188 |
| 2019 | 0% | 195 | 0% | 195 |
| 2020 | 0% | 196 | 0% | 196 |
| 2021 | 0% | 202 | 0% | 202 |
| 2022 | 0% | 205 | 0% | 205 |
| 2023 | 0% | 197 | 0% | 197 |
| 2024 | 0% | 201 | 0% | 201 |
| 2025 | 0% | 200 | 0% | 200 |
| 2026 | 0% | 191 | 0% | 191 |

By league family (CHL = OHL/WHL/QMJHL; US = USHL/NTDP/USDP/NCAA/high school; Europe/other = rest):

| family | D shots | n | D-1 shots | n |
|---|---|---|---|---|
| CHL | 7% | 1809 | 5% | 1349 |
| US | 7% | 754 | 13% | 699 |
| Europe/other | 0% | 1672 | 0% | 2158 |
| pro NA | 100% | 1 | 0% | 0 |

By main league in draft season (leagues with >= 15 skaters):

| main league (D) | shots | n |
|---|---|---|
| OHL | 5% | 750 |
| WHL | 0% | 648 |
| QMJHL | 22% | 411 |
| USHL | 15% | 373 |
| Swe-Jr. | 0% | 123 |
| U-18 | 0% | 107 |
| MHL | 0% | 106 |
| NTDP | 0% | 100 |
| J20 Nationell | 0% | 98 |
| High-MN | 0% | 91 |
| BCHL | 0% | 82 |
| NCAA | 0% | 78 |
| J20 SuperElit | 0% | 73 |
| SHL | 0% | 54 |
| U20 SM-sarja | 0% | 49 |
| USHS-Prep | 0% | 48 |
| Liiga | 0% | 46 |
| Sweden | 0% | 42 |
| Fin-Jr. | 0% | 41 |
| USHS-MN | 0% | 40 |
| KHL | 0% | 39 |
| U20 SM-liiga | 0% | 39 |
| AJHL | 0% | 38 |
| High-MA | 0% | 33 |
| USDP | 0% | 32 |
| Finland | 0% | 28 |
| WCHA | 0% | 27 |
| CCHA | 0% | 27 |
| Sweden-2 | 0% | 27 |
| HockeyAllsvenskan | 0% | 24 |
| VHL | 0% | 22 |
| H-East | 5% | 21 |
| High-CT | 0% | 20 |
| Czechia | 0% | 20 |
| Russia-Jr. | 0% | 19 |
| CzRep-Jr. | 0% | 18 |
| OJHL | 0% | 18 |
| Russia | 0% | 17 |
| Slovakia | 0% | 16 |
| U20 Nationell | 0% | 16 |
| ECAC | 0% | 15 |

Classes 2005-2010 and 2017-2026: 0% of drafted skaters have junior shots in D or D-1. Best class (2016) 27%; no class >= 30%.

## 3. Sanity checks (rows with shots present)
| league | rows w/ shots | shots<goals | spg>8 | pctg mismatch | zero shots GP>=10 | median spg | p5 | p95 |
|---|---|---|---|---|---|---|---|---|
| NHL | 11747 | 0 | 0 | 0 | 0 | 1.48 | 0.65 | 3.00 |
| AHL | 3404 | 0 | 0 | 2657 | 0 | 1.62 | 0.68 | 2.95 |
| USHL | 387 | 0 | 0 | 327 | 0 | 1.81 | 0.64 | 3.63 |
| QMJHL | 354 | 0 | 0 | 336 | 0 | 2.34 | 0.73 | 4.54 |
| WC-A | 263 | 0 | 0 | 4 | 0 | 1.70 | 0.70 | 3.10 |
| ECHL | 205 | 0 | 0 | 172 | 0 | 1.95 | 0.78 | 3.26 |
| OHL | 95 | 0 | 0 | 95 | 0 | 2.41 | 1.03 | 4.32 |
| WHL | 17 | 2 | 0 | 15 | 1 | 0.19 | -0.20 | 0.76 |
| NAHL | 12 | 0 | 0 | 11 | 0 | 2.00 | 1.33 | 2.88 |

Notes. shootingPctg is stored in PERCENT for AHL/CHL/USHL (13.27 = 13 G / 98 S) and as a fraction for NHL; the "pctg mismatch" column above compares on the wrong scale for non-NHL, so ignore it. Rescaled check: shootingPctg == goals/shots in every NHL/AHL/OHL/QMJHL/WHL/USHL row except 2 USHL rows; the only large inconsistencies are international rows (OG 45, 4 Nations 11). shots < goals: 0 outside WHL. Plausible shots/game: QMJHL median 2.3, OHL 2.4, USHL 1.8, AHL 1.6, NHL 1.5 (p95 4.5/4.3/3.6/3.0/3.0); no value above 8/game. WHL 2014-15 (15 rows) is bad: median 0.19 shots/game, 2 rows with shots < goals, e.g. 9 shots in 66 GP, so those are partial counts and must be discarded.

## 4. CHL coverage start and completeness
- QMJHL: shots first appear 2010-11 (85% of rows), 2011-12 only 12%, 2012-13 89%, 2013-14 86%, 2014-15 82%; absent 2015-16 on. Patchy.
- OHL: only 2015-16 (95 of 182 rows, 52%); nothing before or after. Patchy single season.
- WHL: only 2014-15, 17 rows of 167, values implausible. Effectively none.
- USHL: 2008-09 1 row -> 2012-13 92% / 2013-14 89% / 2014-15 77%, then 21% in 2015-16, none later.
- Coverage is by league-season snapshot, not by player: rows missing within a covered season belong to players with no shot tracking (partial teams), so it is not complete even inside covered seasons. The pattern (blocks of seasons, then nothing) suggests a one-off backfill by the NHL, not ongoing collection; the current 2026 draft class has zero.

## Recommendation
Do not use junior shots as an input for a 2027+ version. At most 27% of any class has a main-league shots figure, almost all from QMJHL/USHL, zero for classes 2017-2026 and for all European, NCAA, NTDP and WHL players, and the CHL pieces that exist are patchy and unreliable. A feature would be missing-not-at-random (tied to league and season), so gap handling would amount to imputing most of the rows, and the model would effectively learn league/year indicators. Only usable subset: QMJHL 2010-11 to 2014-15 and USHL 2011-12 to 2014-15 (classes ~2011-2016, CHL/USHL players only), too small and too old to feed a rating applied to current classes. Shots would need another source (CHL/league sites, InStat/Prospect Stats) before consideration; plusMinus has broad coverage in CHL/USHL/NCAA/KHL but is a team-context stat and absent in Swedish junior leagues.
