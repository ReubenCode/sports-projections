"""Step-0 validation helper (R&D 2026-12-11). Usage: python3 -I validate_hr.py <html cache dir> 1987 1990 ...
Public list check: Hockey-Reference team-season pages -> coaches in order with GAMES coached only.
Records are summed into a games count and never printed."""
import re, sys, time, os, urllib.request
D = sys.argv[1]
def get(url, path):
    if os.path.exists(path):
        return open(path, encoding='utf-8', errors='replace').read()
    time.sleep(4)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research script)'})
    s = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
    open(path, 'w', encoding='utf-8').write(s)
    return s
for yr in sys.argv[2:]:
    lg = get(f'https://www.hockey-reference.com/leagues/NHL_{yr}.html', f'{D}/l{yr}.html')
    teams = sorted(set(re.findall(rf'href="/teams/([A-Z]{{3}})/{yr}.html"', lg)))
    multi, single = [], 0
    for t in teams:
        s = get(f'https://www.hockey-reference.com/teams/{t}/{yr}.html', f'{D}/{t}{yr}.html')
        m = re.search(r'<strong>Coach(?:es)?:</strong>(.*?)</p>', s, re.S)
        if not m:
            multi.append(f'{t}: coach line not found'); continue
        parts = re.findall(r'>([^<]+)</a>\s*\(([\d\-]+)\)', m.group(1))
        out = [f'{nm} {sum(int(x) for x in rec.split("-"))} g' for nm, rec in parts]
        if len(out) > 1: multi.append(f'{t}: ' + ' -> '.join(out))
        else: single += 1
    print(f'{int(yr)-1}-{yr[2:]}: {len(teams)} teams, single-coach {single}; multi-coach:')
    for x in multi: print('   ', x)
