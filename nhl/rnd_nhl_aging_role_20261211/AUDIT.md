# Blind audit: NHL aging part 3 (role vs skill), 2026-12-11

Auditor: fresh agent, own code on `cache/role.pkl` (read-only), not the study's `analyze.py` (scratch scripts, not committed;
the delta-method definition was re-implemented from the 12/9 `curve()`/`_rel()` text, ages with >= 30 pairs, 3-age smoothing,
weights = harmonic mean of the two seasons' 5v5 minutes). Branch `audit-nhl-aging-role` from `rnd-nhl-aging-role-20261211`.

**Verdict: CONFIRMED WITH FIXES** (wording only; every core number reproduced, the answer rule was applied as written).

## 1. Prereg integrity: pass
- `sha256sum PREREG.md` = `6ba82e30...ea58`, equals `PREREG.sha256` (and RESULTS cites the same prefix).
- Commit order 66f1b10d (code, synthetic, counts) -> a050a7fb (PREREG.md + PREREG.sha256 only, 2 files) -> d3315c29 (RESULTS + out/).
  `git diff 66f1b10d d3315c29 -- build.py analyze.py` is empty: code unchanged after the prereg.
- `--dry` disclosure: the PREREG discloses that Poisson-noise dry run printed the real TOI (-0.7%), 5v5 TOI and QoC changes, which
  depend on no scoring outcome. It does not undermine the tests: all three answer-rule quantities (E_stable, E_U1, per-game W1) use
  scoring, none was seen, and the answer categories were fixed before. It does make E_U1 "little" a foreseeable result (PREREG says
  so itself); so the usage test is not independent evidence beyond "ice time barely moves". RESULTS says this. Fine.
- Answer rule: E_stable +0.04 [-0.24,+0.36] -> little (CI spans little/some = leaning); E_U1 -0.02 [-0.15,+0.08] -> little (sure);
  same category -> "role explains little". Applied exactly as written. Per-game CI [-16.4,-6.8] entirely below 0 -> "falls". Beta CI
  entirely above 0 -> "move together" reading. All correct.

## 2. Tiers and curves: reproduced
Tier recompute (top-6 by all-strength TOI/game within team-season, gp_primary >= 20): 98.4% agreement with the cache tier on 4,089
forwards (the 1.6% are traded players, whose cache tier uses TOI with the primary team while the cache keeps only combined TOI);
exactly 6 top-6 in all 284 team-seasons. Spot checks (season_start = first year): TOR 2023-24 Marner 21.3, Matthews 21.0, Nylander 19.9,
Tavares 17.9, Bertuzzi, Jarnkrok top-6, Domi 7th; EDM 2022-23 McDavid, Draisaitl, Hyman, Nugent-Hopkins, Kane, Yamamoto top-6;
COL 2023-24 Rantanen, MacKinnon, Nichushkin, Lehkonen, Drouin, O'Connor. All plausible. Labels top/bottom are the right way round.

| Quantity (F, 5v5, survivors, 24->30) | Study | Audit |
|---|---|---|
| Pairs at ages 24-29 / same-tier pairs | 1,510 / 1,267 | 1,510 / 1,267 |
| Points/60, all pairs | -11.5% [-15.6,-6.8] | -11.48% (boot B=300 [-15.7,-6.9]) |
| Role-stable | -11.0% [-16.3,-5.4] | -10.99% (boot [-16.5,-6.1]) |
| E_stable | +0.04 [-0.24,+0.36] | +0.043 (boot [-0.22,+0.34]) |
| beta (TOI) | +0.63 | +0.61 (my dummy-per-age WLS; same sign and size) |
| Usage-adjusted W1 / E_U1 | -11.7% / -0.02 | -11.75% / -0.023 |
| Points/game | -11.9% [-16.4,-6.8] | -11.88% (boot [-16.5,-6.9]) |
| All-strength TOI/game | -0.7% [-2.6,+1.2] | -0.69% (boot [-2.7,+1.0]) |
| 5v5 TOI/game | -2.0% | -1.96% |
| Top-6 stable / bottom-6 stable | -6.8% / -20.0% | -6.77% / -19.99% |
| 30->34: points/60, per game, TOI | -15.3 / -20.8 / ~-10 | -15.3 / -20.8 / -10.2 |
Not re-run: Tier B, defencemen, IMP, mixed model, sensitivities (trusted from `out/analyze.txt`; synthetic check not re-run).

## 3. Selection explanation of top-6 vs bottom-6: supported (audit check)
Same pairs, 24-29, raw pooled rate change per season: top-6 -> bottom-6 movers (n 126) -8.4%, bottom-6 -> top-6 movers (n 112) +4.8%;
stayers: top-6 -1.1%, bottom-6 -3.9% (pooled, unsmoothed). Movers' ice time changed -10.9% / +12.5%. So tier changes follow scoring
changes, as RESULTS argues. Good support for "selection, not a role effect".

## 4. Interpretation: sound, with fixes
(a) Selection on the outcome is stated (Limits, Short answer "by design, partly selected", synthetic +0.15 from selection alone). Adequate,
but the headline bullet "Role-stable ... Share explained +0.04" reads like a clean role-held-fixed test. Fix: add one clause there
("roles follow scoring, so this set drops players whose scoring fell; it can understate the decline, and a share near 0 cannot rule out
a role effect of +/-0.2 to 0.3").
(b) The +0.63 mixing of coach reaction and harder minutes is stated (beta bullet, Synthetic section). Fix: the bullet heading "has the
opposite sign from harder minutes" overstates; reword to "is net of harder minutes and coach reaction, and comes out positive".
Also say beta is a season-to-season, within-player slope (injury, line changes), not an age effect.
(c) "Per game falls" is qualified in the key table (S/IMP/RE, 5v5) and the Short answer ("from 24 to 30"). The first sentence of the
Short answer should say "among forwards who stay in the league, 5v5". Fix.
(d) Top-6 vs bottom-6 is tagged "not pre-registered as a test" and "do not publish", but is listed under Sensitivities (it was a
pre-listed sensitivity) while the selection story is post hoc. Fix: label the explanation "post-hoc (exploratory)", and cite the mover
numbers in section 3 above as its support.
Other: "645 forwards with a back-to-back pair" sits next to "1,510 pairs starting at ages 24-29"; 645 is all ages, 467 players
contribute pairs at 24-29. Fix: say "645 forwards (467 with a pair starting at 24-29)". Header line "Not yet blind-audited" must now say audited
with this file. The "decline is skill" reading: results show per-60 and per-game fall at constant ice time among survivors; they do
not separate skill from zone starts/score effects (already stated).

## 5. Wording
No "AI", no betting/odds/pick language (grep clean). Plain and not overclaiming apart from the fixes above. The all-situations 16-season
"sure" label for usage and the "little (leaning)" role-stable label are consistent with the rule.

## 6. Draft answer for a commenter (numbers reproduced above)
"I checked that directly. Among forwards who stay in the league, ice time per game barely changes from 24 to 30 (-0.7%), and the
average ice time of the opponents they face is flat (+0.1%), so there is no rising workload or tougher slate for it to explain.
Putting each season back on the previous season's ice time leaves the 5v5 points/60 drop at -11.7% versus -11.5% unadjusted, and
forwards who kept the same top-6 or bottom-6 role show -11.0%; per game it is -11.9%. It is descriptive and 5v5 only (zone starts and
score state are not controlled), and ice time and scoring move together year to year, so it cannot prove the harder-minutes effect is
zero, but it is not what is driving this decline."
