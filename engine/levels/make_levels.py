"""Writes Gem Garden levels 4-20 into this folder (levels 1-3 are kept as they are).

Every level is 9x9. `.` is playable, `#` a hole (gems fall through it),
`J` jelly, `K` double jelly. Move limits are set generously for play-testing
the match rules, from random-bot runs:
    cd engine && cargo run --release --example moves_to_win
"""
import json, pathlib, sys

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent

LEVELS = {
    4: dict(moves=17, goals=[{"type": "collect_color", "color": 3, "count": 40}], layout=[
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
    ]),
    5: dict(moves=33, goals=[{"type": "score", "score": 6000}], layout=[  # the pond
        ".........",
        ".........",
        ".........",
        "...###...",
        "...###...",
        "...###...",
        ".........",
        ".........",
        ".........",
    ]),
    6: dict(moves=14, goals=[{"type": "collect_color", "color": 1, "count": 30}], layout=[
        "##.....##",
        "#.......#",
        ".........",
        ".........",
        ".........",
        ".........",
        ".........",
        "#.......#",
        "##.....##",
    ]),
    7: dict(moves=14, goals=[{"type": "clear_jelly"}], layout=[  # diamond
        "###...###",
        "##.....##",
        "#...J...#",
        "...JJJ...",
        "..JJJJJ..",
        "...JJJ...",
        "#...J...#",
        "##.....##",
        "###...###",
    ]),
    8: dict(moves=22, goals=[{"type": "clear_jelly"}], layout=[  # two plots
        "....#....",
        "....#....",
        ".JJ.#.JJ.",
        ".JJ.#.JJ.",
        "....#....",
        ".JJ.#.JJ.",
        ".JJ.#.JJ.",
        "....#....",
        "....#....",
    ]),
    9: dict(moves=24, goals=[{"type": "clear_jelly"}], layout=[  # pond with jelly banks
        ".........",
        ".........",
        "..JJJJJ..",
        "..J###J..",
        "..J###J..",
        "..J###J..",
        "..JJJJJ..",
        ".........",
        ".........",
    ]),
    10: dict(moves=19, goals=[{"type": "collect_color", "color": 0, "count": 35}], layout=[  # hourglass
        ".........",
        "#.......#",
        "##.....##",
        "###...###",
        "###...###",
        "###...###",
        "##.....##",
        "#.......#",
        ".........",
    ]),
    11: dict(moves=14, goals=[{"type": "clear_jelly"}, {"type": "collect_color", "color": 2, "count": 20}], layout=[  # crossroads
        "###...###",
        "###...###",
        "###.J.###",
        "...JJJ...",
        "..JJKJJ..",
        "...JJJ...",
        "###.J.###",
        "###...###",
        "###...###",
    ]),
    12: dict(moves=31, goals=[{"type": "score", "score": 6500}], layout=[  # stepping stones
        ".........",
        ".#.....#.",
        ".........",
        "...#.#...",
        ".........",
        "...#.#...",
        ".........",
        ".#.....#.",
        ".........",
    ]),
    13: dict(moves=36, goals=[{"type": "clear_jelly"}], layout=[  # garden frame
        "KJJJJJJJK",
        "J.......J",
        "J.#...#.J",
        "J.......J",
        "J...#...J",
        "J.......J",
        "J.#...#.J",
        "J.......J",
        "KJJJJJJJK",
    ]),
    14: dict(moves=14, goals=[{"type": "collect_color", "color": 3, "count": 30}], layout=[  # terraces
        "####.....",
        "###......",
        "##.......",
        "#........",
        ".........",
        "........#",
        ".......##",
        "......###",
        ".....####",
    ]),
    15: dict(moves=31, goals=[{"type": "clear_jelly"}], layout=[  # hedge rows
        ".........",
        ".J.....J.",
        ".J#.J.#J.",
        ".J#.J.#J.",
        ".J#.J.#J.",
        ".J#.J.#J.",
        ".J#.J.#J.",
        ".J.....J.",
        ".........",
    ]),
    16: dict(moves=19, goals=[{"type": "clear_jelly"}, {"type": "collect_color", "color": 1, "count": 25}], layout=[  # window boxes
        ".........",
        ".###.###.",
        ".###.###.",
        ".........",
        "JJJJJJJJJ",
        ".........",
        ".###.###.",
        ".###.###.",
        ".........",
    ]),
    17: dict(moves=39, goals=[{"type": "clear_jelly"}], layout=[  # butterfly
        "J#######J",
        "JJ#####JJ",
        "JJJ###JJJ",
        "JJJ...JJJ",
        "....K....",
        "JJJ...JJJ",
        "JJJ###JJJ",
        "JJ#####JJ",
        "J#######J",
    ]),
    18: dict(moves=25, goals=[{"type": "clear_jelly"}], layout=[  # double beds
        ".........",
        ".KKK.KKK.",
        ".KKK.KKK.",
        ".KKK.KKK.",
        ".........",
        ".KKK.KKK.",
        ".KKK.KKK.",
        ".KKK.KKK.",
        ".........",
    ]),
    19: dict(moves=19, goals=[{"type": "clear_jelly"}, {"type": "collect_color", "color": 0, "count": 30}], layout=[  # sunken garden
        "...###...",
        "..#...#..",
        ".#.JJJ.#.",
        "#.JKKKJ.#",
        "#.JK#KJ.#",
        "#.JKKKJ.#",
        ".#.JJJ.#.",
        "..#...#..",
        "...###...",
    ]),
    20: dict(moves=35, goals=[{"type": "clear_jelly"}, {"type": "collect_color", "color": 2, "count": 30}], layout=[  # grand garden
        "K.......K",
        ".J.#.#.J.",
        "..J...J..",
        ".#.KKK.#.",
        "...K#K...",
        ".#.KKK.#.",
        "..J...J..",
        ".J.#.#.J.",
        "K.......K",
    ]),
}

def main():
    for lid, spec in LEVELS.items():
        assert len(spec["layout"]) == 9 and all(len(r) == 9 for r in spec["layout"]), lid
        doc = {"id": lid, "rows": 9, "cols": 9, "colors": 4, "moves": spec["moves"],
               "layout": spec["layout"], "goals": spec["goals"]}
        lines = [f'  "{k}": {json.dumps(v)}' for k, v in doc.items() if k != "layout"]
        lay = ",\n".join(f'    "{r}"' for r in spec["layout"])
        text = "{\n" + ",\n".join(lines[:5]) + ',\n  "layout": [\n' + lay + "\n  ],\n" + lines[5] + "\n}\n"
        (OUT / f"level_{lid:03d}.json").write_text(text)
        json.loads(text)
    print(f"wrote {len(LEVELS)} levels to {OUT}")

if __name__ == "__main__":
    main()
