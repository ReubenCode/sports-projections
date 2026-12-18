# dplus.py dev check (classes 2005-2013 ONLY; no test-class page opened)

## dev_dplus.py re-run from the backup cache (temp folder), byte comparison with the committed files

dev_results.md: IDENTICAL; dev_frozen_candidates.json: DIFFERENT. dev_frozen_candidates.json: 245 numbers differ, largest absolute difference 6.7e-15; non-numeric or structural differences: 0.

## Frozen test path on the dev classes

load_classes(2005, 2013) + frame() from the JSON-round-tripped frozen objects reproduces dev_dplus.py's dev frame exactly (1711 rated skaters; columns log_pick, log_pick2, h1_rating, prod, prod_d1_f, d1_missing, age_in_class, overage_years, dp1_f, dp1_missing, dp2_f, dp2_missing, h1_rb, dp1_noage_f, dp1_raw, nhl_gp_dp1, nhl_gp_dp2, reg, y5, pid, year, pos; imputed D+1/D+2 values bit-identical to dev_dplus.impute_dp). Re-drafted players left out: 1 with the re-draft rule through 2019 (dev_dplus: 1), 1 through 2026 (test-time rule; dev players drafted 1911 vs 1911).

Frozen models (slot/M0/M1/M2, F and D, both outcomes) equal dev_frozen_candidates.json: True; thirds line + cut points equal: True; same leagues, nodes and pair count: True, largest factor / age-step difference 5.1e-15 (float summation order in the network fit; every dev row below is identical).

## Dev tables recomputed by dplus.py (LOCO) and found verbatim in dev/dev_results.md

- populations: 2 of 2 rows identical
- D+1: 4 of 4 rows identical
- D+2: 4 of 4 rows identical
- per class: 18 of 18 rows identical
- thirds: 6 of 6 rows identical
- no age step: 2 of 2 rows identical
- coefficients (frozen all-dev M1): 10 of 10 rows identical

**All dev rows reproduced: True**

## MED 3 (dev): stats rating rebuilt from 2005-2013 draftees only vs the first study's back-test rating

| Pos | outcome | AUC gain M1 vs M0, back-test rating (primary) | AUC gain, rebuilt rating | log-loss gain, back-test | log-loss gain, rebuilt |
|---|---|---|---|---|---|
| F | reg | +0.0410 (+0.0323 to +0.0513) | +0.0406 (+0.0314 to +0.0510) | +0.0245 (+0.0078 to +0.0378) | +0.0244 (+0.0072 to +0.0382) |
| F | y5 | +0.0337 (+0.0258 to +0.0439) | +0.0337 (+0.0254 to +0.0446) | +0.0212 (+0.0075 to +0.0332) | +0.0201 (+0.0049 to +0.0334) |
| D | reg | +0.0307 (-0.0035 to +0.0579) | +0.0313 (-0.0032 to +0.0591) | +0.0179 (-0.0002 to +0.0290) | +0.0184 (-0.0002 to +0.0297) |
| D | y5 | +0.0446 (+0.0162 to +0.0687) | +0.0447 (+0.0149 to +0.0685) | +0.0232 (+0.0113 to +0.0329) | +0.0234 (+0.0111 to +0.0335) |

Correlation of the two ratings among rated dev skaters (Spearman, within class, mean): 0.979.

## 6-cluster interval check (dev): class-cluster bootstrap vs t-interval over class gains vs per-player bootstrap

| Pos | cluster bootstrap (9 dev classes) | t-interval over 9 class gains | per-player bootstrap |
|---|---|---|---|
| F | +0.0410 (+0.0323 to +0.0513) | +0.0408 (+0.0287 to +0.0530) | +0.0410 (+0.0226 to +0.0605) |
| D | +0.0307 (-0.0035 to +0.0579) | +0.0250 (-0.0125 to +0.0625) | +0.0307 (+0.0022 to +0.0586) |

## Code checks on dev classes: label scan (step 4 code) and forward-check core

label_scan(2005, 2013): 6 unmapped labels in D+1/D+2 rows of dev draftees (they get no factor, as in dev_dplus.py).

## Forward-check core run on DEV classes 2012-2013 (code check only; outcome from the same 12/17 snapshot; the first study's H1 model is in-sample for these classes)

Inputs from the 12/17 snapshot; outcome from ~/rnd_data_backup/nhl_draft_20261217/cache/landing. Re-drafted later (left out): 1. Rated skaters 376. Unmapped draft-season / D-1 labels: [].

