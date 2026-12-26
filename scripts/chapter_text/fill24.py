"""Fill Chapter 24's template from out/ch24/economy.json.

    python scripts/chapter_text/fill24.py out/ch24/economy.json scripts/chapter_text/ch24_body.md [try_minutes] [try_installs]
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
from gemsim.play import COIN_PACKS, FIRST_WIN_COINS, LIFE_SECONDS, MAX_LIVES, REFILL_COINS, STARTING_COINS  # noqa: E402

R = json.load(open(sys.argv[1], encoding="utf-8"))
t = open(sys.argv[2], encoding="utf-8").read()
try_min = sys.argv[3] if len(sys.argv) > 3 else "5"
try_installs = sys.argv[4] if len(sys.argv) > 4 else "20,000"


def pc(x, n=0):
    return f"{100 * x:.{n}f}%"


def pts(x, n=1):
    v = 100 * x
    return f"{v:+.{n}f}" if round(abs(v), n) > 0 else f"{0:.{n}f}"


def usd(x, n=2):
    return f"-${-x:.{n}f}" if x < 0 else f"${x:.{n}f}"


def dusd(x, n=2):
    return f"-${-x:.{n}f}" if x < -0.5 * 10 ** -n else (f"+${x:.{n}f}" if x > 0.5 * 10 ** -n else f"${0:.{n}f}")


def num(x):
    return f"{x:,.0f}"


def table(label, cap, head, align, rows):
    """A small table: markdown for the web edition and EPUB, a floating LaTeX
    table for print, where a longtable beside the chapter's figures can
    overflow the page (as in Chapters 22 and 27)."""
    md = ["::: {.content-visible unless-format=\"pdf\"}", "", "| " + " | ".join(head) + " |",
          "|" + "|".join(":--" if a == "l" else "--:" for a in align) + "|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    md += ["", f": {cap} {{#{label}}}", "", ":::", ""]

    def tex(s):
        return s.replace("$", "\\$").replace("%", "\\%").replace("&", "\\&")
    md += ["```{=latex}", "\\begin{table}", "\\centering", f"\\caption{{{tex(cap)}}}\\label{{{label}}}",
           "\\begin{tabular}{@{}" + "".join(align) + "@{}}", "\\toprule",
           " & ".join(tex(h) for h in head) + " \\\\", "\\midrule"]
    md += [" & ".join(tex(c) for c in r) + " \\\\" for r in rows]
    md += ["\\bottomrule", "\\end{tabular}", "\\end{table}", "```"]
    return "\n".join(md)


n = R["installs"]
A = R["assumptions"]
base, built, srv = R["server"], R["as_built"], R["server_change"]
v = {"installs": f"{n:,}", "install_days": "30", "days": str(R["days"]), "horizon": str(R["horizon"]),
     "try_minutes": try_min, "try_installs": try_installs, "refill": f"{REFILL_COINS:,}",
     "fw_normal": str(FIRST_WIN_COINS["normal"]),
     "wins_per_refill": str(round(REFILL_COINS / FIRST_WIN_COINS["normal"]))}

# The economy as built.
packs = ", ".join(f"{c:,} for ${usd_:.2f}" for _, usd_, c in COIN_PACKS)
v["tbl_economy"] = table(
    "tbl-economy-gem-garden",
    "Gem Garden's economy as built, with the web game's placeholder prices, which the simulator uses too.",
    ["Part", "Kind", "Amount"], ["l", "l", "l"],
    [["Starting coins", "Faucet", f"{STARTING_COINS} coins"],
     ["First win of a level", "Faucet",
      f"{FIRST_WIN_COINS['normal']}, {FIRST_WIN_COINS['hard']}, or {FIRST_WIN_COINS['super_hard']} coins by tier"],
     ["Coin packs", "Converter", packs],
     ["Lives", "Timer", f"{MAX_LIVES} at most, one back every {LIFE_SECONDS // 60} minutes"],
     ["Refill of lives", "Sink", f"{REFILL_COINS} coins"],
     ["Three hammers", "Sink", "600 coins (not bought by the simulated players)"]])

# Lives on the server's clock.
v["srv_rev"] = dusd(srv["revenue_30"], 3)
v["srv_rev_se"] = f"${srv['revenue_30_se']:.3f}"
v["srv_w5"] = pts(srv["week5"])
small = abs(srv["revenue_30"]) < 2 * srv["revenue_30_se"] and abs(srv["week5"]) < 2 * srv["week5_se"]
v["srv_sentence"] = ("Neither change is larger than the noise, so the shortcut had little effect on the earlier "
                     "chapters." if small else
                     "That's more than the noise, so earlier chapters' revenue numbers carry the shortcut.")

# Coins over time.
F, S = R["faucets"], R["sinks"]
v["faucet_wins"] = num(F.get("level_reward", 0) / n)
v["faucet_buy"] = num(F.get("purchase", 0) / n)
v["sink_refill"] = num(S.get("lives_refill", 0) / n)
C = R["coins"]
v["bal1_median"] = num(C["1"]["median"])
v["bal28_median"] = num(C["28"]["median"])
v["bal28_refills"] = str(int(C["28"]["median"] // REFILL_COINS))
v["np_dry"] = pc(R["hoard"]["nonpayer_dry"], 1)
v["offer_bal28_median"] = num(R["offer"]["flows"]["coins"]["28"]["median"])

# Grinding.
G = R["grind"]
v["grind_list"] = ", ".join(str(g["coins"]) for g in G[:-1]) + f", and {G[-1]['coins']}"
def grind_list(vals):
    return ", ".join(vals[:-1]) + f", and {vals[-1]}"


coins_txt = grind_list([str(g["coins"]) for g in G])
rev = [g["change"]["revenue_30"] for g in G]
rse = [g["change"]["revenue_30_se"] for g in G]
rev_moved = any(abs(d) > 2 * e for d, e in zip(rev, rse))
if rev_moved:
    v["grind_sentence"] = (f"Paying for replays changed 30-day revenue by {grind_list([dusd(d, 3) for d in rev])} "
                           f"a player at {coins_txt} coins a win, out of {usd(base['revenue_30'])}.")
else:
    v["grind_sentence"] = (f"Paying for replays didn't move 30-day revenue. "
                           + (f"The change was {dusd(rev[0], 3)} a player at each of the three payouts, "
                              if len({dusd(d, 3) for d in rev}) == 1 else
                              f"The changes were {grind_list([dusd(d, 3) for d in rev])} a player at {coins_txt} "
                              "coins a win, all ")
                           + f"within two standard errors (about ${max(rse):.3f}).")
shares = [g["replays"]["share_of_plays"] for g in G]
falling = all(a > b for a, b in zip(shares, shares[1:]))
v["grind_share_sentence"] = (f"Replays took {pc(shares[0], 1)} of all level attempts at {G[0]['coins']} coins a win"
                             + (", and less at higher payouts, because each replay paid enough to end the grind "
                                "sooner." if falling else "."))
top = [g["change"]["revenue_30_top_spend"] for g in G]
if all(t < 0 for t in top):
    v["grind_top_sentence"] = (
        f"Among the tenth of players most willing to pay, 30-day revenue changed by "
        f"{grind_list([dusd(t, 2) for t in top])} a player, out of {usd(base['revenue_30_top_spend'])}. This is "
        "similar to what happened with *Destiny*, since an easy grind gives players a reason not to pay.")
else:
    v["grind_top_sentence"] = (
        f"Even among the tenth of players most willing to pay, 30-day revenue changed by "
        f"{grind_list([dusd(t, 2) for t in top])} a player at the three payouts, out of "
        f"{usd(base['revenue_30_top_spend'])}, with no consistent direction. A replay paid at most "
        f"{G[-1]['coins']} coins against a {REFILL_COINS}-coin refill, so grinding seldom kept a player away "
        "from the store. A game whose players buy to skip a grind, as *Ascend*'s were "
        "meant to, would need to add that choice to its player model before testing this in a simulator.")
w5 = [g["change"]["week5"] for g in G]
c0 = G[0]["change"]
v["grind_w5_sentence"] = (f"Retention changed more than revenue did. Week-5 retention changed by "
                          f"{grind_list([pts(w) for w in w5])} points at {coins_txt} coins a win. At "
                          f"{G[0]['coins']} coins, quits from frustration changed by {pts(c0['quit_frustration'])} "
                          f"points and quits from boredom by {pts(c0['quit_boredom'])}.")
v["grind_win"] = pc(G[0]["replays"]["win"])
v["grind_conclusion"] = ("Paying coins for grinding took revenue from the players most willing to pay."
                         if all(t < 0 for t in top) else
                         "Paying coins for grinding didn't change revenue here, and it cost retention, "
                         "because the players who needed coins lost many of their replays.")

# One currency or two.
P = {(p["regen"], p["refill_coins"]): p for p in R["prices"]}
prices = sorted({p["refill_coins"] for p in R["prices"]})
v["price_list"] = ", ".join(f"{c:,}" for c in prices[:-1]) + f", and {prices[-1]:,}"
v["price_lo"], v["price_hi"] = f"{prices[0]:,}", f"{prices[-1]:,}"
sep, one = P[("always", REFILL_COINS)], P[("none", REFILL_COINS)]
v["sep_rev_500"] = usd(sep["revenue_30"])
v["sep_w5_500"], v["one_w5_500"] = pc(sep["week5"], 1), pc(one["week5"], 1)
v["one_vs_two_rev"] = f"{one['revenue_30'] / sep['revenue_30']:.1f}"
v["sep_early"], v["one_early"] = pc(sep["early_quit"]), pc(one["early_quit"])
span = lambda mode: max(P[(mode, c)]["week5"] for c in prices) - min(P[(mode, c)]["week5"] for c in prices)
v["sep_w5_span"] = f"{100 * span('always'):.1f}"
v["one_w5_span"] = f"{100 * span('none'):.1f}"

# The out-of-moves offer.
O = R["offer"]
E = O["extra_moves"]
v["em_moves"], v["em_coins"] = str(A["extra_moves"]["moves"]), str(A["extra_moves"]["coins"])
v["em_take"], v["em_won"] = pc(E["take_rate"]), pc(E["won"])
names = {0.0: "Under half", 0.5: "Half to three quarters", 0.75: "Three quarters to 90%", 0.9: "90% or more"}
rows = [[names[round(float(k.strip("[(").split(",")[0]), 2)], f"{b['taken']:,}", pc(b["won"])]
        for k, b in E["by_close"].items()]
v["tbl_offer"] = table(
    "tbl-economy-offer",
    f"Out-of-moves offers taken over players' first {R['horizon']} days, by how much of the level's goals the "
    "player had finished when the moves ran out, and how often the extra moves won. Simulated data, "
    f"{n:,} installs.",
    ["Goals finished", "Offers taken", "Won with the extra moves"], ["l", "r", "r"], rows)
v["base_rev"], v["offer_rev"] = usd(base["revenue_30"]), usd(O["revenue_30"])
v["base_payers"], v["offer_payers"] = pc(base["payers_30"], 1), pc(O["payers_30"], 1)
oc = O["change"]
w = oc["week5"]
if abs(w) < 2 * oc["week5_se"]:
    v["offer_w5_sentence"] = f"Week-5 retention moved by {pts(w)} points, within the noise."
else:
    v["offer_w5_sentence"] = (
        f"Week-5 retention changed by {pts(w)} points. Boredom quits changed by {pts(oc['quit_boredom'])} points "
        f"and frustration quits by {pts(oc['quit_frustration'])}, because a level won on the first try with bought "
        "moves counts as an easy win in the simulator's boredom model.")
sens = {s["pack_shift"]: s for s in R["offer_sensitivity"]}
lo, hi = sorted(sens)
v["sens_lo_rev"], v["sens_hi_rev"] = usd(sens[lo]["revenue_30"]), usd(sens[hi]["revenue_30"])

X = {(e["offer"], e["offset"]): e for e in R["experiment"]}
hardest = min(e["offset"] for e in R["experiment"])
w_h, w_0, wo_h = X[("with", hardest)], X[("with", 0)], X[("without", hardest)]
more = all(X[("with", d)]["revenue_30"] > X[("without", d)]["revenue_30"] for d in {e["offset"] for e in R["experiment"]})
v["exp_sentence"] = (f"the group with {abs(hardest)} fewer moves earned {usd(w_h['revenue_30'])} a player, against "
                     f"{usd(w_0['revenue_30'])} at the designed limits and {usd(wo_h['revenue_30'])} at the same "
                     "limits without the offer."
                     + (" Every group earned more with the offer than without it." if more else ""))
dw = w_h["week5"] - wo_h["week5"]
v["exp_w5_sentence"] = (f"Week-5 retention in that hardest group was {pc(w_h['week5'], 1)} with the offer and "
                        f"{pc(wo_h['week5'], 1)} without it"
                        + (", because bought moves turned some losses into wins." if dw > 2 * w_h["week5_se"]
                           else ", within the noise."))

# Rewarded ads.
D = R["ad"]
dc = D["change"]
v["ad_watch"], v["ad_cap"] = f"{A['ad']['watch']:g}", str(A["ad"]["cap"])
v["ad_usd"] = f"${A['ad']['usd']:.2f}"
v["ad_views"] = f"{D['ads_30']:.2f}"
v["ad_rev"] = f"${D['ad_revenue_30']:.4f}"
iap = dc["revenue_30"]
total = iap + D["ad_revenue_30"]
v["ad_lead"] = ("The ad cost more than it earned." if total < 0 else "The ad earned more than it cost in purchases.")
v["ad_iap_sentence"] = (f"Purchase revenue fell by {usd(-iap, 3)} a player, because a player who watched an ad "
                        "for a life didn't need to buy a refill." if iap < 0 else
                        f"Purchase revenue changed by {dusd(iap, 3)} a player.")
v["ad_top"] = dusd(dc["revenue_30_top_spend"], 2)
if iap < 0 and D["ads_30"] > 0:
    be = -iap / D["ads_30"] * 1000
    v["ad_breakeven_sentence"] = (f"A thousand views would need to be worth about ${be:.0f} for the ad to break "
                                  "even.")
else:
    v["ad_breakeven_sentence"] = ""

out = re.sub(r"⟪([a-z0-9_]+)⟫", lambda m: v[m.group(1)], t)
assert "⟪" not in out, re.findall(r"⟪[^⟫]+⟫", out)
out = re.sub(r"\n{3,}", "\n\n", out)
sys.stdout.write(out)
