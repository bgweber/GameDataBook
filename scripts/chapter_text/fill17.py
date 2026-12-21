"""Fill Chapter 17's template. Run through build.py from the repo root."""
import json, re, sys, csv
res = json.load(open(sys.argv[1], encoding='utf-8')); tmpl = open(sys.argv[2], encoding='utf-8').read()
try20 = json.load(open(sys.argv[3], encoding='utf-8'))
plan = json.load(open(sys.argv[4], encoding='utf-8')); plantry = json.load(open(sys.argv[5], encoding='utf-8'))
rows = list(csv.DictReader(open('sim/data/level12_plus3.csv', encoding='utf-8')))
r02 = [r for r in rows if float(r['skill']) == 0.2][0]
extra = {
 'level12_win_change_02_base': int(r02['wins_20'])/int(r02['games']),
 'level12_win_change_02_more': int(r02['wins_23'])/int(r02['games']),
 'level12.needed_millions': res['level12']['needed_per_arm_for_true']/1e6,
 'peeking.one_in': round(1/res['peeking']['ever_significant']),
 'rollout.adoption_end': res['rollout']['adoption_by_day'][-1],
 'try_minutes': round((try20['seconds'] + plantry['seconds'])/60),
 'plan.revenue_ratio': plan['sample_size']['revenue']['players_a_group']/plan['sample_size']['attempts']['players_a_group'],
 'plan.reruns': 400,
}
def get(path):
    if path in extra: return extra[path]
    m = re.match(r'plan\.cov\.(\w+)\.(\d+)\.([tb])$', path)
    if m:
        run = [x for x in plan['coverage'][m.group(1)]['runs'] if x['players_a_group'] == int(m.group(2))][0]
        return run['t_coverage' if m.group(3) == 't' else 'bootstrap_coverage']
    if path.startswith('plan.'):
        v = plan
        for p in path.split('.')[1:]: v = v[p]
        return v
    v = res
    for p in path.split('.'): v = v[p]
    return v
def fmt(v, f):
    sign = lambda x, s: ('+' if x > 0 else '-' if x < 0 else '') + s
    if f == 'int': return f"{int(round(v)):,}"
    if f == 'f0': return f"{v:.0f}"
    if f in ('f1','f2'): return f"{v:.{f[1]}f}"
    if f in ('sf1','sf2'): return sign(v, f"{abs(v):.{f[2]}f}") if round(abs(v), int(f[2])) else f"{0:.{f[2]}f}"
    if f in ('af1','af2'): return f"{abs(v):.{f[2]}f}"
    if f in ('pct0','pct1'): 
        d = int(f[3]); return f"{100*v:.{d}f}%"
    if f in ('apct0','apct1'):
        d = int(f[4]); return f"{100*abs(v):.{d}f}%"
    if f == 'usd': return f"${v:.2f}"
    if f == 'susd': return ('-' if v < 0 else '+' if v > 0 else '') + f"${abs(v):.2f}"
    raise ValueError(f)
out = re.sub(r'⟪([^|⟫]+)\|([^⟫]+)⟫', lambda m: fmt(get(m.group(1)), m.group(2)), tmpl)
assert '⟪' not in out
sys.stdout.write(out)