| Pos | class | n | 100+ in 5 | AUC M0 / M1 | AUC gain (per-player bootstrap) | log-loss gain |
|---|---|---|---|---|---|---|
| F | 2012 | 105 | 13 | 0.911 / 0.930 | +0.0184 (-0.0129 to +0.0580) | +0.0156 (-0.0083 to +0.0364) |
| F | 2013 | 116 | 20 | 0.842 / 0.870 | +0.0286 (-0.0202 to +0.0822) | +0.0324 (-0.0011 to +0.0676) |
| F | pooled | 221 | 33 | 0.875 / 0.898 | +0.0235 (-0.0092 to +0.0587) | +0.0244 (+0.0038 to +0.0459) |
| D | 2012 | 77 | 15 | 0.826 / 0.881 | +0.0548 (+0.0136 to +0.1095) | +0.0440 (+0.0121 to +0.0783) |
| D | 2013 | 67 | 5 | 0.900 / 0.974 | +0.0742 (+0.0000 to +0.2166) | +0.0376 (+0.0072 to +0.0744) |
| D | pooled | 144 | 20 | 0.854 / 0.907 | +0.0528 (+0.0190 to +0.0947) | +0.0410 (+0.0193 to +0.0650) |

---

# Test report function run on DEV LOCO predictions (2005-2013; code check, guard = 8 of 9 here)

## Populations

| Pos | rated | 10+ NHL GP in D+1 (set aside) | their 200+ in 7 rate | their regulars | primary pop | 200+ in 7 | rate | 100+ in 5 | no D+1 line | D+2 pop | 200+ in 7 | no D+2 line |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 1069 | 31 | 0.935 | 29 | 1038 | 175 | 0.169 | 156 | 0.012 | 974 | 123 | 0.016 |
| D | 642 | 11 | 0.909 | 10 | 631 | 87 | 0.138 | 74 | 0.016 | 604 | 64 | 0.022 |

## H1 (PRIMARY): forwards, D+1, 200+ NHL GP in 7, M1 vs M0

n 1038, regulars 175. AUC slot 0.800 / M0 0.811 / M1 0.852.
AUC gain +0.0410 (+0.0323 to +0.0513) (class-cluster bootstrap 2000, seed 20261218).
Log-loss gain +0.0245 (+0.0078 to +0.0378) (+ = M1 better).
Classes with a positive AUC gain: 9 of 9 (needed: 8).
**Call (rule A + guard): PASS**

Next to the call (secondary, specified before the run; they do not change the call): per-player bootstrap AUC gain +0.0410 (+0.0226 to +0.0605), log-loss +0.0245 (+0.0103 to +0.0377); t-interval over the 9 per-class AUC gains: mean +0.0408 (95% +0.0287 to +0.0530).

| class | n | regulars | AUC gain M1 vs M0 | log-loss gain |
|---|---|---|---|---|
| 2005 | 118 | 21 | +0.040 | -0.0330 |
| 2006 | 120 | 25 | +0.020 | +0.0393 |
| 2007 | 127 | 13 | +0.021 | +0.0115 |
| 2008 | 106 | 13 | +0.059 | +0.0281 |
| 2009 | 115 | 20 | +0.054 | +0.0331 |
| 2010 | 117 | 21 | +0.060 | +0.0363 |
| 2011 | 114 | 24 | +0.048 | +0.0493 |
| 2012 | 105 | 18 | +0.024 | +0.0182 |
| 2013 | 116 | 20 | +0.041 | +0.0397 |

## Defensemen, D+1, 200+ in 7, M1 vs M0 (SECONDARY, same rule, no call on the study)

n 631, regulars 87. AUC slot 0.768 / M0 0.806 / M1 0.836.
AUC gain +0.0307 (-0.0035 to +0.0579) (class-cluster bootstrap 2000, seed 20261218).
Log-loss gain +0.0179 (-0.0002 to +0.0290) (+ = M1 better).
Classes with a positive AUC gain: 8 of 9 (needed: 8).
**Call (rule A + guard): INCONCLUSIVE**

Next to the call (secondary, specified before the run; they do not change the call): per-player bootstrap AUC gain +0.0307 (+0.0022 to +0.0586), log-loss +0.0179 (+0.0025 to +0.0331); t-interval over the 9 per-class AUC gains: mean +0.0250 (95% -0.0125 to +0.0625).

