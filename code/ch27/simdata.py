"""Chapter 27's simulated installs, the data behind Chapters 27 and 28.

The simulation is part of Gem Garden's simulator, in sim/gemsim/yearly.py,
with its assumptions: the 12 campaigns, their shares and costs per install,
the year-long horizon, and the reruns that make the truth. This module keeps
the chapters' name for it.

    python code/ch27/simdata.py --part 0 &   # optional: simulate in halves
    python code/ch27/simdata.py --part 1
    python code/ch27/simdata.py              # joins the halves (or runs all)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "sim"))
from gemsim.yearly import *  # noqa: E402,F401,F403
from gemsim.yearly import CAMPAIGNS, INSTALL_DAYS, campaign_name, generate, main, network_of  # noqa: E402,F401

if __name__ == "__main__":
    main()
