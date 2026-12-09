#!/usr/bin/env python3
"""merge.py -- concatenates out/{build,synth,analyze_ot,analyze_F,analyze_D}.txt into out/analyze.txt and
out/results_*.json into out/results.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
with open(os.path.join(OUT, 'analyze.txt'), 'w') as f:
    for t in ('build', 'synth', 'analyze_ot', 'analyze_F', 'analyze_D'):
        f.write(f'##### {t}\n' + open(os.path.join(OUT, t + '.txt')).read() + '\n')
R = {k: json.load(open(os.path.join(OUT, f'results_{k}.json'))) for k in ('F', 'D', 'ot')}
json.dump(R, open(os.path.join(OUT, 'results.json'), 'w'))
print('merged')
