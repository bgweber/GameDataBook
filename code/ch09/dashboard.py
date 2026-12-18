"""Chapter 9: Gem Garden's dashboard, a single HTML page built from the
metrics layer.

It reads what code/ch09/metrics.py wrote to out/ch09/ and the metric
definitions themselves, and writes out/ch09/dashboard.html: headline tiles,
DAU by platform, the user walk, retention curves, ARPDAU and the golden
metric, a table by country, and the definitions every number came from.
The page has no server and no dependencies; open it in a browser. The last
few days are marked provisional, because late events can still change them
(Chapter 8).

The simulator's installs arrive over its first 30 days, and its players
then play out the rest. So the dashboard shows the game as of its last day
of installs, a game in its first month, unless --as-of names another date.

    python code/ch09/dashboard.py lake
    python code/ch09/dashboard.py lake --as-of 2026-02-20
"""
import html
import json
import pathlib
import sys

import duckdb
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import metrics  # noqa: E402

OUT = metrics.OUT
BLUE, ORANGE, AQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#1f1f1f", "#6b6b6b", "#e6e6e6"
PLATFORM_COLORS = {"android": AQUA, "ios": BLUE, "all": INK}


def fmt(v, unit):
    if unit == "USD":
        return f"${v:,.3f}" if abs(v) < 1 else f"${v:,.2f}"
    if unit == "share":
        return f"{v:.2%}"
    if unit in ("players", "installs"):
        return f"{v:,.0f}"
    return f"{v:,.1f}"


def line_chart(series, x, title, y_fmt=lambda v: f"{v:,.0f}", provisional_from=None,
               w=560, h=230, y0=True, x_fmt=None, legend=True, y_max=None):
    """An inline SVG line chart. series: list of (label, color, values)."""
    pad_l, pad_r, pad_t, pad_b = 56, 12, 14, 28
    vals = [v for _, _, vs in series for v in vs if v == v]
    lo = 0 if y0 else min(vals)
    hi = y_max if y_max is not None else (max(vals) * 1.08 if vals else 1)
    n = len(x)
    px = lambda i: pad_l + (w - pad_l - pad_r) * i / max(n - 1, 1)
    py = lambda v: pad_t + (h - pad_t - pad_b) * (1 - (v - lo) / (hi - lo or 1))
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}">']
    if provisional_from is not None and provisional_from < n:
        x0 = px(provisional_from) - (px(1) - px(0)) / 2
        out.append(f'<rect x="{x0:.1f}" y="{pad_t}" width="{w - pad_r - x0:.1f}" '
                   f'height="{h - pad_t - pad_b}" fill="#f4f4f4"/>')
        out.append(f'<text x="{w - pad_r - 4}" y="{pad_t + 12}" text-anchor="end" '
                   f'class="note">provisional</text>')
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{py(v):.1f}" y2="{py(v):.1f}" '
                   f'stroke="{GRID}"/>')
        out.append(f'<text x="{pad_l - 6}" y="{py(v) + 4:.1f}" text-anchor="end" class="tick">'
                   f'{html.escape(y_fmt(v))}</text>')
    step = max(1, n // 6)
    for i in range(0, n, step):
        label = x_fmt(x[i]) if x_fmt else str(x[i])
        out.append(f'<text x="{px(i):.1f}" y="{h - 8}" text-anchor="middle" class="tick">'
                   f'{html.escape(label)}</text>')
    for label, color, vs in series:
        pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(vs) if v == v)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2"/>')
    out.append("</svg>")
    leg = ""
    if legend:
        leg = '<div class="legend">' + "".join(
            f'<span><i style="background:{c}"></i>{html.escape(l)}</span>' for l, c, _ in series) + "</div>"
    return f'<div class="panel"><h3>{html.escape(title)}</h3>{"".join(out)}{leg}</div>'


