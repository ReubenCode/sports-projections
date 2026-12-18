# Study A test results (dplus.py test, read once)

Classes 2014-2019; frozen models from frozen/frozen_dplus.json (no refit). Drafted skaters with a player page 1146; rated with an H1 rating 1146 (F 719, D 427). Players re-drafted in a later class (left out): 0. Label map applied to D+1/D+2 rows: 0 labels (none). Unmapped draft-season / D-1 labels (row counts, before any metric): [].

Run record (review L8): marker test/STARTED; code at HEAD a572299e0a05fadf8fdc188eaa1dfcfe08ff2730 (before the marker commit); PREREG.sha256 history (every hash/re-hash):

```
42b31543 2026-12-18 13:17:28 -0500 NHL draft study A: FREEZE (PREREG.sha256: PREREG.md, dplus.py, dev code/outputs, frozen JSON, data manifest, first-study code)
```

## Populations

| Pos | rated | 10+ NHL GP in D+1 (set aside) | their 200+ in 7 rate | their regulars | primary pop | 200+ in 7 | rate | 100+ in 5 | no D+1 line | D+2 pop | 200+ in 7 | no D+2 line |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 719 | 18 | 1.000 | 18 | 701 | 123 | 0.175 | 114 | 0.006 | 654 | 80 | 0.020 |
| D | 427 | 5 | 0.800 | 4 | 422 | 50 | 0.118 | 49 | 0.007 | 402 | 34 | 0.022 |

## H1 (PRIMARY): forwards, D+1, 200+ NHL GP in 7, M1 vs M0

n 701, regulars 123. AUC slot 0.842 / M0 0.855 / M1 0.875.
AUC gain +0.0204 (-0.0178 to +0.0468) (class-cluster bootstrap 2000, seed 20261218).
Log-loss gain +0.0186 (-0.0093 to +0.0438) (+ = M1 better).
Classes with a positive AUC gain: 5 of 6 (needed: 5). t-interval lower end > 0 required for PASS: yes (review M1).
**Call (rule A + guard; FAIL checked first): INCONCLUSIVE**

Next to the call (secondary, specified before the run; they do not change the call): per-player bootstrap AUC gain +0.0204 (-0.0016 to +0.0431), log-loss +0.0186 (+0.0021 to +0.0340); t-interval over the 6 per-class AUC gains: mean +0.0101 (95% -0.0485 to +0.0688). Log-loss gain after an intercept-only recalibration of both models on these classes (review L9): +0.0200.

| class | n | regulars | AUC gain M1 vs M0 | log-loss gain |
|---|---|---|---|---|
| 2014 | 122 | 24 | +0.057 | +0.0526 |
| 2015 | 111 | 29 | +0.056 | +0.0598 |
| 2016 | 113 | 15 | +0.024 | +0.0177 |
| 2017 | 115 | 20 | +0.004 | +0.0035 |
| 2018 | 114 | 14 | -0.095 | -0.0445 |
| 2019 | 126 | 21 | +0.015 | +0.0211 |

## Defensemen, D+1, 200+ in 7, M1 vs M0 (SECONDARY, same rule, no call on the study)

n 422, regulars 50. AUC slot 0.875 / M0 0.880 / M1 0.883.
AUC gain +0.0030 (-0.0306 to +0.0247) (class-cluster bootstrap 2000, seed 20261218).
Log-loss gain +0.0114 (-0.0063 to +0.0247) (+ = M1 better).
Classes with a positive AUC gain: 4 of 6 (needed: 5). t-interval lower end > 0 required for PASS: yes (review M1).
**Call (rule A + guard; FAIL checked first): INCONCLUSIVE**

Next to the call (secondary, specified before the run; they do not change the call): per-player bootstrap AUC gain +0.0030 (-0.0247 to +0.0289), log-loss +0.0114 (-0.0018 to +0.0239); t-interval over the 6 per-class AUC gains: mean -0.0006 (95% -0.0479 to +0.0466). Log-loss gain after an intercept-only recalibration of both models on these classes (review L9): +0.0125.

| class | n | regulars | AUC gain M1 vs M0 | log-loss gain |
|---|---|---|---|---|
| 2014 | 63 | 4 | -0.013 | +0.0202 |
| 2015 | 72 | 10 | +0.018 | +0.0171 |
| 2016 | 74 | 8 | +0.038 | +0.0301 |
| 2017 | 78 | 9 | +0.018 | +0.0250 |
| 2018 | 69 | 11 | +0.022 | +0.0034 |
| 2019 | 66 | 8 | -0.086 | -0.0317 |

## Plain-unit view, forwards (with the call): thirds of D+1 scoring relative to slot (frozen dev line and cut points), 200+ in 7

