"""Fill Chapter 18's template. Run through build.py from the repo root."""
import json,sys,re
D=json.load(open(sys.argv[1], encoding='utf-8')); E=json.load(open(sys.argv[2], encoding='utf-8')); t=open(sys.argv[3], encoding='utf-8').read()
try_min=sys.argv[4] if len(sys.argv)>4 else '3'
HE=json.load(open(sys.argv[5], encoding='utf-8')) if len(sys.argv)>5 else json.load(open(sys.argv[2].replace('evaluation.json','hand_eval.json'), encoding='utf-8'))
band={b['band']:b['mean_moves'] for b in HE['bands']}
pc=lambda x,n=0: f"{100*x:.{n}f}%"
S,H,G=D['selection'],D['hard_vs_easy'],D['grade']
st=E['steps']; sp=E['spread']; lo,hi=str(E['spread_levels']['lo']),str(E['spread_levels']['hi'])
P=E['spread_pair']
# name pair: base levels use their base id; variants get described
def name(k):
    q=P[k]
    return {"base": f"level {q['base']}", "variant": f"a variant of level {q['base']}",
            "island": f"an island built on level {q['base']}"}[q['kind']]
table='\n'.join(f"| {s['step']} | {s['spearman_moves']:.2f} | {s['island_ratio']:.2f} |" for s in st)
wc=E['work_by_colors']
v={
 'levels':f"{E['levels']}", 'variants':f"{E['kinds']['variant']}", 'islands':f"{E['kinds']['island']}",
 'dropped':f"{E['dropped_unfinished']}",
 'moves_lo':f"{E['mean_moves_range'][0]:.0f}", 'moves_hi':f"{E['mean_moves_range'][1]:.0f}",
 'moves_win_spearman':f"{E['mean_moves_vs_win_spearman']:.2f}",
 'pair_a':name(hi), 'pair_b':name(lo), 'pair_a_kind':P[hi]['kind'], 'pair_a_sd':f"{P[hi]['sd_moves']:.0f}", 'pair_b_sd':f"{P[lo]['sd_moves']:.0f}",
 'pair_a_mean':f"{P[hi]['mean_moves']:.1f}", 'pair_b_mean':f"{P[lo]['mean_moves']:.1f}",
 'pair_a_mean_r':f"{round((P[hi]['mean_moves']+P[lo]['mean_moves'])/2)}",
 'pair_a_win':pc(P[hi]['win_at_common']), 'pair_b_win':pc(P[lo]['win_at_common']),
 'pair_hi_win':pc(P[hi]['win_at_common']), 'pair_lo_win':pc(P[lo]['win_at_common']),
 'common':f"{E['common_limit']}", 'spread_n':f"{sp['n']}", 'spread_lo':pc(sp['win_lo']), 'spread_hi':pc(sp['win_hi']),
 'table':table, 's1':f"{st[0]['spearman_moves']:.2f}", 's2':f"{st[1]['spearman_moves']:.2f}", 's4':f"{st[3]['spearman_moves']:.2f}",
 'within_colors':f"{min(x['spearman'] for x in wc.values()):.2f} to {max(x['spearman'] for x in wc.values()):.2f}",
 'hits5':f"{E['mean_hits_by_colors']['5']:.0f}", 'hits4':f"{E['mean_hits_by_colors']['4']:.0f}",
 'swaps_alone':f"{abs(E['single_feature_spearman']['log_swaps']):.2f}",
 'island_ratio':f"{st[-1]['island_ratio']:.1f}", 'other_error':pc(st[-1]['other_ratio']-1),
 'base_spearman':f"{E['base_spearman_win']:.2f}",
 'd_attempts':f"{D['attempts_levels_1_50']:,}",
 'gap_early':f"{100*S['raw_minus_true_win_early']:.0f}", 'gap_late':f"{100*S['raw_minus_true_win_late']:.0f}",
 'reach50':pc(S['reach_level_50']).capitalize(), 'skill50':f"{S['skill_attempting_level_50']:.3f}", 'skill_all':f"{S['skill_all_installs']:.3f}",
 'practice10':f"{S['mean_practice_level_10']:.0f}", 'practice50':f"{S['mean_practice_level_50']:.0f}",
 'exp_gap':f"{100*S['raw_minus_experienced_max_abs']:.1f}",
 'g_raw_s':f"{G['raw_win_rate']['spearman']:.3f}", 'g_raw_e':f"{G['raw_win_rate']['mean_abs_error']:.3f}",
 'g_irt_s':f"{G['irt']['spearman']:.3f}", 'g_irt_e':f"{G['irt']['mean_abs_error']:.3f}",
 'g_irtl_s':f"{G['irt_learning']['spearman']:.3f}", 'g_irtl_e':f"{G['irt_learning']['mean_abs_error']:.3f}",
 'learn_coef':f"{D['learning_coefficient']:.2f}",
 'l12_rank':f"{D['level_12_rank_easiest']}", 'l12_true':pc(D['level_12']['true_win_typical']),
 'tier_hard':pc(D['tier_rank']['hard']), 'tier_super':pc(D['tier_rank']['super_hard']),
 'quit_hard':pc(H['quit_rate_hard'],1), 'quit_easy':pc(H['quit_rate_easy'],1),
 'rev_share':pc(H['revenue_share_hard']), 'level_share':pc(H['level_share_hard']),
 'frust':pc(H['frustration_share_hard']), 'bored':pc(H['boredom_share_easy']),
 'try_minutes':try_min,
 'h_color':f"{HE['weights']['color_beyond_four']:.0f}", 'h_b0':f"{band['(-20, 0]']:.0f}", 'h_b60':f"{band['(60, 80]']:.0f}", 'h_b80':f"{band['(80, 100]']:.0f}",
 'h_island':f"{HE['island_vs_same_score']:.1f}", 'h_spearman':f"{HE['spearman_moves']:.2f}",
}
def sub(m):
    k=m.group(1); return v[k]
out=re.sub(r'⟪([a-z0-9_]+)⟫',sub,t)
assert '⟪' not in out
sys.stdout.write(out)
