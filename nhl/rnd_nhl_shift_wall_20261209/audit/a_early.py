import numpy as np
for f in ['agg_1s_lag0', 'agg_1s', 'agg_1s_lag2']:
    t = np.load(f + '.npz')['tot'].sum(0)
    print('==', f, '(fly starts, drop last5; per-second bins of age 0..14)')
    for g, gn in ((0, 'F'), (1, 'D')):
        for st, sn in ((0, 'fly'), (1, 'face')):
            y = t[g, st, :, 0].sum(0)[:15]
            ex, xf, xa, cf, ca = (y[:, i] for i in range(5))
            print(gn, sn, 'xGsh', np.round(xf / (xf + xa), 2).tolist())
            print(gn, sn, 'xGF60', np.round(xf / ex * 3600, 2).tolist()); print(gn, sn, 'xGA60', np.round(xa / ex * 3600, 2).tolist())
            print(gn, sn, 'expo_h', np.round(ex / 3600).astype(int).tolist())
