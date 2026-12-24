# Chapter 27: Predicting LTV

The code behind the walkthrough in chapter 27.

```bash
pip install -r code/ltv/requirements.txt
cd code/ltv
python simdata.py     # 200,000 simulated installs, a year each (~8 min on 2 cores)
python run_all.py     # train, predict, grade; writes out/ltv/results.json
python figures.py     # redraws the chapter's figures in assets/
```

| File | What it does |
|------|--------------|
| `simdata.py` | Gem Garden's simulated installs: 12 paid campaigns and organic over 150 days, each played for a year, with true LTV as the mean of five runs (the studio's and four reruns from day 7). Costs per install are assumptions. `--part 0/1` simulates halves in parallel. |
| `features.py` | One row per install from the first seven days; labels that respect what has been observed by "today"; the pooled cohort revenue curve. |
| `models.py` | BG/NBD and Gamma-Gamma baseline, single-stage LightGBM (Tweedie), two-stage LightGBM (spend probability times a capped, scaled amount), and cohort-curve extrapolation. |
| `run_all.py` | The time-based split, training, scoring, grading against the truth, SHAP values and the campaign ROAS table. |
| `figures.py` | The chapter's figures. |

Every number quoted in the chapter comes from `out/ltv/results.json` with
the default seed (27), through `scripts/chapter_text/fill27.py`.
`python run_all.py --installs 20000` runs a smaller pilot into
`out/ltv/pilot/` (what `try 27` runs).
