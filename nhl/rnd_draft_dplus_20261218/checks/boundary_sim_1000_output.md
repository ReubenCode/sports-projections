# Study A: 1,000-draw boundary simulation for review M1 (dev classes 2005-2013 only; checks/boundary_sim_1000.py)

1000 simulated 6-class tests per row, inner class-cluster bootstrap 200, rng seed 20262218. PASS share with its standard error sqrt(p(1-p)/N). Option b = binding rule now (A + guard, FAIL first); option a = b + t-interval lower end > 0. FAIL share is the same under both options. At the boundary the PASS share is the false-pass rate.

| Pos | scenario | true AUC gain | PASS option b (SE) | PASS option a (SE) | FAIL | class-cluster 95% CI covers truth | t-interval covers truth |
|---|---|---|---|---|---|---|---|
| F | boundary (true gain ~0) | -0.0007 | 0.049 (0.007) | 0.027 (0.005) | 0.259 | 0.846 | 0.946 |
| F | y ~ M1 | +0.0318 | 0.728 (0.014) | 0.554 (0.016) | 0.000 | 0.856 | 0.957 |
| F | real dev resampled | +0.0410 | 0.985 (0.004) | 0.985 (0.004) | 0.000 | 0.874 | 0.930 |
| D | boundary (true gain ~0) | -0.0002 | 0.058 (0.007) | 0.026 (0.005) | 0.191 | 0.869 | 0.963 |
| D | y ~ M1 | +0.0226 | 0.383 (0.015) | 0.208 (0.013) | 0.010 | 0.840 | 0.951 |
| D | real dev resampled | +0.0307 | 0.478 (0.016) | 0.478 (0.016) | 0.001 | 0.780 | 0.932 |

F: expected AUC gain by lam: 0.30 -0.0073, 0.35 -0.0057, 0.40 -0.0007, 0.45 +0.0018, 0.50 +0.0044, 0.55 +0.0083, 0.60 +0.0113; boundary lam = 0.40.
D: expected AUC gain by lam: 0.30 -0.0060, 0.35 -0.0026, 0.40 -0.0019, 0.45 -0.0002, 0.50 +0.0021, 0.55 +0.0044, 0.60 +0.0073; boundary lam = 0.45.

