#!/usr/bin/env python3
"""merge.py -- merge the F and D runs of analyze.py into out/results.json + out/analyze.txt and print the headline."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
F = json.load(open('out/results_F.json'))
D = json.load(open('out/results_D.json'))
R = {'F': F, 'D': D}
json.dump(R, open('out/results.json', 'w'))
open('out/analyze.txt', 'w').write('##### FORWARDS (analyze.py --pos F)\n' + open('out/analyze_F.txt').read()
                                   + '\n\n##### DEFENCEMEN (analyze.py --pos D)\n' + open('out/analyze_D.txt').read())
r3 = lambda xs: [round(x, 3) for x in xs]
for p, R_ in (('F', F), ('D', D)):
    for v in ['main', 'S1_long', 'S2_tail', 'S3_psonly', 'FO']:
        r = R_['variants'][f'{p}_{v}']['res']
        print(p, v, 'xGsh', r3(r['xG_share']['point']), 'wall', r['xG_share'].get('wall'), '| xGA60', r3(r['xGA60']['point']), 'wall', r['xGA60'].get('wall'))
    m = R_['variants'][f'{p}_main']['res']['xG_share']
    print(p, 'main share diff lo', r3(m['diff_lo']), 'hi', r3(m['diff_hi']))
    print(p, 'exposure h', [round(x / 60) for x in R_['variants'][f'{p}_main']['exposure_min']])
    for k, v in R_['period_strata'].items():
        print(k, r3(v['xG_share']['point']), v['xG_share'].get('wall'), v['xGA60'].get('wall'), r3(v['xGA60']['point']))
    for k, v in R_['cum_strata'].items():
        if v is None:
            print(k, 'not fitted')
            continue
        print(k, r3(v['xG_share']['point']), v['xG_share'].get('wall'), r3(v['xGA60']['point']))
    s = R_['s2026'][p]
    print('2026', r3(s['res']['xG_share']['point']), s['res']['xG_share'].get('wall'), s['res']['xGA60'].get('wall'), [round(x) for x in s['exposure_min']])
    print(s['cmp']['xG_share']['ref_inside_ci'], s['cmp']['xGA60']['ref_inside_ci'])
    print(R_['individual'])
