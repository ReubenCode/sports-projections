import gzip, json, os, glob, collections
M = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
def secs(t): m, s = t.split(':'); return int(m) * 60 + int(s)
c = collections.Counter(); ages = collections.Counter()
files = sorted(glob.glob(M + '/nhl/cache_shiftcharts/20232024/*.json.gz'))[::6]
for f in files:
    gid = os.path.basename(f).split('.')[0]
    if gid[4:6] != '02': continue
    pp = M + f'/nhl/rnd_shots_goalies_st_20261119/cache_pbp/20232024/{gid}.json.gz'
    if not os.path.exists(pp): continue
    d = json.loads(gzip.open(pp).read().decode()); sh = json.loads(gzip.open(f).read().decode())
    fo = collections.defaultdict(set); stp = collections.defaultdict(set)
    for p in d['plays']:
        per = p['periodDescriptor']['number']
        if not p.get('timeInPeriod'): continue
        t = secs(p['timeInPeriod'])
        if p['typeDescKey'] == 'faceoff': fo[per].add(t)
        if p['typeDescKey'] in ('stoppage', 'penalty', 'period-end', 'goal'): stp[per].add(t)
    rows = [r for r in sh if r.get('typeCode') == 517 and r.get('period') and r['period'] <= 3 and r.get('startTime') and r.get('endTime')]
    by = collections.defaultdict(list)
    for r in rows: by[(r['playerId'], r['period'])].append((secs(r['startTime']), secs(r['endTime'])))
    for (p, per), L in by.items():
        L.sort(); M_ = []
        for a, b in L:
            if M_ and a <= M_[-1][1]: M_[-1][1] = max(M_[-1][1], b); c['merged'] += 1
            else: M_.append([a, b])
        c['rows'] += len(L); c['shifts'] += len(M_)
        for a, b in M_:
            if b <= a: c['zero'] += 1; continue
            isfo = a == 0 or a in fo[per]
            c['face' if isfo else 'fly'] += 1
            if not isfo:
                if any(abs(a - x) <= 2 for x in fo[per]): c['fly_near_faceoff_le2s'] += 1
                if a in stp[per]: c['fly_start_at_stoppage_time'] += 1
            ages['len>=90'] += (b - a >= 90); ages['n'] += 1
            if b - a >= 150: c['len>=150'] += 1
print(dict(c), dict(ages))