def walk_chart(walk, title, w=560, h=230):
    """Stacked bars for the last two weeks: new, reactivated, and returning
    players above zero, and lapsed players below."""
    pad_l, pad_r, pad_t, pad_b = 56, 12, 14, 28
    n = len(walk)
    top = (walk.new + walk.reactivated + walk.returning).max() * 1.05
    bot = walk.lapsed.max() * 1.15
    px = lambda i: pad_l + (w - pad_l - pad_r) * (i + 0.5) / n
    bw = (w - pad_l - pad_r) / n * 0.7
    py = lambda v: pad_t + (h - pad_t - pad_b) * (top - v) / (top + bot)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}">']
    for v in (-bot / 1.15, 0, top / 2, top / 1.05):
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{GRID}"/>')
        out.append(f'<text x="{pad_l - 6}" y="{py(v) + 4:.1f}" text-anchor="end" class="tick">{v:,.0f}</text>')
    parts = [("returning", INK2), ("reactivated", BLUE), ("new", AQUA)]
    for i, r in enumerate(walk.itertuples()):
        base = 0
        for col, color in parts:
            v = getattr(r, col)
            out.append(f'<rect x="{px(i) - bw / 2:.1f}" y="{py(base + v):.1f}" width="{bw:.1f}" '
                       f'height="{py(base) - py(base + v):.1f}" fill="{color}"/>')
            base += v
        out.append(f'<rect x="{px(i) - bw / 2:.1f}" y="{py(0):.1f}" width="{bw:.1f}" '
                   f'height="{py(-r.lapsed) - py(0):.1f}" fill="{ORANGE}"/>')
        if i % 2 == 0:
            out.append(f'<text x="{px(i):.1f}" y="{h - 8}" text-anchor="middle" class="tick">'
                       f'{r.event_date:%b %-d}</text>')
    out.append("</svg>")
    leg = '<div class="legend">' + "".join(
        f'<span><i style="background:{c}"></i>{l}</span>'
        for l, c in [("returning", INK2), ("reactivated", BLUE), ("new", AQUA), ("lapsed", ORANGE)]) + "</div>"
    return f'<div class="panel"><h3>{html.escape(title)}</h3>{"".join(out)}{leg}</div>'


def tile(label, value, note, flag=""):
    return (f'<div class="tile"><div class="label">{html.escape(label)}</div>'
            f'<div class="value">{html.escape(value)}</div>'
            f'<div class="note">{html.escape(note)}{flag}</div></div>')


def change(now, before):
    if not before:
        return ""
    d = now / before - 1
    return f"{'+' if d >= 0 else ''}{d:.1%} on a week before"


