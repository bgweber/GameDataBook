# Chapter 27: Predicting LTV

The code behind the walkthrough in chapter 27.

```bash
pip install -r code/ltv/requirements.txt
cd code/ltv
python run_all.py     # train, predict, grade; writes out/ltv/results.json
python figures.py     # redraws the chapter's figures in assets/
```

| File | What it does |
|------|--------------|
| `standin.py` | Stand-in data with the same shape as the simulator's tables, including each device's true expected LTV. Replace `generate()` with a read of the simulator's gold tables once they exist. |
| `features.py` | One row per install from the first seven days; labels that respect what has been observed by "today"; the pooled cohort revenue curve. |
| `models.py` | BG/NBD and Gamma-Gamma baseline, single-stage LightGBM (Tweedie), two-stage LightGBM (spend probability times a capped, scaled amount), and cohort-curve extrapolation. |
| `run_all.py` | The time-based split, training, scoring, grading against the truth, SHAP values and the campaign ROAS table. |
| `figures.py` | The chapter's figures. |

Every number quoted in the chapter comes from `out/ltv/results.json` with
the default seed. Until the simulator exists, the numbers describe the
stand-in data, not a real game.
