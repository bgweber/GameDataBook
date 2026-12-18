"""Builds a lake's silver and gold tables (Chapter 8) and player_days
(Chapter 9), without the checks against the truth those chapters run.
Chapter 10's scripts start from a built lake.

    python code/ch10/build.py lake_identity
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "code" / "ch08"), str(ROOT / "code" / "ch09")]
import metrics   # noqa: E402
import pipeline  # noqa: E402


def build(lake: pathlib.Path) -> None:
    lake = lake.resolve()
    pipeline.build(lake)
    con = pipeline.connect()
    con.execute("SET enable_progress_bar = false")
    con.execute(metrics.PLAYER_DAYS.format(silver=lake / "silver", gold=lake / "gold"))


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake_identity"))