Players without a D+1 line left out: 4.

| round group | third | n | regulars | became regular | slot-only expected | observed / expected |
|---|---|---|---|---|---|---|
| all | top | 247 | 65 | 0.263 | 0.174 | 1.52 |
| all | middle | 246 | 41 | 0.167 | 0.209 | 0.80 |
| all | bottom | 204 | 17 | 0.083 | 0.147 | 0.57 |
| round 1 | top | 41 | 32 | 0.780 | 0.543 | 1.44 |
| round 1 | middle | 47 | 29 | 0.617 | 0.624 | 0.99 |
| round 1 | bottom | 19 | 9 | 0.474 | 0.627 | 0.75 |
| round 2 | top | 35 | 15 | 0.429 | 0.252 | 1.70 |
| round 2 | middle | 39 | 5 | 0.128 | 0.261 | 0.49 |
| round 2 | bottom | 25 | 3 | 0.120 | 0.230 | 0.52 |
| rounds 3-7 | top | 171 | 18 | 0.105 | 0.069 | 1.52 |
| rounds 3-7 | middle | 160 | 7 | 0.044 | 0.074 | 0.59 |
| rounds 3-7 | bottom | 160 | 5 | 0.031 | 0.077 | 0.40 |

## Plain-unit view, defensemen (secondary): thirds of D+1 scoring relative to slot (frozen dev line and cut points), 200+ in 7

Players without a D+1 line left out: 3.

| round group | third | n | regulars | became regular | slot-only expected | observed / expected |
|---|---|---|---|---|---|---|
| all | top | 174 | 33 | 0.190 | 0.150 | 1.26 |
| all | middle | 124 | 11 | 0.089 | 0.137 | 0.65 |
| all | bottom | 121 | 6 | 0.050 | 0.109 | 0.45 |
| round 1 | top | 28 | 17 | 0.607 | 0.450 | 1.35 |
| round 1 | middle | 15 | 6 | 0.400 | 0.419 | 0.95 |
| round 1 | bottom | 8 | 1 | 0.125 | 0.412 | 0.30 |
| round 2 | top | 28 | 9 | 0.321 | 0.190 | 1.69 |
| round 2 | middle | 21 | 5 | 0.238 | 0.198 | 1.20 |
| round 2 | bottom | 19 | 5 | 0.263 | 0.193 | 1.36 |
| rounds 3-7 | top | 118 | 7 | 0.059 | 0.070 | 0.85 |
| rounds 3-7 | middle | 88 | 0 | 0.000 | 0.075 | 0.00 |
| rounds 3-7 | bottom | 94 | 0 | 0.000 | 0.067 | 0.00 |

## Secondary comparisons (class-cluster bootstrap CIs; the rule column is descriptive, not a call on the study)

| Pos | comparison | n | events | AUC base / new | AUC gain | log-loss gain | classes positive | rule A + guard |
|---|---|---|---|---|---|---|---|---|
| F | 100+ in 5: M1 vs M0 | 701 | 114 | 0.874 / 0.903 | +0.0285 (+0.0010 to +0.0513) | +0.0231 (-0.0015 to +0.0499) | 5 of 6 | INCONCLUSIVE |
| F | 200+ in 7: M1 vs slot | 701 | 123 | 0.842 / 0.875 | +0.0328 (-0.0174 to +0.0741) | +0.0271 (-0.0042 to +0.0598) | 4 of 6 | INCONCLUSIVE |
| F | 100+ in 5: M1 vs slot | 701 | 114 | 0.857 / 0.903 | +0.0459 (+0.0124 to +0.0753) | +0.0359 (+0.0071 to +0.0704) | 6 of 6 | INCONCLUSIVE |
| F | 200+ in 7: M1 without age step vs M0 | 701 | 123 | 0.855 / 0.875 | +0.0207 (-0.0173 to +0.0475) | +0.0188 (-0.0090 to +0.0441) | 5 of 6 | INCONCLUSIVE |
| F | 200+ in 7: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 701 | 123 | 0.855 / 0.876 | +0.0218 (-0.0168 to +0.0484) | +0.0190 (-0.0095 to +0.0449) | 5 of 6 | INCONCLUSIVE |
| F | 100+ in 5: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 701 | 114 | 0.874 / 0.902 | +0.0280 (+0.0008 to +0.0508) | +0.0223 (-0.0022 to +0.0494) | 4 of 6 | INCONCLUSIVE |
| D | 100+ in 5: M1 vs M0 | 422 | 49 | 0.887 / 0.901 | +0.0145 (+0.0064 to +0.0250) | +0.0231 (+0.0161 to +0.0295) | 6 of 6 | PASS |
| D | 200+ in 7: M1 vs slot | 422 | 50 | 0.875 / 0.883 | +0.0083 (-0.0370 to +0.0512) | +0.0156 (-0.0086 to +0.0379) | 3 of 6 | INCONCLUSIVE |
| D | 100+ in 5: M1 vs slot | 422 | 49 | 0.881 / 0.901 | +0.0203 (-0.0149 to +0.0544) | +0.0335 (+0.0171 to +0.0478) | 4 of 6 | INCONCLUSIVE |
| D | 200+ in 7: M1 without age step vs M0 | 422 | 50 | 0.880 / 0.883 | +0.0034 (-0.0309 to +0.0244) | +0.0118 (-0.0059 to +0.0246) | 4 of 6 | INCONCLUSIVE |
| D | 200+ in 7: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 422 | 50 | 0.879 / 0.883 | +0.0031 (-0.0327 to +0.0246) | +0.0114 (-0.0073 to +0.0251) | 4 of 6 | INCONCLUSIVE |
| D | 100+ in 5: M1 vs M0, rating rebuilt from 2005-13 only (MED 3) | 422 | 49 | 0.887 / 0.902 | +0.0144 (+0.0065 to +0.0240) | +0.0232 (+0.0163 to +0.0297) | 6 of 6 | PASS |

