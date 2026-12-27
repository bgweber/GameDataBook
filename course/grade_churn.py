"""Grade the churn predictions from Assignment 4 against who truly quit.

    docker compose run --rm python course/grade_churn.py predictions.csv out/course/key/team1/players.parquet

The predictions file has two columns: install_id, and p_quit, the predicted
chance that the player quits for good within seven days of installing. The
second file is the players.parquet that the instructor kept.
"""
import sys

import pandas as pd
from sklearn.metrics import roc_auc_score


def main(predictions: str, key: str) -> None:
    pred = pd.read_csv(predictions)
    truth = pd.read_parquet(key, columns=["install_id", "install_ts", "quit_ts"])
    # The same definition as code/ch04/churn.py. Players who never quit have no quit_ts.
    truth["quit"] = truth.quit_ts.notna() & (truth.quit_ts < truth.install_ts + pd.Timedelta(days=7))
    d = pred.merge(truth[["install_id", "quit"]], on="install_id", how="left", validate="one_to_one")
    missing = int(d.quit.isna().sum())
    if missing:
        sys.exit(f"{missing:,} install IDs aren't in the key. Is this the right team's file?")
    quit_ = d.quit.astype(bool)
    print(f"{len(d):,} installs, {quit_.mean():.1%} truly quit by day 7 ({d.p_quit.mean():.1%} predicted)")
    print(f"AUC against true quits: {roc_auc_score(quit_, d.p_quit):.3f}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
