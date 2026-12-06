import duckdb, math
import os
S=os.path.join(os.path.expanduser(os.environ.get("DATA_DIR", "~/sql_practice")), "nhl") + "/"
c=duckdb.connect()
c.execute(f"create table s as select *, case when position='D' then 'D' else 'F' end grp from read_csv_auto('{S}nhl_skaters.csv') where season<'2026-27'")
# 1) K from the data: true-talent variance = observed variance - binomial noise (players with 100+ shots in a season)
for g in ("F","D"):
    rows=c.execute(f"select goals, shots, season from s where grp='{g}' and shots>=100").fetchall()
    lg=dict(c.execute(f"select season, sum(goals)*1.0/sum(shots) from s where grp='{g}' group by 1").fetchall())
    d=[(gl/sh - lg[se]) for gl,sh,se in rows]; n=len(d)
    obs=sum(x*x for x in d)/n
    noise=sum(lg[se]*(1-lg[se])/sh for gl,sh,se in rows)/n
    p=sum(lg[se] for _,_,se in rows)/n
    tv=obs-noise
    print(g, "n %d  observed sd %.2f pts  noise sd %.2f  true-talent sd %.2f  -> K = p(1-p)/true var = %.0f shots; avg shots %.0f" % (n, 100*obs**.5, 100*noise**.5, 100*tv**.5, p*(1-p)/tv, sum(r[1] for r in rows)/n))
# 2) Is the right 'average' higher for top-line forwards? sh% by ice-time tier (forwards, 40+ GP)
print(c.execute("""select case when toi_per_gp_min>=18 then '18+ min' when toi_per_gp_min>=15 then '15-18' when toi_per_gp_min>=12 then '12-15' else '<12' end tier,
 count(*) n, round(100.0*sum(goals)/sum(shots),1) sh, round(sum(shots)*1.0/sum(gp),2) spg from s where grp='F' and gp>=40 group by 1 order by 1""").fetchall())
# 3) Out of sample: predict next-season sh% (forwards, 40+ GP, 50+ shots next season) from all prior seasons, era-adjusted,
#    regressed toward (a) league F average or (b) the league average for the player's ice-time tier last season. Try K values.
c.execute("create table lg as select season_start y, grp, sum(goals)*1.0/sum(shots) r from s group by 1,2")
c.execute("""create table tier as select y, t, sum(goals)*1.0/sum(shots) r from (select season_start y, goals, shots,
   case when toi_per_gp_min>=18 then 3 when toi_per_gp_min>=15 then 2 when toi_per_gp_min>=12 then 1 else 0 end t from s where grp='F') group by 1,2""")
data=c.execute("""select n.player_id, n.season_start y, n.goals, n.shots,
   (select sum(p.goals*(ln.r/l.r)) from s p join lg l on l.y=p.season_start and l.grp='F' join lg ln on ln.y=n.season_start and ln.grp='F'
      where p.player_id=n.player_id and p.season_start<n.season_start) gadj,
   (select sum(p.shots) from s p where p.player_id=n.player_id and p.season_start<n.season_start) sh_prev,
   (select case when q.toi_per_gp_min>=18 then 3 when q.toi_per_gp_min>=15 then 2 when q.toi_per_gp_min>=12 then 1 else 0 end from s q where q.player_id=n.player_id and q.season_start=n.season_start-1) t_prev,
   (select r from lg where y=n.season_start and grp='F') lgr
 from s n where n.grp='F' and n.gp>=40 and n.shots>=50 and n.season_start>=2012""").fetchall()
tiers={(y,t):r for y,t,r in c.execute("select y,t,r from tier").fetchall()}
data=[d for d in data if d[5] and d[6] is not None]
print("test seasons:", len(data))
for prior in ("league","tier"):
    for K in (100,200,300,375,500,800):
        se=w=0
        for pid,y,g,sh,gadj,shp,tp,lgr in data:
            pr = lgr if prior=="league" else tiers[(y,tp)]*lgr/ (sum(tiers[(y-1,t)] for t in range(4))/4 and lgr) if False else (tiers.get((y,tp)) or lgr)
            pred=(gadj+K*pr)/(shp+K)
            se+=sh*(g/sh-pred)**2; w+=sh
        print("%-6s K %4d  shot-weighted RMSE %.3f pts" % (prior, K, 100*math.sqrt(se/w)))
