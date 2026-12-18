# Test results (study.py test)

Unmapped labels: [('Prospects Challenge', 64), ('PHC', 33), ('MNHP', 29), ('Svenska Cupen U20', 13), ('DHL Cup', 11), ('Circle K Classic', 8), ('US 18U Nationals', 7), ('JPL-Pro', 6), ('US 16U Nationals', 6), ('OGQ', 3), ('NEPACK 18U', 3), ('CPSHA', 3), ('TNPHL', 3), ('NBPEI', 2), ('NEPACK 16U', 2), ('International', 2), ('Telus Cup', 2), ('NAPrepHL U16', 1), ('PPHL 16U', 1), ('U18 NCC', 1), ('Norway U20 2', 1), ('QCHL', 1), ('International-Jr', 1), ('NAT1HL 18U', 1), ('THF 16U', 1)]

## H1 (primary 1)

| Class | skaters | unrated | rating rho | N1 rho | N2 rho | round-1 overlap (K) | R^2 log pick |
|---|---|---|---|---|---|---|---|
| 2023 | 197 | 0 | 0.676 | 0.393 | 0.381 | 0.62 (32) | 0.55 |
| 2024 | 201 | 0 | 0.677 | 0.377 | 0.395 | 0.62 (32) | 0.43 |
| 2025 | 200 | 0 | 0.692 | 0.368 | 0.364 | 0.77 (30) | 0.62 |
| 2026 | 191 | 0 | 0.643 | 0.402 | 0.464 | 0.66 (32) | 0.49 |

Mean within-class Spearman 0.672; rating minus N1 +0.287 (95% CI +0.219 to +0.343).

CSS benchmark rho by class: 2023 0.800 (matched 0.92), 2024 0.831 (matched 0.90), 2025 0.787 (matched 0.88), 2026 0.772 (matched 0.91)

Secondary, classes 2020-2022 (out-of-sample): 2020 rating 0.663 / N1 0.338 (carried draft season 2, carried D-1 2, unrated 0), 2021 rating 0.584 / N1 0.347 (carried draft season 26, carried D-1 2, unrated 0), 2022 rating 0.667 / N1 0.442 (carried draft season 0, carried D-1 44, unrated 1)

## H2 (primary 2 = forwards)

F: n 256, events 42, gamma 0.68 (-0.53 to 1.89), one-sided p 0.135: INCONCLUSIVE; AUC gain -0.001; log-loss change -0.0003; draft-season carried 13
D: n 142, events 15, gamma 1.97 (0.50 to 3.44), one-sided p 0.004: PASS; AUC gain +0.009; log-loss change -0.0236; draft-season carried 15