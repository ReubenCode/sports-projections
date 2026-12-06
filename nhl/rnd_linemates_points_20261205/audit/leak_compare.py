import pandas as pd
Z = '/tmp/audit_scratch/'
base = pd.read_csv(Z + 'audit_test_rows.csv')
for Y in (2023, 2024, 2025):
    c = pd.read_csv(Z + f'audit_test_rows{Y}.csv')
    a, b = base[base.y == Y].set_index('player_id'), c[c.y == Y].set_index('player_id')
    j = a.join(b, rsuffix='_c', how='inner')
    print(Y, 'rows', len(a), len(b), 'max |diff| of projections with all data >= Y scrambled:',
          {k: float((j[k] - j[k + '_c']).abs().max()) for k in ('q_new', 'q_hist', 'M', 'R', 'C', 'L2_0', 'L2', 'L3')})
    print('   (act_points should differ, proves the scramble bit):', float((j.act_points - j.act_points_c).abs().max()))