| class | n | regulars | AUC gain M1 vs M0 | log-loss gain |
|---|---|---|---|---|
| 2005 | 86 | 10 | +0.064 | +0.0275 |
| 2006 | 63 | 3 | +0.044 | +0.0222 |
| 2007 | 60 | 8 | +0.036 | +0.0090 |
| 2008 | 73 | 14 | +0.031 | +0.0351 |
| 2009 | 68 | 9 | +0.038 | +0.0311 |
| 2010 | 67 | 7 | +0.060 | +0.0325 |
| 2011 | 70 | 7 | -0.100 | -0.0428 |
| 2012 | 77 | 21 | +0.026 | +0.0186 |
| 2013 | 67 | 8 | +0.025 | +0.0257 |

## Plain-unit view, forwards (with the call): thirds of D+1 scoring relative to slot (frozen dev line and cut points), 200+ in 7

Players without a D+1 line left out: 12.

| round group | third | n | regulars | became regular | slot-only expected | observed / expected |
|---|---|---|---|---|---|---|
| all | top | 342 | 77 | 0.225 | 0.143 | 1.58 |
| all | middle | 342 | 65 | 0.190 | 0.203 | 0.94 |
| all | bottom | 342 | 33 | 0.096 | 0.162 | 0.60 |
| round 1 | top | 31 | 24 | 0.774 | 0.550 | 1.41 |
| round 1 | middle | 60 | 36 | 0.600 | 0.605 | 0.99 |
| round 1 | bottom | 42 | 20 | 0.476 | 0.558 | 0.85 |
| round 2 | top | 48 | 18 | 0.375 | 0.244 | 1.54 |
| round 2 | middle | 60 | 17 | 0.283 | 0.259 | 1.09 |
| round 2 | bottom | 50 | 6 | 0.120 | 0.248 | 0.48 |
| rounds 3-7 | top | 263 | 35 | 0.133 | 0.076 | 1.74 |
| rounds 3-7 | middle | 222 | 12 | 0.054 | 0.079 | 0.68 |
| rounds 3-7 | bottom | 250 | 7 | 0.028 | 0.078 | 0.36 |

## Plain-unit view, defensemen (secondary): thirds of D+1 scoring relative to slot (frozen dev line and cut points), 200+ in 7

Players without a D+1 line left out: 10.

| round group | third | n | regulars | became regular | slot-only expected | observed / expected |
|---|---|---|---|---|---|---|
| all | top | 207 | 47 | 0.227 | 0.125 | 1.81 |
| all | middle | 207 | 31 | 0.150 | 0.168 | 0.89 |
| all | bottom | 207 | 9 | 0.043 | 0.123 | 0.35 |
| round 1 | top | 24 | 14 | 0.583 | 0.419 | 1.39 |
| round 1 | middle | 38 | 20 | 0.526 | 0.478 | 1.10 |
| round 1 | bottom | 24 | 7 | 0.292 | 0.423 | 0.69 |
| round 2 | top | 26 | 9 | 0.346 | 0.194 | 1.79 |
| round 2 | middle | 40 | 4 | 0.100 | 0.198 | 0.50 |
| round 2 | bottom | 25 | 1 | 0.040 | 0.199 | 0.20 |
| rounds 3-7 | top | 157 | 24 | 0.153 | 0.069 | 2.21 |
| rounds 3-7 | middle | 129 | 7 | 0.054 | 0.068 | 0.80 |
| rounds 3-7 | bottom | 158 | 1 | 0.006 | 0.065 | 0.10 |

## Secondary comparisons (class-cluster bootstrap CIs; the rule column is descriptive, not a call on the study)

