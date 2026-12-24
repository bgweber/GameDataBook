"""Figure for Chapter 23: a level from the web game's "Generate level"
button, drawn by the game itself.

    python scripts/figures/ch23_generated_board.py

Ben pressed "Generate level" on Dec 22, 2026, liked the level, and sent a
screenshot, but the generator seed was gone. LAYOUT and GEMS below are
transcribed from that screenshot, cell by cell: logs and seed pods drawn as
three stacks or three pips take 3 hits, the gold cells are one layer of
moss, and the level had 25 moves and 4 colors. The goal counts it showed
(17 moss, 37 logs, 2 seed pods, 3 hummingbirds) match the layout.

The script copies web/ to a temporary folder, puts in a stand-in for the
WebAssembly engine that serves only this board (so no wasm32 build is
needed, and web/src/wasm is never touched), builds the client with Vite,
opens it in headless Chrome at ?gen=1&seed=1, waits for the intro, turns
off the idle glint and the hint, hides the first-time tip card, and saves the board canvas to
assets/generated-level-board.png at 3x. It needs Node with web/node_modules
installed, Chrome, and the Python package playwright.
"""
import json
import pathlib
import shutil
import subprocess
import tempfile
import threading
import functools
import http.server

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "generated-level-board.png"

LAYOUT = [
    "..H......",
    ".........",
    "......H..",
    "333333333",
    "3.J3J3J.3",
    "3JJ3H3JJ3",
    "333333333",
    "#JJ3J3JJ#",
    "#JJ3J3JJ#",
    "933333339",
]
# Gem colors as the screenshot shows them: R red circle, B blue star,
# G green square, Y yellow diamond; "-" for cells with no gem.
GEMS = [
    "GBGRGBRGB",
    "BBGGRYGRG",
    "BGBBRBGRR",
    "---------",
    "-BR-R-YB-",
    "-YB-G-BB-",
    "---------",
    "-GR-B-YY-",
    "-YG-G-YB-",
    "---------",
]
COLOR = {"R": 0, "B": 1, "G": 2, "Y": 3}
LEVEL = {
    "id": 1000, "tier": "hard", "rows": 10, "cols": 9, "colors": 4,
    "moves": 25, "layout": LAYOUT,
    "goals": [{"type": "clear_jelly"}, {"type": "break_blockers"},
              {"type": "catch_hummingbirds", "count": 3}],
}


def view():
    """The engine's view of the level's start, with the gems set to the
    screenshot's."""
    import match3
    v = match3.Game(LEVEL, 1).view()
    for r, row in enumerate(GEMS):
        for c, ch in enumerate(row):
            tile = v["board"][r][c]["tile"]
            assert (ch == "-") == (tile is None), (r, c)
            if tile is not None:
                tile["color"] = COLOR[ch]
    return v


STUB = """// Stand-in for the WebAssembly engine: serves one fixed board
// (scripts/figures/ch23_generated_board.py). Never played; only drawn.
const LEVEL = %s;
const VIEW = %s;
export default async function init() {}
export function rules_version() { return %d; }
export function generateHard(seed) {
  return JSON.stringify({ level: LEVEL, report: { games: 16, finished: 1,
    moves_needed: [], moves: LEVEL.moves, bot_win: 0.6 } });
}
export class Game {
  constructor(levelJson, seed) { this.seed = seed; }
  static fromJson() { return new Game("", 0); }
  toJson() { return "{}"; }
  legalMoves() { return "[]"; }
  legalSwaps() { return "[]"; }
  step() { return "[]"; }
  view() { return JSON.stringify(VIEW); }
  stateHash() { return "0000000000000000"; }
  free() {}
}
"""


def build(tmp):
    web = tmp / "web"
    shutil.copytree(ROOT / "web", web, ignore=shutil.ignore_patterns("node_modules", "dist", "wasm"))
    (web / "node_modules").symlink_to(ROOT / "web" / "node_modules")
    # The client's level globs read ../../engine/levels.
    shutil.copytree(ROOT / "engine" / "levels", tmp / "engine" / "levels")
    (web / "src" / "wasm").mkdir()
    v = view()
    (web / "src" / "wasm" / "match3_wasm.js").write_text(
        STUB % (json.dumps(LEVEL), json.dumps(v), v["rules_version"]))
    subprocess.run(["npx", "vite", "build"], cwd=web, check=True,
                   capture_output=True)
    return web / "dist"


def capture(dist):
    from playwright.sync_api import sync_playwright
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(dist))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/?gen=1&seed=1"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("google-chrome"),
                                    args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1400, "height": 1000},
                                device_scale_factor=3)
        page.goto(url)
        page.wait_for_timeout(3500)  # the gems rain in; the banner goes
        page.evaluate("""() => {
            const b = window.gemGarden.board();
            b.twinkle = () => {};
            b.showHint?.(null);
            b.fx.removeChildren();
            // The first-time tip card and its backdrop sit over the board;
            // hide everything that isn't the canvas or holds it.
            const canvas = document.querySelector("canvas");
            for (const el of document.querySelectorAll("body *"))
                if (!el.contains(canvas)) el.style.visibility = "hidden";
                else el.style.background = "white";
            document.documentElement.style.background = "white";
            document.body.style.background = "white";
        }""")
        page.wait_for_timeout(300)
        page.locator("canvas").first.screenshot(path=str(OUT))
        browser.close()
    server.shutdown()


def main():
    with tempfile.TemporaryDirectory() as t:
        capture(build(pathlib.Path(t)))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
