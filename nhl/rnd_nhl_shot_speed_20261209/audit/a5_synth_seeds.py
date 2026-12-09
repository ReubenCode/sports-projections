"""Audit step 5: is the re-sized synthetic generator's pass seed-luck? Run the study's synth_data (resized) over 12 seeds at two sizes
(1300 players = what the study used, 1000 players = closer to the real 982) and report the planted-effect recovery (point estimates only).
Uses the study's generator on purpose (this checks the study's synthetic claim, not the headline numbers)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analyze as A
lines = []
for npl in (1300, 1000):
    sa, sc, d2 = [], [], []
    for sd in range(12):
        d = A.synth_data(np.random.default_rng(500 + sd), 0.5, n_players=npl)
        r = A.test_a(d, speeds=['top_mph'], models='AC', n_boot=2, seed=1, quiet=True)
        sa.append(r['top_mph|A']['slope']); sc.append(r['top_mph|C']['slope'])
    lines.append(f'n_players {npl}: rows~{len(d)}  slope A mean {np.mean(sa):+.3f} sd {np.std(sa):.3f} (min {min(sa):+.3f}, max {max(sa):+.3f}); C mean {np.mean(sc):+.3f} sd {np.std(sc):.3f} (min {min(sc):+.3f}, max {max(sc):+.3f}); share within 0.15 of 0.5 (A and C): '
                 f'{np.mean([(abs(a - .5) <= .15) and (abs(c - .5) <= .15) for a, c in zip(sa, sc)]):.2f}')
print('\n'.join(lines)); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'a5_results.txt'), 'w').write('\n'.join(lines))