## D+2 (secondary): <= 9 NHL GP in D+1 and in D+2

| Pos | outcome | comparison | classes | n | events | AUC gain | log-loss gain |
|---|---|---|---|---|---|---|---|
| F | 200+ in 7 | M2 vs M1 | all | 654 | 80 | +0.0347 (+0.0133 to +0.0515) | +0.0196 (+0.0031 to +0.0365) |
| F | 200+ in 7 | M2 vs M1 | without 2019 | 533 | 64 | +0.0352 (+0.0040 to +0.0562) | +0.0178 (-0.0024 to +0.0386) |
| F | 200+ in 7 | M2 vs M0 | all | 654 | 80 | +0.0624 (+0.0036 to +0.1080) | +0.0344 (-0.0027 to +0.0665) |
| F | 200+ in 7 | M2 vs M0 | without 2019 | 533 | 64 | +0.0632 (-0.0112 to +0.1178) | +0.0307 (-0.0144 to +0.0697) |
| F | 100+ in 5 | M2 vs M1 | all | 654 | 69 | +0.0248 (+0.0043 to +0.0386) | +0.0186 (-0.0014 to +0.0384) |
| F | 100+ in 5 | M2 vs M1 | without 2019 | 533 | 57 | +0.0273 (+0.0019 to +0.0431) | +0.0184 (-0.0062 to +0.0427) |
| F | 100+ in 5 | M2 vs M0 | all | 654 | 69 | +0.0629 (+0.0093 to +0.1030) | +0.0370 (+0.0040 to +0.0706) |
| F | 100+ in 5 | M2 vs M0 | without 2019 | 533 | 57 | +0.0716 (-0.0014 to +0.1132) | +0.0382 (-0.0022 to +0.0792) |
| D | 200+ in 7 | M2 vs M1 | all | 402 | 34 | +0.0004 (-0.0168 to +0.0246) | +0.0035 (-0.0047 to +0.0116) |
| D | 200+ in 7 | M2 vs M1 | without 2019 | 339 | 27 | -0.0088 (-0.0192 to +0.0061) | +0.0005 (-0.0066 to +0.0064) |
| D | 200+ in 7 | M2 vs M0 | all | 402 | 34 | -0.0056 (-0.0221 to +0.0115) | +0.0103 (-0.0023 to +0.0209) |
| D | 200+ in 7 | M2 vs M0 | without 2019 | 339 | 27 | +0.0027 (-0.0032 to +0.0165) | +0.0123 (-0.0039 to +0.0239) |
| D | 100+ in 5 | M2 vs M1 | all | 402 | 33 | +0.0073 (-0.0173 to +0.0415) | +0.0054 (-0.0048 to +0.0169) |
| D | 100+ in 5 | M2 vs M1 | without 2019 | 339 | 29 | +0.0096 (-0.0188 to +0.0486) | +0.0053 (-0.0066 to +0.0186) |
| D | 100+ in 5 | M2 vs M0 | all | 402 | 33 | +0.0117 (-0.0131 to +0.0522) | +0.0200 (+0.0045 to +0.0343) |
| D | 100+ in 5 | M2 vs M0 | without 2019 | 339 | 29 | +0.0128 (-0.0142 to +0.0580) | +0.0216 (+0.0029 to +0.0372) |

