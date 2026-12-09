import numpy as np, sys
t = np.load('agg.npz')['tot']
def coarse(x):  # x[..., 25, 5] -> 7 bins
    e = [0, 3, 6, 9, 12, 15, 18, 25]
    return np.stack([x[..., a:b, :].sum(-2) for a, b in zip(e[:-1], e[1:])], -2)
def tab(sel, label, seasons=slice(0, 10)):
    x = t[seasons].sum(0)  # grp,start,long,last5,bin,5
    print('==', label)
    for g, gn in ((0, 'F'), (1, 'D')):
        y = sel(x[g]); c = coarse(y)
        ex, xf, xa, cf, ca = (c[:, i] for i in range(5))
        print(gn, 'expo_h', np.round(ex / 3600, 0).astype(int).tolist())
        print(gn, 'xGsh ', np.round(xf / (xf + xa), 3).tolist(), ' CFsh', np.round(cf / (cf + ca), 3).tolist())
        print(gn, 'xGA60', np.round(xa / ex * 3600, 3).tolist(), ' xGF60', np.round(xf / ex * 3600, 3).tolist())
# a dims: start(0 fly,1 face), long, last5, bin, 5
tab(lambda a: a[0, :, 0].sum(0), 'fly, all, drop last5 (primary)')
tab(lambda a: a[0].sum((0, 1)), 'fly, all, keep last5 (S2)')
tab(lambda a: a[1, :, 0].sum(0), 'faceoff starts, drop last5')
tab(lambda a: a[0, 1, 0], 'fly, shifts>=90s only, drop last5 (S1)')
tab(lambda a: a[:, :, 0].sum((0, 1)), 'all starts, drop last5')
tab(lambda a: a[0, :, 0].sum(0), 'fly 2026-27 only', slice(9, 10))
tab(lambda a: a[0, :, 0].sum(0), 'fly 2017-26', slice(0, 9))
tab(lambda a: a[0, 0, 0], 'fly, shifts <90s only, drop last5')