def build(lake: pathlib.Path, as_of: str | None = None) -> pathlib.Path:
    res = json.loads((OUT / "metrics.json").read_text())
    defs = res["definitions"]
    daily = pd.read_parquet(OUT / "daily.parquet")
    walk = pd.read_parquet(OUT / "walk.parquet")
    ret = pd.read_parquet(OUT / "retention.parquet")
    as_of = pd.Timestamp(as_of) if as_of else pd.Timestamp(ret.install_date.max())
    daily = daily[daily.event_date <= as_of].copy()
    daily["provisional"] = daily.event_date > as_of - pd.Timedelta(days=res["provisional_days"])
    walk = walk[walk.event_date <= as_of]
    ret = ret[pd.to_datetime(ret.install_date) + pd.to_timedelta(ret.day_n, unit="D") <= as_of]
    # Retention by day N, pooled over every cohort old enough to have it.
    curve = (ret.groupby(["platform", "day_n"])[["active", "installs"]].sum()
             .assign(retention=lambda d: d.active / d.installs).reset_index())

    alld = daily[daily.platform == "all"].sort_values("event_date").reset_index(drop=True)
    final = alld[~alld.provisional]
    latest = final.iloc[-1]
    week = final[final.event_date == latest.event_date - pd.Timedelta(days=7)]
    wk = week.iloc[0] if len(week) else None
    prov_from = int((~alld.provisional).sum())
    dates = list(alld.event_date)
    x_fmt = lambda d: f"{d:%b %-d}"

    # D1 retention of the latest cohort that has a day 1.
    d1 = ret[ret.day_n == 1].groupby("install_date")[["active", "installs"]].sum()
    d1.index = pd.to_datetime(d1.index)
    d1 = d1[d1.index <= latest.event_date - pd.Timedelta(days=1)]
    d1_now = d1.active.iloc[-1] / d1.installs.iloc[-1]
    d1_wk = d1.active.iloc[-8] / d1.installs.iloc[-8] if len(d1) >= 8 else None

    tiles = [
        tile("DAU", fmt(latest.dau, "players"), change(latest.dau, wk.dau if wk is not None else None)),
        tile("New installs", fmt(latest.new_installs, "installs"),
             change(latest.new_installs, wk.new_installs if wk is not None else None)),
        tile("D1 retention", f"{d1_now:.1%}", f"installs of {d1.index[-1]:%b %-d}"),
        tile("ARPDAU (net)", fmt(latest.arpdau, "USD"), change(latest.arpdau, wk.arpdau if wk is not None else None)),
        tile("Payer conversion", fmt(latest.conversion, "share"), f"ARPPU {fmt(latest.arppu, 'USD')}"),
        tile("Golden metric", f"{latest.attempts_per_dau:.1f}", "level attempts per DAU"),
    ]

    plat = daily[daily.platform != "all"]
    dau_series = [(p, PLATFORM_COLORS[p], list(plat[plat.platform == p].sort_values("event_date").dau))
                  for p in ("android", "ios")]
    panels = [
        line_chart(dau_series, dates, "DAU by platform", provisional_from=prov_from, x_fmt=x_fmt),
        walk_chart(walk[walk.event_date <= latest.event_date].tail(14),
                   "User walk, last 14 final days"),
        line_chart([(p, PLATFORM_COLORS[p], list(curve[curve.platform == p].sort_values("day_n").retention))
                    for p in ("android", "ios")], list(range(int(curve.day_n.max()) + 1)),
                   "Day-N retention, all cohorts", y_fmt=lambda v: f"{v:.0%}",
                   x_fmt=lambda d: f"D{d}", y_max=1.0),
        line_chart([("ARPDAU (net)", ORANGE, list(alld.arpdau))], dates, "ARPDAU, net of store fees",
                   y_fmt=lambda v: f"${v:.3f}", provisional_from=prov_from, x_fmt=x_fmt, legend=False),
        line_chart([("attempts per DAU", BLUE, list(alld.attempts_per_dau))], dates,
                   "Golden metric: level attempts per DAU", y_fmt=lambda v: f"{v:.1f}",
                   provisional_from=prov_from, x_fmt=x_fmt, legend=False),
    ]

    # A table by country for the latest final day, from the same
    # definitions, grouped by country.
    con = metrics.connect()
    con.execute(f"CREATE VIEW player_days AS SELECT * FROM '{lake.resolve() / 'gold' / 'player_days.parquet'}'")
    q = metrics.metric_query(["dau", "arpdau", "conversion", "attempts_per_dau"], by="country")
    by_c = con.execute(f"SELECT * FROM ({q}) WHERE event_date = DATE '{latest.event_date:%Y-%m-%d}' "
                       "ORDER BY dau DESC LIMIT 8").df()
    rows = "".join(f"<tr><td>{html.escape(r.country)}</td><td>{r.dau:,.0f}</td><td>${r.arpdau:.3f}</td>"
                   f"<td>{r.conversion:.2%}</td><td>{r.attempts_per_dau:.1f}</td></tr>"
                   for r in by_c.itertuples())
    table = ('<div class="panel"><h3>Top countries, ' + f"{latest.event_date:%b %-d}" + '</h3>'
             '<table><thead><tr><th>Country</th><th>DAU</th><th>ARPDAU</th><th>Conversion</th>'
             f'<th>Attempts per DAU</th></tr></thead><tbody>{rows}</tbody></table></div>')
    panels.append(table)

    defs_rows = "".join(f"<tr><td>{html.escape(d['label'])}</td><td>{html.escape(d['doc'])}</td></tr>"
                        for d in defs.values())

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gem Garden dashboard</title>
<style>
body{{margin:0;background:#f5f5f3;color:{INK};font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
header{{padding:16px 22px 6px;display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}}
h1{{font-size:20px;margin:0}} header span{{color:{INK2}}}
main{{padding:8px 22px 28px}}
.tiles{{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin-bottom:12px}}
.tile,.panel{{background:#fff;border:1px solid #e2e2e2;border-radius:10px;padding:14px 16px}}
.label,h3{{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:{INK2};margin:0 0 6px;font-weight:600}}
.value{{font-size:28px;font-weight:700}} .note{{color:{INK2};font-size:12.5px}}
.grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}
svg{{width:100%;height:auto;display:block}} .tick{{font-size:11px;fill:{INK2}}} svg .note{{font-size:11px;fill:{INK2}}}
.legend{{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:{INK2};margin-top:4px}}
.legend i{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{text-align:right;padding:4px 6px;border-bottom:1px solid #eee}}
th:first-child,td:first-child{{text-align:left}} .defs td{{text-align:left}}
@media(max-width:900px){{.tiles{{grid-template-columns:repeat(2,1fr)}}.grid{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>Gem Garden</h1><span>As of {as_of:%b %-d, %Y} (UTC): final through {latest.event_date:%b %-d}, and the last {res['provisional_days']} days provisional. Simulated players.</span></header>
<main>
<section class="tiles">{''.join(tiles)}</section>
<section class="grid">{''.join(panels)}</section>
<section class="panel" style="margin-top:12px"><h3>Definitions (code/ch09/metrics.py)</h3>
<table class="defs"><tbody>{defs_rows}</tbody></table></section>
</main></body></html>"""
    path = OUT / "dashboard.html"
    path.write_text(page)
    return path


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("lake", nargs="?", default="lake")
    ap.add_argument("--as-of", default=None, help="the dashboard's date (default: the last day of installs)")
    a = ap.parse_args(argv)
    lake = pathlib.Path(a.lake)
    p = build(lake, a.as_of)
    print(f"Wrote {p}. Open it in a browser.")


if __name__ == "__main__":
    main(sys.argv[1:])