## By D+1 league family (secondary), 200+ in 7, M1 vs M0

| Pos | family | n | regulars | AUC gain | log-loss gain |
|---|---|---|---|---|---|
| F | CHL | 324 | 60 | +0.037 | +0.0283 |
| F | NCAA | 145 | 30 | +0.033 | +0.0292 |
| F | European men's | 124 | 23 | +0.007 | -0.0110 |
| F | other | 108 | 10 | -0.024 | +0.0092 |
| D | CHL | 181 | 24 | +0.006 | +0.0102 |
| D | NCAA | 102 | 16 | -0.037 | +0.0097 |
| D | European men's | 72 | 7 | +0.092 | +0.0161 |
| D | other | 67 | 3 | +0.010 | +0.0121 |

League path (secondary, descriptive; path is not a model input):

| Pos | D+1 main family | n | regulars | rate | M0 mean prediction | M1 mean prediction |
|---|---|---|---|---|---|---|
| F | CHL | 324 | 60 | 0.185 | 0.200 | 0.213 |
| F | NCAA | 145 | 30 | 0.207 | 0.196 | 0.198 |
| F | Europe men's top league | 99 | 19 | 0.192 | 0.188 | 0.226 |
| F | USHL | 34 | 0 | 0.000 | 0.071 | 0.061 |
| F | Europe junior (U20) | 34 | 0 | 0.000 | 0.055 | 0.036 |
| F | Europe men's 2nd tier | 24 | 4 | 0.167 | 0.085 | 0.075 |
| F | NA pro (AHL/minor) | 20 | 10 | 0.500 | 0.394 | 0.469 |
| F | Canadian junior A | 10 | 0 | 0.000 | 0.031 | 0.016 |
| F | US high school/prep | 5 | 0 | 0.000 | 0.029 | 0.018 |
| F | (no D+1 line) | 4 | 0 | 0.000 | 0.118 | 0.013 |
| F | US junior (other) | 1 | 0 | 0.000 | 0.220 | 0.130 |
| F | Europe men's lower tier | 1 | 0 | 0.000 | 0.010 | 0.008 |
| D | CHL | 181 | 24 | 0.133 | 0.168 | 0.175 |
| D | NCAA | 102 | 16 | 0.157 | 0.155 | 0.156 |
| D | Europe men's top league | 55 | 7 | 0.127 | 0.156 | 0.161 |
| D | USHL | 23 | 0 | 0.000 | 0.052 | 0.037 |
| D | Europe junior (U20) | 21 | 1 | 0.048 | 0.064 | 0.043 |
| D | Europe men's 2nd tier | 17 | 0 | 0.000 | 0.095 | 0.068 |
| D | NA pro (AHL/minor) | 9 | 2 | 0.222 | 0.306 | 0.409 |
| D | Canadian junior A | 8 | 0 | 0.000 | 0.057 | 0.028 |
| D | (no D+1 line) | 3 | 0 | 0.000 | 0.125 | 0.042 |
| D | US high school/prep | 3 | 0 | 0.000 | 0.046 | 0.032 |

## Calibration (secondary): observed vs predicted by fifth, 200+ in 7

| Pos | model | fifth | n | mean predicted | observed |
|---|---|---|---|---|---|
| F | M0 | 1 | 141 | 0.031 | 0.014 |
| F | M0 | 2 | 140 | 0.058 | 0.071 |
| F | M0 | 3 | 140 | 0.098 | 0.064 |
| F | M0 | 4 | 140 | 0.190 | 0.129 |
| F | M0 | 5 | 140 | 0.531 | 0.600 |
| F | M1 | 1 | 141 | 0.015 | 0.014 |
| F | M1 | 2 | 140 | 0.043 | 0.050 |
| F | M1 | 3 | 140 | 0.092 | 0.064 |
| F | M1 | 4 | 140 | 0.205 | 0.136 |
| F | M1 | 5 | 140 | 0.610 | 0.614 |
| D | M0 | 1 | 85 | 0.031 | 0.012 |
| D | M0 | 2 | 84 | 0.055 | 0.000 |
| D | M0 | 3 | 84 | 0.092 | 0.048 |
| D | M0 | 4 | 84 | 0.156 | 0.131 |
| D | M0 | 5 | 85 | 0.405 | 0.400 |
| D | M1 | 1 | 85 | 0.016 | 0.000 |
| D | M1 | 2 | 84 | 0.044 | 0.012 |
| D | M1 | 3 | 84 | 0.078 | 0.048 |
| D | M1 | 4 | 84 | 0.159 | 0.131 |
| D | M1 | 5 | 85 | 0.454 | 0.400 |

