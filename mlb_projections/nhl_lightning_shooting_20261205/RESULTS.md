# Lightning: shooting above / below normal (exploration 12/5, data to 12/4; not audited, not content yet)
Query: `analysis.sql` (practice DB, nhl_skaters). Expected sh% = career, each past season rescaled to this season's league rate
for forwards/defence (F 13.3%, D 6.6% now; league overall 9.0% in 2010-11 -> 11.5% in 2026-27), then 375 shots of league average
added (an assumption: test other values). Goals vs expected = goals - shots x expected sh%.
Top: Guentzel +3.2 (21.7% vs 17.1 exp, 69 shots), Carlson +2.0, Hedman +2.0, Cirelli +1.6. Bottom: Point -4.6 (10.2% vs 19.5,
49 shots), Girgensons -2.9, Kucherov -2.7 (13.2% vs 16.7, 76 shots). Noise: 1 sd of goals at ~50-80 shots is ~2.8-3.1, so only
Point (~-1.6 sd) stands out; the rest are within ordinary variance.
Stickiness, next season vs this (40+ GP, 100+ shots, 2010-26): shots per game r 0.80 (F) / 0.75 (D); shooting % r 0.36 (F) / 0.23 (D).
Pooled F+D gives sh% r 0.62: inflated by mixing positions (D shoot lower every year), a confound to avoid.
Goalies: save % next season r 0.38 (1,000+ shots against). Vasilevskiy .901 this season (20 GP), his lowest; .900-.925 since 2016-17.

## Author follow-up 12/5: why 375, and should top players start higher? (`regression_amount_test.py`)
375 was a round assumption, not derived. From the data (100+ shot seasons 2010-26): true-talent sd of shooting % = 2.3 pts for
forwards, 1.4 for D, so the shots where signal = noise is ~190 (F) / ~260 (D). Out of sample (predict next season's sh%, 4,679
forward-seasons, shot-weighted RMSE): K 100 3.331, 200 3.287, 300 3.276, 375 3.276, 500 3.281, 800 3.302 -> flat 200-500; use ~300.
Author's idea, a higher starting point for top-line players: they do shoot better (forwards 18+ min 13.0%, 15-18 11.7%, 12-15 10.0%,
<12 8.6%), but regressing toward the ice-time tier's average predicted slightly WORSE (3.295 vs 3.276 at K 375): top players already
have thousands of shots, so the starting point barely moves them; tier is from last season's ice time (noisy). Power play: not
adjusted (NHL powerplay report has ppShots / ppTimeOnIce: next test = does a change in PP share explain sh% swings?).