| Pos | comparison | n | events | AUC base / new | AUC gain | log-loss gain | classes positive | rule A + guard |
|---|---|---|---|---|---|---|---|---|
| F | 100+ in 5: M1 vs M0 | 1038 | 156 | 0.838 / 0.872 | +0.0337 (+0.0258 to +0.0439) | +0.0212 (+0.0075 to +0.0332) | 9 of 9 | PASS |
| F | 200+ in 7: M1 vs slot | 1038 | 175 | 0.800 / 0.852 | +0.0518 (+0.0325 to +0.0720) | +0.0290 (+0.0027 to +0.0474) | 9 of 9 | PASS |
| F | 100+ in 5: M1 vs slot | 1038 | 156 | 0.826 / 0.872 | +0.0457 (+0.0302 to +0.0604) | +0.0261 (+0.0038 to +0.0417) | 9 of 9 | PASS |
| F | 200+ in 7: M1 without age step vs M0 | 1038 | 175 | 0.811 / 0.852 | +0.0411 (+0.0324 to +0.0516) | +0.0255 (+0.0104 to +0.0376) | 9 of 9 | PASS |
| F | 200+ in 7: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 1038 | 175 | 0.811 / 0.852 | +0.0406 (+0.0314 to +0.0510) | +0.0244 (+0.0072 to +0.0382) | 9 of 9 | PASS |
| F | 100+ in 5: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 1038 | 156 | 0.837 / 0.871 | +0.0337 (+0.0254 to +0.0446) | +0.0201 (+0.0049 to +0.0334) | 9 of 9 | PASS |
| D | 100+ in 5: M1 vs M0 | 631 | 74 | 0.822 / 0.867 | +0.0446 (+0.0162 to +0.0687) | +0.0232 (+0.0113 to +0.0329) | 7 of 9 | INCONCLUSIVE |
| D | 200+ in 7: M1 vs slot | 631 | 87 | 0.768 / 0.836 | +0.0681 (+0.0155 to +0.1163) | +0.0315 (+0.0012 to +0.0517) | 8 of 9 | PASS |
| D | 100+ in 5: M1 vs slot | 631 | 74 | 0.768 / 0.867 | +0.0985 (+0.0626 to +0.1266) | +0.0375 (+0.0208 to +0.0513) | 9 of 9 | PASS |
| D | 200+ in 7: M1 without age step vs M0 | 631 | 87 | 0.806 / 0.837 | +0.0314 (-0.0025 to +0.0587) | +0.0182 (+0.0006 to +0.0290) | 8 of 9 | INCONCLUSIVE |
| D | 200+ in 7: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 631 | 87 | 0.806 / 0.837 | +0.0313 (-0.0032 to +0.0591) | +0.0184 (-0.0002 to +0.0297) | 8 of 9 | INCONCLUSIVE |
| D | 100+ in 5: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 631 | 74 | 0.823 / 0.868 | +0.0447 (+0.0149 to +0.0685) | +0.0234 (+0.0111 to +0.0335) | 7 of 9 | INCONCLUSIVE |

## D+2 (secondary): <= 9 NHL GP in D+1 and in D+2

| Pos | outcome | comparison | classes | n | events | AUC gain | log-loss gain |
|---|---|---|---|---|---|---|---|
| F | 200+ in 7 | M2 vs M1 | all | 974 | 123 | +0.0432 (+0.0159 to +0.0711) | +0.0240 (+0.0088 to +0.0384) |
| F | 200+ in 7 | M2 vs M0 | all | 974 | 123 | +0.0961 (+0.0669 to +0.1264) | +0.0465 (+0.0297 to +0.0613) |
| F | 100+ in 5 | M2 vs M1 | all | 974 | 101 | +0.0424 (+0.0177 to +0.0689) | +0.0225 (+0.0108 to +0.0361) |
| F | 100+ in 5 | M2 vs M0 | all | 974 | 101 | +0.0912 (+0.0682 to +0.1204) | +0.0405 (+0.0289 to +0.0524) |
| D | 200+ in 7 | M2 vs M1 | all | 604 | 64 | +0.0264 (+0.0146 to +0.0346) | +0.0116 (+0.0068 to +0.0162) |
| D | 200+ in 7 | M2 vs M0 | all | 604 | 64 | +0.0603 (+0.0144 to +0.0920) | +0.0251 (+0.0060 to +0.0376) |
| D | 100+ in 5 | M2 vs M1 | all | 604 | 51 | +0.0244 (+0.0098 to +0.0373) | +0.0097 (+0.0034 to +0.0159) |
| D | 100+ in 5 | M2 vs M0 | all | 604 | 51 | +0.0846 (+0.0431 to +0.1200) | +0.0293 (+0.0153 to +0.0418) |

## By D+1 league family (secondary), 200+ in 7, M1 vs M0

