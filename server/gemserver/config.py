"""Remote config: versioned settings, and experiment assignment.

Product changes the game by publishing a new config file in server/config/,
not by asking engineering for a release. Each file has a version and the
time it takes effect; the server always serves the newest one that has
taken effect, and stamps its version on every event it receives or
creates, so analysis can tell which settings produced each event.

Assignment uses events/assign.py, the one function every program that
assigns imports. Assignment alone isn't exposure: the server records an
experiment_exposure event only when a variant first changes something the
player sees, here the first time an assigned player starts level 12.
"""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "events"))
from assign import assign  # noqa: E402


class Config:
    def __init__(self, folder: pathlib.Path):
        self.versions = []
        for f in sorted(folder.glob("v*.json")):
            c = json.loads(f.read_text())
            c["published_ts"] = dt.datetime.fromisoformat(c["published"].replace("Z", "+00:00")).timestamp()
            self.versions.append(c)
        self.versions.sort(key=lambda c: c["published_ts"])

    def active(self, now: float) -> dict:
        live = [c for c in self.versions if c["published_ts"] <= now]
        return live[-1] if live else self.versions[0]

    def for_install(self, install_id: str, now: float) -> dict:
        """What the client gets: the settings, and its variant in each
        experiment it's part of."""
        c = self.active(now)
        variants = {}
        for e in c["experiments"]:
            v = assign(install_id, e)
            if v is not None:
                variants[e["id"]] = {"variant": v, **e["settings"].get(v, {})}
        return {"version": c["version"], "economy": c["economy"], "experiments": variants}