| Pos | family | n | regulars | AUC gain | log-loss gain |
|---|---|---|---|---|---|
| F | CHL | 531 | 96 | +0.049 | +0.0310 |
| F | NCAA | 218 | 35 | +0.020 | +0.0100 |
| F | European men's | 136 | 31 | +0.035 | +0.0461 |
| F | other | 153 | 13 | +0.015 | +0.0034 |
| D | CHL | 303 | 45 | +0.037 | +0.0278 |
| D | NCAA | 145 | 23 | +0.046 | +0.0120 |
| D | European men's | 79 | 12 | -0.036 | -0.0243 |
| D | other | 104 | 7 | +0.127 | +0.0295 |

League path (secondary, descriptive; path is not a model input):

| Pos | D+1 main family | n | regulars | rate | M0 mean prediction | M1 mean prediction |
|---|---|---|---|---|---|---|
| F | CHL | 531 | 96 | 0.181 | 0.188 | 0.193 |
| F | NCAA | 218 | 35 | 0.161 | 0.164 | 0.153 |
| F | Europe men's top league | 110 | 26 | 0.236 | 0.179 | 0.201 |
| F | USHL | 60 | 1 | 0.017 | 0.082 | 0.056 |
| F | Europe junior (U20) | 28 | 3 | 0.107 | 0.081 | 0.050 |
| F | NA pro (AHL/minor) | 23 | 8 | 0.348 | 0.232 | 0.254 |
| F | Europe men's 2nd tier | 22 | 5 | 0.227 | 0.201 | 0.207 |
| F | Canadian junior A | 19 | 0 | 0.000 | 0.051 | 0.040 |
| F | (no D+1 line) | 12 | 0 | 0.000 | 0.074 | 0.014 |
| F | US high school/prep | 8 | 1 | 0.125 | 0.047 | 0.038 |
| F | Europe men's lower tier | 4 | 0 | 0.000 | 0.068 | 0.025 |
| F | US junior (other) | 3 | 0 | 0.000 | 0.055 | 0.053 |
| D | CHL | 303 | 45 | 0.149 | 0.158 | 0.162 |
| D | NCAA | 145 | 23 | 0.159 | 0.151 | 0.148 |
| D | Europe men's top league | 57 | 9 | 0.158 | 0.133 | 0.132 |
| D | USHL | 42 | 2 | 0.048 | 0.066 | 0.055 |
| D | Europe men's 2nd tier | 22 | 3 | 0.136 | 0.111 | 0.105 |
| D | Europe junior (U20) | 17 | 1 | 0.059 | 0.042 | 0.040 |
| D | Canadian junior A | 13 | 1 | 0.077 | 0.061 | 0.060 |
| D | NA pro (AHL/minor) | 11 | 3 | 0.273 | 0.179 | 0.223 |
| D | US high school/prep | 10 | 0 | 0.000 | 0.073 | 0.041 |
| D | (no D+1 line) | 10 | 0 | 0.000 | 0.062 | 0.014 |
| D | NA midget/prep/junior B | 1 | 0 | 0.000 | 0.047 | 0.035 |

## Calibration (secondary): observed vs predicted by fifth, 200+ in 7

| Pos | model | fifth | n | mean predicted | observed |
|---|---|---|---|---|---|
| F | M0 | 1 | 208 | 0.029 | 0.038 |
| F | M0 | 2 | 207 | 0.057 | 0.043 |
| F | M0 | 3 | 208 | 0.093 | 0.091 |
| F | M0 | 4 | 207 | 0.175 | 0.188 |
| F | M0 | 5 | 208 | 0.487 | 0.481 |
| F | M1 | 1 | 208 | 0.011 | 0.014 |
| F | M1 | 2 | 207 | 0.043 | 0.043 |
| F | M1 | 3 | 208 | 0.086 | 0.072 |
| F | M1 | 4 | 207 | 0.183 | 0.208 |
| F | M1 | 5 | 208 | 0.519 | 0.505 |
| D | M0 | 1 | 127 | 0.024 | 0.008 |
| D | M0 | 2 | 126 | 0.047 | 0.079 |
| D | M0 | 3 | 126 | 0.078 | 0.071 |
| D | M0 | 4 | 126 | 0.144 | 0.143 |
| D | M0 | 5 | 126 | 0.400 | 0.389 |
| D | M1 | 1 | 127 | 0.012 | 0.016 |
| D | M1 | 2 | 126 | 0.032 | 0.032 |
| D | M1 | 3 | 126 | 0.068 | 0.071 |
| D | M1 | 4 | 126 | 0.148 | 0.167 |
| D | M1 | 5 | 126 | 0.431 | 0.405 |

