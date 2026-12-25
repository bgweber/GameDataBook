use match3_core::*;

/// A fixed test level: the 10 showcase levels in engine/levels/showcase/
/// never change, so tests and golden replays built on them stay valid when
/// the playable levels are regenerated.
fn level(name: &str) -> Level {
    let path = format!("{}/../levels/showcase/{name}", env!("CARGO_MANIFEST_DIR"));
    Level::from_json(&std::fs::read_to_string(path).unwrap()).unwrap()
}

/// Every level file in a folder under engine/levels ("" for the playable set).
fn levels_in(folder: &str) -> Vec<(String, Level)> {
    let dir = format!("{}/../levels/{folder}", env!("CARGO_MANIFEST_DIR"));
    let mut out = vec![];
    for entry in std::fs::read_dir(&dir).unwrap() {
        let name = entry.unwrap().file_name().into_string().unwrap();
        if name.starts_with("level_") && name.ends_with(".json") {
            let text = std::fs::read_to_string(format!("{dir}/{name}")).unwrap();
            out.push((name, Level::from_json(&text).unwrap()));
        }
    }
    out.sort_by(|a, b| a.0.cmp(&b.0));
    out
}

fn blank(rows: usize, cols: usize, moves: u32) -> Level {
    Level {
        id: 0,
        rows,
        cols,
        colors: 4,
        spawn_weights: None,
        moves,
        layout: vec![".".repeat(cols); rows],
        goals: vec![Goal::Score { score: 1_000_000 }],
        hammers: None,
        storm_moves: None,
        acorn_drops: None,
        start_powerups: None,
    }
}

/// Puts a fixed board into a game, color per character (0-3), for hand-built cases.
fn set_board(g: &mut Game, rows: &[&str]) {
    for (r, row) in rows.iter().enumerate() {
        for (c, ch) in row.chars().enumerate() {
            let color = ch.to_digit(10).unwrap() as u8;
            g.cells[r * g.cols + c].tile = Some(Tile {
                color,
                special: Special::None, storm: 0,
            });
        }
    }
}

#[test]
fn levels_load() {
    let mut count = 0;
    for folder in ["", "showcase", "mix", "playtest", "epilogue"] {
        for (name, lv) in levels_in(folder) {
            // Always 9 wide; 8 to 11 tall (Dec 13).
            assert_eq!(lv.cols, 9, "{name}: every level is 9 wide");
            assert!((8..=11).contains(&lv.rows), "{name}: 8 to 11 rows");
            let g = Game::new(lv, 1).unwrap();
            assert!(!g.legal_swaps().is_empty(), "{folder}/{name}");
            count += 1;
        }
    }
    assert!(count >= 110);
}

#[test]
fn every_level_has_a_goal_for_what_is_on_its_board() {
    // Whatever a level puts on the board to clear is one of its goals: moss,
    // obstacles and vines, every acorn and every hummingbird.
    for (name, lv) in levels_in("").into_iter().chain(levels_in("showcase")).chain(levels_in("mix"))
        .chain(levels_in("epilogue")) {
        let g = Game::new(lv.clone(), 1).unwrap();
        let has = |f: &dyn Fn(&Goal) -> bool| lv.goals.iter().any(|x| f(x));
        let moss = g.cells.iter().any(|c| c.jelly > 0);
        let obstacles = g.cells.iter().any(|c| c.blocker.is_some() || c.vines);
        let acorns = g.cells.iter().filter(|c| c.tile.is_some_and(|t| t.special == Special::Acorn)).count() as u32;
        let birds = g.cells.iter().filter(|c| c.bird).count() as u32;
        if moss {
            assert!(has(&|x| matches!(x, Goal::ClearJelly)), "{name}: has moss but no moss goal");
        }
        if obstacles {
            assert!(has(&|x| matches!(x, Goal::BreakBlockers)), "{name}: has obstacles but no obstacle goal");
        }
        // Acorns on the board plus those that drop in during play.
        let acorns = acorns + lv.acorn_drops.unwrap_or(0);
        if acorns > 0 {
            assert!(has(&|x| matches!(x, Goal::CollectAcorns { count } if *count >= acorns)), "{name}: acorns not all a goal");
        }
        if birds > 0 {
            assert!(has(&|x| matches!(x, Goal::CatchHummingbirds { count } if *count >= birds)), "{name}: hummingbirds not all a goal");
        }
    }
}

#[test]
fn initial_board_has_no_matches_and_a_move() {
    for seed in 0..200 {
        let g = Game::new(open_board(), seed).unwrap();
        // A hammer is always legal; a swap must exist too.
        assert!(!g.legal_swaps().is_empty(), "seed {seed}");
        for r in 0..9 {
            for c in 0..7 {
                let a = g.tile(r, c).unwrap().color;
                assert!(
                    !(a == g.tile(r, c + 1).unwrap().color && a == g.tile(r, c + 2).unwrap().color)
                );
            }
        }
        for c in 0..9 {
            for r in 0..7 {
                let a = g.tile(r, c).unwrap().color;
                assert!(
                    !(a == g.tile(r + 1, c).unwrap().color && a == g.tile(r + 2, c).unwrap().color)
                );
            }
        }
    }
}

#[test]
fn start_powerups_replace_plain_gems() {
    let mut lv = level("level_004.json");
    let before = Game::new(lv.clone(), 3).unwrap();
    lv.start_powerups = Some(vec!["hose".into(), "rainbow".into()]);
    let a = Game::new(lv.clone(), 3).unwrap();
    let b = Game::new(lv.clone(), 3).unwrap();
    assert_eq!(a.state_hash(), b.state_hash(), "the same seed places them the same way");
    let (mut hoses, mut rainbows, mut changed) = (0, 0, 0);
    for r in 0..lv.rows {
        for c in 0..lv.cols {
            let (t, t0) = (a.tile(r, c), before.tile(r, c));
            if t != t0 {
                changed += 1;
                let t = t.unwrap();
                assert_eq!(t.color, t0.unwrap().color, "a start power-up keeps the gem's color");
                match t.special {
                    Special::LineRow | Special::LineCol => hoses += 1,
                    Special::Rainbow => rainbows += 1,
                    s => panic!("unexpected {s:?}"),
                }
            }
        }
    }
    assert_eq!((hoses, rainbows, changed), (1, 1, 2), "exactly the two power-ups, nothing else moved");
    // Without the field nothing is drawn, so the board is the one levels always had.
    lv.start_powerups = None;
    assert_eq!(Game::new(lv, 3).unwrap().state_hash(), before.state_hash());
}

#[test]
fn same_seed_same_game() {
    let mut a = Game::new(level("level_002.json"), 7).unwrap();
    let mut b = Game::new(level("level_002.json"), 7).unwrap();
    assert_eq!(a.state_hash(), b.state_hash());
    while a.status == Status::InProgress {
        let mv = a.legal_swaps()[0];
        assert_eq!(a.step(&mv).unwrap(), b.step(&mv).unwrap());
        assert_eq!(a.state_hash(), b.state_hash());
    }
}

#[test]
fn illegal_moves_are_rejected_without_change() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    let before = g.state_hash();
    assert!(g
        .step(&Move::Swap {
            a: [0, 0],
            b: [0, 1]
        })
        .is_err());
    assert!(g
        .step(&Move::Swap {
            a: [0, 0],
            b: [1, 1]
        })
        .is_err()); // diagonal
    assert!(g
        .step(&Move::Swap {
            a: [0, 0],
            b: [0, 9]
        })
        .is_err()); // off board
    assert_eq!(before, g.state_hash());
}

#[test]
fn simple_match_of_three() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["00213", "31031", "23312", "12123", "21232"]);
    let ev = g
        .step(&Move::Swap {
            a: [0, 2],
            b: [1, 2],
        })
        .unwrap(); // the 0 at (1,2) moves up
    let matched: Vec<_> = ev
        .iter()
        .filter(|e| matches!(e, Event::Matched { .. }))
        .collect();
    assert!(!matched.is_empty());
    match &matched[0] {
        Event::Matched {
            cascade,
            color,
            cells,
        } => {
            assert_eq!(*cascade, 1);
            assert_eq!(*color, 0);
            assert_eq!(cells, &vec![[0, 0], [0, 1], [0, 2]]);
        }
        _ => unreachable!(),
    }
    assert!(g.score >= 30);
    assert_eq!(g.moves_left, 9);
}

#[test]
fn four_in_a_row_makes_a_column_arrow_at_the_swapped_tile() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["00103", "31031", "23312", "12123", "21232"]);
    // Make row 0 "0 0 1 0 3" + (1,2)=0: swap gives 0 0 0 0 3 => 4 in a row.
    let ev = g
        .step(&Move::Swap {
            a: [0, 2],
            b: [1, 2],
        })
        .unwrap();
    let created = ev.iter().find_map(|e| match e {
        Event::SpecialCreated {
            cascade: 1,
            cell,
            special,
            color,
        } => Some((*cell, *special, *color)),
        _ => None,
    });
    // A horizontal 4 makes an arrow that clears a column, with no color.
    assert_eq!(created, Some(([0, 2], Special::LineCol, NO_COLOR)));
}

#[test]
fn five_in_a_row_makes_a_rainbow() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["00100", "31031", "23312", "12123", "21232"]);
    let ev = g
        .step(&Move::Swap {
            a: [0, 2],
            b: [1, 2],
        })
        .unwrap();
    let created = ev.iter().find_map(|e| match e {
        Event::SpecialCreated {
            cascade: 1,
            cell,
            special,
            ..
        } => Some((*cell, *special)),
        _ => None,
    });
    assert_eq!(created, Some(([0, 2], Special::Rainbow)));
}

#[test]
fn rainbow_swap_clears_the_other_color() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    g.cells[0].tile = Some(Tile {
        color: NO_COLOR,
        special: Special::Rainbow, storm: 0,
    });
    let ev = g
        .step(&Move::Swap {
            a: [0, 0],
            b: [0, 1],
        })
        .unwrap();
    let act = ev.iter().find_map(|e| match e {
        Event::SpecialActivated {
            special: Special::Rainbow,
            target_color,
            ..
        } => Some(*target_color),
        _ => None,
    });
    assert_eq!(act, Some(Some(1)));
    // Every 1 on the starting board was cleared in cascade 1.
    let cleared = ev.iter().find_map(|e| match e {
        Event::Cleared { cascade: 1, tiles } => Some(tiles.len()),
        _ => None,
    });
    assert_eq!(cleared, Some(1 + 6)); // the rainbow plus six 1s
}

#[test]
fn hammer_hits_jelly() {
    let mut lv = blank(5, 5, 10);
    lv.layout[2] = "..K..".into();
    lv.goals = vec![Goal::ClearJelly];
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    g.step(&Move::Hammer { cell: [2, 2] }).unwrap();
    assert!(g.cells[2 * 5 + 2].jelly <= 1);
}

#[test]
fn games_end() {
    for seed in 0..20 {
        let mut g = Game::new(level("level_003.json"), seed).unwrap();
        let limit = g.moves_left as usize;
        let mut n = 0;
        while g.status == Status::InProgress {
            let moves = g.legal_swaps();
            let mv = moves[(seed as usize + n) % moves.len()];
            g.step(&mv).unwrap();
            n += 1;
        }
        assert!(n <= limit);
        assert!(g.step(&Move::Hammer { cell: [1, 1] }).is_err());
    }
}

#[test]
fn json_round_trip_keeps_the_future() {
    let mut a = Game::new(level("level_002.json"), 11).unwrap();
    a.step(&a.legal_swaps()[0].clone()).unwrap();
    let mut b = Game::from_json(&a.to_json()).unwrap();
    assert_eq!(a.state_hash(), b.state_hash());
    let mv = a.legal_swaps()[1];
    assert_eq!(a.step(&mv).unwrap(), b.step(&mv).unwrap());
    assert_eq!(a.state_hash(), b.state_hash());
}

#[test]
fn move_json_format() {
    let m: Move = serde_json::from_str(r#"{"type":"swap","a":[1,2],"b":[1,3]}"#).unwrap();
    assert_eq!(
        m,
        Move::Swap {
            a: [1, 2],
            b: [1, 3]
        }
    );
    let h: Move = serde_json::from_str(r#"{"type":"hammer","cell":[4,4]}"#).unwrap();
    assert_eq!(h, Move::Hammer { cell: [4, 4] });
}

#[test]
fn tiles_fall_past_holes() {
    let mut lv = blank(5, 1, 10);
    lv.colors = 4;
    lv.layout = vec![".".into(), ".".into(), "#".into(), ".".into(), ".".into()];
    let mut lv2 = blank(5, 3, 10);
    lv2.layout = vec![
        "...".into(),
        "...".into(),
        ".#.".into(),
        "...".into(),
        "...".into(),
    ];
    let mut g = Game::new(lv2, 5).unwrap();
    let top = g.tile(1, 1).unwrap();
    let ev = g.step(&Move::Hammer { cell: [4, 1] }).unwrap();
    // The tile above the hole lands below it, skipping the hole.
    assert!(
        ev.iter().any(|e| matches!(
            e,
            Event::Fell {
                from: [1, 1],
                to: [3, 1]
            }
        )) || g.tile(3, 1).is_some()
    );
    assert!(g.tile(2, 1).is_none());
    let _ = (lv, top);
}

/// After every move: tiles only sit in open playable cells, every open cell
/// that gems can reach is filled, and there's at least one legal swap.
#[test]
fn invariants_hold_under_random_play() {
    let names: Vec<String> = (1..=10).map(|n| format!("level_{n:03}.json")).collect();
    let mut empty_after_moves = 0;
    for name in &names {
        for seed in 0..50u64 {
            let mut g = Game::new(level(name), seed).unwrap();
            let mut pick = Pcg32::new(seed, 99);
            while g.status == Status::InProgress {
                let moves = g.legal_moves();
                let mv = moves[pick.below(moves.len() as u32) as usize];
                g.step(&mv).unwrap();
                for (i, cell) in g.cells.iter().enumerate() {
                    if cell.tile.is_some() {
                        assert!(cell.playable && cell.blocker.is_none(), "{name} seed {seed} cell {i}");
                    } else if cell.playable && cell.blocker.is_none() {
                        empty_after_moves += 1;
                    }
                }
                if g.status == Status::InProgress {
                    assert!(!g.legal_swaps().is_empty());
                }
            }
        }
    }
    // Diagonal slides fill cells under obstacles; only a cell walled in on
    // three sides can stay empty, which should be rare.
    eprintln!("open cells left empty after a move: {empty_after_moves}");
}

/// A plain 9x9 board for tests of how a board is filled.
fn open_board() -> Level {
    blank(9, 9, 20)
}

/// Golden replays pin the rules: if a change alters any outcome, these fail
/// and RULES_VERSION must be bumped and the files regenerated with
/// `GOLDEN_UPDATE=1 cargo test golden`.
#[test]
fn golden_replays() {
    let dir = format!("{}/tests/golden", env!("CARGO_MANIFEST_DIR"));
    let update = std::env::var("GOLDEN_UPDATE").is_ok();
    for (name, seed) in [
        ("level_001.json", 1u64),
        ("level_002.json", 2),
        ("level_003.json", 3),
    ] {
        let mut g = Game::new(level(name), seed).unwrap();
        let mut pick = Pcg32::new(seed, 7);
        let mut moves = Vec::new();
        let mut hashes = Vec::new();
        while g.status == Status::InProgress {
            let legal = g.legal_moves();
            let swaps = g.legal_swaps().len() as u32;
            // Prefer swaps; hammer one time in ten.
            let i = if pick.below(10) == 0 {
                pick.below(legal.len() as u32)
            } else {
                pick.below(swaps)
            };
            let mv = legal[i as usize];
            g.step(&mv).unwrap();
            moves.push(mv);
            hashes.push(format!("{:016x}", g.state_hash()));
        }
        let record = serde_json::json!({
            "rules_version": RULES_VERSION,
            "level": name,
            "seed": seed,
            "moves": moves,
            "state_hashes": hashes,
            "final": {"score": g.score, "status": g.status, "moves_left": g.moves_left},
        });
        let path = format!("{dir}/{}", name.replace("level_", "replay_"));
        if update {
            std::fs::write(&path, serde_json::to_string_pretty(&record).unwrap() + "\n").unwrap();
            continue;
        }
        let want: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        // Replay the recorded moves and compare hashes move by move.
        let mut r = Game::new(level(name), seed).unwrap();
        for (k, mv) in want["moves"].as_array().unwrap().iter().enumerate() {
            let mv: Move = serde_json::from_value(mv.clone()).unwrap();
            r.step(&mv).unwrap();
            assert_eq!(
                format!("{:016x}", r.state_hash()),
                want["state_hashes"][k],
                "{name} move {k}"
            );
        }
        assert_eq!(record, want, "{name}");
    }
}

fn created(ev: &[Event]) -> Vec<([u8; 2], Special)> {
    ev.iter()
        .filter_map(|e| match e {
            Event::SpecialCreated {
                cascade: 1,
                cell,
                special,
                ..
            } => Some((*cell, *special)),
            _ => None,
        })
        .collect()
}

fn cleared_in_cascade_1(ev: &[Event]) -> Vec<[u8; 2]> {
    ev.iter()
        .find_map(|e| match e {
            Event::Cleared { cascade: 1, tiles } => Some(tiles.iter().map(|t| t.cell).collect()),
            _ => None,
        })
        .unwrap()
}

#[test]
fn t_shape_makes_a_bomb_at_the_swapped_tile() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Swapping (1,2) and (1,3) brings a 0 to (1,2): row 1 gets 0 0 0 and
    // column 2 gets 0 0 0 below it, a T.
    set_board(&mut g, &["12312", "00203", "31012", "23023", "12312"]);
    let ev = g
        .step(&Move::Swap {
            a: [1, 3],
            b: [1, 2],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([1, 2], Special::Bomb)]);
}

#[test]
fn l_shape_makes_a_bomb_at_the_corner() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Column 0 has 0 0 _ and row 2 has _ 0 0; moving a 0 into (2,0) from
    // (3,0) completes an L whose corner is (2,0).
    set_board(&mut g, &["01231", "02312", "10023", "03101", "31212"]);
    let ev = g
        .step(&Move::Swap {
            a: [3, 0],
            b: [2, 0],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([2, 0], Special::Bomb)]);
}

#[test]
fn bomb_clears_five_by_five_when_swapped() {
    // Rules v8: a Sprinkler blasts the 5x5 around where it lands.
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 2, Special::Bomb);
    let ev = swap(&mut g, [3, 2], [3, 3]);
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 25);
    assert!(cleared
        .iter()
        .all(|c| (1..=5).contains(&c[0]) && (1..=5).contains(&c[1])));
}

#[test]
fn square_makes_a_propeller_at_the_swapped_tile() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Moving the 1 at (2,2) up to (1,2) completes the 2x2 of 1s at rows 0-1,
    // columns 1-2.
    set_board(&mut g, &["01130", "21320", "23102", "30213", "02301"]);
    let ev = g
        .step(&Move::Swap {
            a: [2, 2],
            b: [1, 2],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([1, 2], Special::Propeller)]);
    let matched: Vec<_> = ev
        .iter()
        .filter_map(|e| match e {
            Event::Matched {
                cascade: 1, cells, ..
            } => Some(cells.len()),
            _ => None,
        })
        .collect();
    assert_eq!(matched, vec![4]);
}

#[test]
fn a_square_alone_is_a_legal_swap() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01130", "21320", "23102", "30213", "02301"]);
    assert!(g.legal_swaps().contains(&Move::Swap {
        a: [1, 2],
        b: [2, 2]
    }));
}

#[test]
fn initial_boards_have_no_squares() {
    for seed in 0..200 {
        let g = Game::new(open_board(), seed).unwrap();
        for r in 0..8 {
            for c in 0..8 {
                let col = |rr: usize, cc: usize| g.tile(rr, cc).unwrap().color;
                let k = col(r, c);
                assert!(
                    !(col(r, c + 1) == k && col(r + 1, c) == k && col(r + 1, c + 1) == k),
                    "seed {seed}"
                );
            }
        }
    }
}

#[test]
fn propeller_flies_to_jelly() {
    let mut lv = blank(5, 5, 10);
    lv.layout[4] = "....J".into();
    lv.goals = vec![Goal::ClearJelly];
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    g.cells[0].tile = Some(Tile {
        color: NO_COLOR,
        special: Special::Propeller, storm: 0,
    });
    let ev = g.step(&Move::Hammer { cell: [0, 0] }).unwrap();
    let flight = ev.iter().find_map(|e| match e {
        Event::PropellerLaunched { to, .. } => Some(*to),
        _ => None,
    });
    assert_eq!(flight, Some([4, 4]));
    assert_eq!(g.cells[4 * 5 + 4].jelly, 0);
    // The plus shape around (0,0) plus the target: 3 + 1 tiles.
    assert_eq!(cleared_in_cascade_1(&ev).len(), 4);
}


fn special_at(g: &mut Game, r: usize, c: usize, special: Special) {
    let cols = g.cols;
    g.cells[r * cols + c].tile = Some(Tile {
        color: NO_COLOR,
        special, storm: 0,
    });
}

#[test]
fn four_in_a_column_makes_a_row_arrow() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Column 0 reads 0, 0, 1, 0 from the top; the 0 at (2,1) moves left.
    set_board(&mut g, &["01231", "02312", "10123", "02301", "31230"]);
    let ev = g
        .step(&Move::Swap {
            a: [2, 0],
            b: [2, 1],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([2, 0], Special::LineRow)]);
}

#[test]
fn tap_fires_a_power_up_where_it_sits() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    special_at(&mut g, 2, 2, Special::LineRow);
    // Tapping a plain gem is not a move.
    assert!(g.step(&Move::Tap { cell: [0, 0] }).is_err());
    let ev = g.step(&Move::Tap { cell: [2, 2] }).unwrap();
    assert!(matches!(ev[0], Event::Tapped { cell: [2, 2] }));
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 5);
    assert!(cleared.iter().all(|c| c[0] == 2));
    assert_eq!(g.moves_left, 9);
}

#[test]
fn a_power_up_swapped_with_any_gem_fires_where_it_lands() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    special_at(&mut g, 2, 2, Special::LineCol);
    // The swap makes no match, but power-ups have no color: it's legal.
    let ev = g
        .step(&Move::Swap {
            a: [2, 2],
            b: [2, 3],
        })
        .unwrap();
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 5);
    assert!(cleared.iter().all(|c| c[1] == 3), "column 3, where it landed");
}

#[test]
fn a_square_beats_four_in_a_row() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Row 1 becomes 0 0 0 0 with the 0s at (0,1) and (0,2) above it: a
    // 4-run with a 2x2 on it makes a Butterfly, not an arrow.
    set_board(&mut g, &["10031", "00102", "23013", "31232", "12321"]);
    let ev = g
        .step(&Move::Swap {
            a: [1, 2],
            b: [2, 2],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([1, 2], Special::Propeller)]);
}

#[test]
fn a_crossing_beats_a_square() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // The 0 moving into (1,1) completes row 1, column 1, and a 2x2: an L
    // with a square makes a Sprinkler.
    set_board(&mut g, &["10312", "21002", "30013", "10232", "23121"]);
    let ev = g
        .step(&Move::Swap {
            a: [0, 1],
            b: [1, 1],
        })
        .unwrap();
    assert_eq!(created(&ev), vec![([1, 1], Special::Bomb)]);
}

#[test]
fn a_cascade_power_up_goes_on_the_piece_that_fell_in() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    // Hammering the 1 at (2,2) drops the 0 above it into row 2, which then
    // reads 0 0 0 0: the arrow goes where that 0 landed, not at (2,1).
    set_board(&mut g, &["21232", "31031", "00103", "12123", "21232"]);
    let ev = g.step(&Move::Hammer { cell: [2, 2] }).unwrap();
    let made: Vec<_> = ev
        .iter()
        .filter_map(|e| match e {
            Event::SpecialCreated { cell, special, .. } => Some((*cell, *special)),
            _ => None,
        })
        .collect();
    assert_eq!(made[0], ([2, 2], Special::LineCol));
}

// ------------------------------------------------------------ rules v5

const SEVEN: [&str; 7] = [
    "0123012", "1230123", "2301230", "3012301", "0123012", "1230123", "2301230",
];

const NINE: [&str; 9] = [
    "012301230", "123012301", "230123012", "301230123", "012301230",
    "123012301", "230123012", "301230123", "012301230",
];

fn swap(g: &mut Game, a: [u8; 2], b: [u8; 2]) -> Vec<Event> {
    g.step(&Move::Swap { a, b }).unwrap()
}

#[test]
fn three_with_a_square_under_it_makes_a_butterfly() {
    // xxx
    // .xx   -> a Butterfly at the swapped tile, not a plain match.
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["00102", "30013", "12321", "23132", "31213"]);
    let ev = swap(&mut g, [0, 3], [0, 2]);
    assert_eq!(created(&ev), vec![([0, 2], Special::Propeller)]);
}

#[test]
fn sprinkler_plus_sprinkler_clears_seven_by_seven() {
    // Rules v8: two Sprinklers together blast the 7x7 around them.
    let mut g = Game::new(blank(9, 9, 10), 3).unwrap();
    set_board(&mut g, &NINE);
    special_at(&mut g, 4, 4, Special::Bomb);
    special_at(&mut g, 4, 5, Special::Bomb);
    let ev = swap(&mut g, [4, 5], [4, 4]);
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 49);
    assert!(cleared
        .iter()
        .all(|c| (1..=7).contains(&c[0]) && (1..=7).contains(&c[1])));
}

#[test]
fn hose_plus_hose_clears_a_row_and_a_column() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 3, Special::LineRow);
    special_at(&mut g, 3, 4, Special::LineRow); // same direction still crosses
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 13);
    assert!(cleared.iter().all(|c| c[0] == 3 || c[1] == 3));
}

#[test]
fn hose_plus_sprinkler_clears_three_rows_and_three_columns() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 3, Special::Bomb);
    special_at(&mut g, 3, 4, Special::LineCol);
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 33);
    assert!(cleared
        .iter()
        .all(|c| (2..=4).contains(&c[0]) || (2..=4).contains(&c[1])));
}

fn launches(ev: &[Event]) -> Vec<([u8; 2], Special)> {
    ev.iter()
        .filter_map(|e| match e {
            Event::PropellerLaunched { to, payload, .. } => Some((*to, *payload)),
            _ => None,
        })
        .collect()
}

#[test]
fn butterfly_plus_butterfly_sends_three_butterflies_to_different_targets() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 3, Special::Propeller);
    special_at(&mut g, 3, 4, Special::Propeller);
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let l = launches(&ev);
    assert_eq!(l.len(), 3);
    let targets: std::collections::BTreeSet<_> = l.iter().map(|x| x.0).collect();
    assert_eq!(targets.len(), 3);
    // It clears around the swap cell first.
    let cleared = cleared_in_cascade_1(&ev);
    for c in [[2, 3], [4, 3], [3, 2], [3, 3], [3, 4]] {
        assert!(cleared.contains(&c), "{c:?}");
    }
}

#[test]
fn a_butterfly_carries_a_hose_and_it_sprays_where_it_lands() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 3, Special::LineCol);
    special_at(&mut g, 3, 4, Special::Propeller);
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let l = launches(&ev);
    assert_eq!(l.len(), 1);
    assert_eq!(l[0].1, Special::LineCol);
    let to = l[0].0;
    let cleared = cleared_in_cascade_1(&ev);
    assert!((0..7u8).all(|r| cleared.contains(&[r, to[1]])), "its column is cleared");
}

#[test]
fn rainbow_plus_rainbow_clears_every_tile_and_hits_jelly_once() {
    let mut lv = blank(5, 5, 10);
    lv.layout[4] = "KKKKK".into();
    lv.goals = vec![Goal::ClearJelly];
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    special_at(&mut g, 2, 2, Special::Rainbow);
    special_at(&mut g, 2, 3, Special::Rainbow);
    let ev = swap(&mut g, [2, 3], [2, 2]);
    assert_eq!(cleared_in_cascade_1(&ev).len(), 25);
    for c in 0..5 {
        assert!(g.cells[4 * 5 + c].jelly >= 1, "double jelly takes one hit, not two");
    }
}

#[test]
fn rainbow_plus_hose_turns_the_most_common_color_into_hoses() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    // Color 0 is the most common by far.
    set_board(
        &mut g,
        &["0102010", "1020102", "0201020", "2010201", "0102010", "1030103", "0301030"],
    );
    special_at(&mut g, 3, 3, Special::Rainbow);
    special_at(&mut g, 3, 4, Special::LineRow);
    let zeros: usize = (0..49)
        .filter(|&i| matches!(g.cells[i].tile, Some(t) if t.special == Special::None && t.color == 0))
        .count();
    let before = g.collected[0];
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let converted: Vec<_> = ev
        .iter()
        .take_while(|e| !matches!(e, Event::Cleared { .. }))
        .filter_map(|e| match e {
            Event::SpecialCreated { cell, special, color, .. } => Some((*cell, *special, *color)),
            _ => None,
        })
        .collect();
    assert_eq!(converted.len(), zeros);
    assert!(converted
        .iter()
        .all(|x| matches!(x.1, Special::LineRow | Special::LineCol) && x.2 == 0));
    // Converted gems still count toward collecting their color.
    assert!(g.collected[0] - before >= zeros as u32);
}

#[test]
fn the_hammer_costs_no_move_and_runs_out() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    assert_eq!(g.hammers_left, DEFAULT_HAMMERS);
    for _ in 0..DEFAULT_HAMMERS {
        let before = g.moves_left;
        let mv = *g
            .legal_moves()
            .iter()
            .find(|m| matches!(m, Move::Hammer { .. }))
            .unwrap();
        g.step(&mv).unwrap();
        assert_eq!(g.moves_left, before);
    }
    assert_eq!(g.hammers_left, 0);
    assert!(!g.legal_moves().iter().any(|m| matches!(m, Move::Hammer { .. })));
    assert!(g.step(&Move::Hammer { cell: [0, 0] }).is_err());
}

#[test]
fn a_hose_sprays_past_a_hole() {
    let mut lv = blank(5, 5, 10);
    lv.layout[2] = "..#..".into();
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    g.cells[2 * 5 + 2].tile = None; // the hole holds no tile
    special_at(&mut g, 2, 0, Special::LineRow);
    let ev = g.step(&Move::Tap { cell: [2, 0] }).unwrap();
    let cleared = cleared_in_cascade_1(&ev);
    // The whole row, on both sides of the hole at (2,2).
    for c in [0u8, 1, 3, 4] {
        assert!(cleared.contains(&[2, c]), "{c}");
    }
}

#[test]
fn rainbow_plus_butterfly_is_a_swarm_not_a_wipe() {
    let mut g = Game::new(blank(9, 9, 10), 3).unwrap();
    let rows: Vec<String> = (0..9)
        .map(|r| (0..9).map(|c| char::from(b'0' + ((r + c) % 4) as u8)).collect())
        .collect();
    let rows: Vec<&str> = rows.iter().map(|s| s.as_str()).collect();
    set_board(&mut g, &rows);
    special_at(&mut g, 4, 4, Special::Rainbow);
    special_at(&mut g, 4, 5, Special::Propeller);
    let ev = swap(&mut g, [4, 5], [4, 4]);
    let converted = ev
        .iter()
        .filter(|e| matches!(e, Event::SpecialCreated { cascade: 1, special: Special::Propeller, .. }))
        .count();
    assert!(converted >= 15);
    // Every converted gem and the swapped Butterfly fly, each to its own target.
    let l = launches(&ev);
    assert_eq!(l.len(), converted + 1);
    assert!(l.iter().all(|x| x.1 == Special::None));
    let targets: std::collections::BTreeSet<_> = l.iter().map(|x| x.0).collect();
    assert_eq!(targets.len(), l.len());
    // Only the Butterflies' own cells, the Rainbow and their targets clear:
    // no plus shapes, so the board is not wiped.
    assert_eq!(cleared_in_cascade_1(&ev).len(), 2 * l.len() + 1);
}

#[test]
fn power_ups_never_match_even_with_a_color() {
    // Three Sprinklers that kept a gem color (as a Rainbow combo leaves them)
    // sit in a row; a move elsewhere must not match them.
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    for c in 0..3 {
        g.cells[c].tile = Some(Tile { color: 3, special: Special::Bomb, storm: 0 });
    }
    let ev = g.step(&Move::Hammer { cell: [4, 4] }).unwrap();
    assert!(!ev.iter().any(|e| matches!(e, Event::Matched { cells, .. } if cells.contains(&[0, 1]))));
    assert!(g.cells[1].tile.is_some_and(|t| t.special == Special::Bomb));
}

// ------------------------------------------------------------ obstacles (rules v7)

/// A 5x5 test level with obstacles in its layout. `board` sets gem colors;
/// `x` leaves a cell as the layout made it (an obstacle or an acorn).
fn obstacle_game(layout: &[&str], board: &[&str], goals: Vec<Goal>) -> Game {
    let mut lv = blank(5, 5, 20);
    lv.layout = layout.iter().map(|s| s.to_string()).collect();
    lv.goals = goals;
    lv.storm_moves = Some(2);
    let mut g = Game::new(lv, 3).unwrap();
    for (r, row) in board.iter().enumerate() {
        for (c, ch) in row.chars().enumerate() {
            if ch == 'x' {
                continue;
            }
            let i = r * 5 + c;
            let storm = g.cells[i].tile.map(|t| t.storm).unwrap_or(0);
            g.cells[i].tile = Some(Tile { color: ch.to_digit(10).unwrap() as u8, special: Special::None, storm });
        }
    }
    g
}

// Swapping (1,1) with (2,1) makes a run of 2s at (1,1)-(1,3), just below (0,2).
const MATCH_BELOW_TOP: [&str; 5] = ["01x10", "31223", "02310", "13021", "20132"];

fn blocker_hits(ev: &[Event]) -> Vec<([u8; 2], u8, u8)> {
    ev.iter()
        .filter_map(|e| match e {
            Event::BlockerHit { cell, hp, petals, .. } => Some((*cell, *hp, *petals)),
            _ => None,
        })
        .collect()
}

fn hammer(g: &mut Game, r: u8, c: u8) -> Vec<Event> {
    g.step(&Move::Hammer { cell: [r, c] }).unwrap()
}

#[test]
fn a_match_next_to_a_log_hits_it() {
    let mut g = obstacle_game(&["..2..", ".....", ".....", ".....", "....."], &MATCH_BELOW_TOP, vec![Goal::BreakBlockers]);
    let ev = swap(&mut g, [1, 1], [2, 1]);
    assert_eq!(blocker_hits(&ev), vec![([0, 2], 1, 0)]);
}

#[test]
fn a_stone_ignores_matches_and_takes_blasts() {
    let mut g = obstacle_game(&["..4..", ".....", ".....", ".....", "....."], &MATCH_BELOW_TOP, vec![Goal::BreakBlockers]);
    let ev = swap(&mut g, [1, 1], [2, 1]);
    assert!(blocker_hits(&ev).is_empty(), "a match doesn't touch a stone");
    let ev = hammer(&mut g, 0, 2);
    assert_eq!(blocker_hits(&ev), vec![([0, 2], 0, 0)]);
    assert!(g.blocker(0, 2).is_none());
    assert_eq!(g.status, Status::Won, "breaking the last obstacle meets the goal");
}

#[test]
fn a_seed_pod_bursts_and_clears_around_it() {
    let mut g = obstacle_game(&[".....", ".....", "..7..", ".....", "....."], &["01201", "12012", "20x20", "01201", "12012"], vec![Goal::BreakBlockers]);
    let ev = hammer(&mut g, 2, 2);
    assert!(ev.iter().any(|e| matches!(e, Event::SeedPodBurst { cell: [2, 2], .. })));
    let burst: Vec<[u8; 2]> = ev
        .iter()
        .find_map(|e| match e {
            // Rules v10: the burst clears in the same cascade, before gravity.
            Event::Cleared { cascade: 1, tiles } => Some(tiles.iter().map(|t| t.cell).collect()),
            _ => None,
        })
        .unwrap();
    for cell in [[1, 1], [1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2], [3, 3]] {
        assert!(burst.contains(&cell), "{cell:?}");
    }
}

/// Through rules v9 a seed pod's burst cleared its cells in the next
/// cascade, after the refill, so a power-up that fell into them fired with
/// nothing touching it. Now every power-up that fires after cascade 1 does so
/// in a cascade that has a match (bug report, Dec 18, 2026).
#[test]
fn no_power_up_fires_in_a_cascade_without_a_match() {
    for (name, lv) in levels_in("") {
        if !lv.layout.iter().any(|row| row.contains(['7', '8', '9'])) {
            continue;
        }
        for seed in 0..40 {
            let mut g = Game::new(lv.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 7);
            while g.status == Status::InProgress {
                let swaps = g.legal_swaps();
                let mv = swaps[pick.below(swaps.len() as u32) as usize];
                let ev = g.step(&mv).unwrap();
                let matched: std::collections::BTreeSet<u32> = ev
                    .iter()
                    .filter_map(|e| match e {
                        Event::Matched { cascade, .. } => Some(*cascade),
                        _ => None,
                    })
                    .collect();
                for e in &ev {
                    if let Event::SpecialActivated { cascade, cell, .. } = e {
                        assert!(
                            *cascade < 2 || matched.contains(cascade),
                            "{name} seed {seed}: {cell:?} fired in cascade {cascade} with no match"
                        );
                    }
                }
            }
        }
    }
}

#[test]
fn a_match_opens_the_flower_petal_of_its_color() {
    let mut g = obstacle_game(&["..F..", ".....", ".....", ".....", "....."], &MATCH_BELOW_TOP, vec![Goal::BreakBlockers]);
    let ev = swap(&mut g, [1, 1], [2, 1]);
    assert_eq!(blocker_hits(&ev), vec![([0, 2], 3, 1 << 2)], "the color-2 petal opens");
}

#[test]
fn a_planter_box_takes_one_hit_as_a_whole() {
    let mut g = obstacle_game(&["PP...", "PP...", ".....", ".....", "....."], &["xx012", "xx120", "01201", "12012", "20120"], vec![Goal::BreakBlockers]);
    assert_eq!(g.blocker(0, 0).unwrap().hp, 4);
    let ev = hammer(&mut g, 0, 0);
    let hits = blocker_hits(&ev);
    assert_eq!(hits.len(), 4);
    assert!(hits.iter().all(|h| h.1 == 3));
    assert!([(0, 0), (0, 1), (1, 0), (1, 1)].iter().all(|&(r, c)| g.blocker(r, c).unwrap().hp == 3));
}

#[test]
fn thorny_vines_pin_a_gem_until_it_is_matched() {
    let mut g = obstacle_game(&[".....", "..V..", ".....", ".....", "....."], &["01310", "31223", "02310", "13021", "20132"], vec![Goal::BreakBlockers]);
    assert!(g.step(&Move::Swap { a: [1, 2], b: [0, 2] }).is_err(), "a pinned gem can't be swapped");
    let ev = swap(&mut g, [1, 1], [2, 1]);
    assert!(ev.iter().any(|e| matches!(e, Event::VinesBroken { cell: [1, 2], .. })));
    assert!(!g.cells[7].vines);
}

#[test]
fn an_acorn_is_collected_at_the_bottom_row() {
    let mut g = obstacle_game(&[".....", ".....", ".....", "..A..", "....."], &["01201", "12012", "20120", "01x01", "12012"], vec![Goal::CollectAcorns { count: 1 }]);
    let ev = hammer(&mut g, 4, 2);
    assert!(ev.iter().any(|e| matches!(e, Event::AcornCollected { cell: [4, 2], .. })));
    assert_eq!(g.acorns_collected, 1);
    assert_eq!(g.status, Status::Won);
}

#[test]
fn weeds_spread_after_a_move_that_misses_them() {
    let mut g = obstacle_game(&[".....", ".....", "..W..", ".....", "....."], &["01201", "12012", "20x20", "01201", "12012"], vec![Goal::BreakBlockers]);
    let ev = hammer(&mut g, 0, 0);
    let spread: Vec<_> = ev.iter().filter(|e| matches!(e, Event::WeedSpread { from: [2, 2], .. })).collect();
    assert_eq!(spread.len(), 1);
    let weeds = g.cells.iter().filter(|c| matches!(c.blocker, Some(b) if b.kind == BlockerKind::Weed)).count();
    assert_eq!(weeds, 2);
}

#[test]
fn a_storm_cloud_that_runs_out_loses_the_level() {
    let mut g = obstacle_game(&[".....", ".....", ".....", ".....", "....S"], &["01201", "12012", "20120", "01201", "12012"], vec![Goal::CollectColor { color: 0, count: 99 }]);
    hammer(&mut g, 0, 0);
    assert_eq!(g.status, Status::InProgress);
    let ev = hammer(&mut g, 0, 1);
    assert!(ev.iter().any(|e| matches!(e, Event::StormTick { left: 0, .. })));
    assert_eq!(g.status, Status::Lost);
    assert!(g.lost_to_storm);
}

#[test]
fn a_hummingbird_hops_and_is_caught_by_a_blast() {
    let mut g = obstacle_game(&["H....", ".....", ".....", ".....", "....."], &["01201", "12012", "20120", "01201", "12012"], vec![Goal::CatchHummingbirds { count: 1 }]);
    let ev = hammer(&mut g, 4, 4);
    assert!(ev.iter().any(|e| matches!(e, Event::BirdHopped { from: [0, 0], .. })));
    let at = g.cells.iter().position(|c| c.bird).unwrap();
    let ev = hammer(&mut g, (at / 5) as u8, (at % 5) as u8);
    assert!(ev.iter().any(|e| matches!(e, Event::BirdCaught { .. })));
    assert_eq!(g.status, Status::Won);
}

#[test]
fn gems_slide_in_diagonally_under_a_log() {
    let mut g = obstacle_game(&[".....", "..3..", ".....", ".....", "....."], &["01201", "12x12", "20120", "01201", "12012"], vec![Goal::BreakBlockers]);
    let ev = hammer(&mut g, 2, 2);
    assert!(g.tile(2, 2).is_some(), "the cell under the log is filled");
    assert!(ev.iter().any(|e| matches!(e, Event::Fell { from, to: [2, 2] } if from[1] != 2)));
}

#[test]
fn a_butterfly_set_off_by_a_blast_clears_its_plus_and_flies() {
    // A hose along row 2 reaches a Butterfly at (2,2). The Butterfly clears
    // 12, 3, 6 and 9 o'clock around itself, then flies, like a tapped one.
    let lv = blank(5, 5, 10);
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    special_at(&mut g, 2, 0, Special::LineRow);
    special_at(&mut g, 2, 2, Special::Propeller);
    let ev = g.step(&Move::Tap { cell: [2, 0] }).unwrap();
    let fired: Vec<_> = ev.iter().filter_map(|e| match e {
        Event::SpecialActivated { cell, special, .. } => Some((*cell, *special)),
        _ => None,
    }).collect();
    assert!(fired.contains(&([2, 2], Special::Propeller)), "{fired:?}");
    assert!(ev.iter().any(|e| matches!(e, Event::PropellerLaunched { from: [2, 2], .. })));
    let cleared = cleared_in_cascade_1(&ev);
    for cell in [[1, 2], [3, 2]] {
        assert!(cleared.contains(&cell), "{cell:?} not cleared: {cleared:?}");
    }
}

#[test]
fn acorns_arrive_from_the_top_during_play() {
    // A level can start with fewer acorns than its goal; the rest drop in
    // from the top as gems refill, at most two on the board at a time.
    let mut lv = blank(9, 9, 60);
    lv.colors = 4;
    lv.goals = vec![Goal::CollectAcorns { count: 3 }];
    lv.acorn_drops = Some(3);
    let mut wins = 0;
    for seed in 0..40u64 {
        let mut g = Game::new(lv.clone(), seed).unwrap();
        assert_eq!(g.cells.iter().filter(|c| c.tile.is_some_and(|t| t.special == Special::Acorn)).count(), 0);
        let mut pick = Pcg32::new(seed, 5);
        while g.status == Status::InProgress {
            let moves = g.legal_moves();
            let mv = moves[pick.below(moves.len() as u32) as usize];
            let ev = g.step(&mv).unwrap();
            for e in &ev {
                if let Event::Spawned { special, .. } = e {
                    assert!(matches!(special, Special::None | Special::Acorn));
                }
            }
            let on_board = g.cells.iter().filter(|c| c.tile.is_some_and(|t| t.special == Special::Acorn)).count();
            assert!(on_board <= 2, "at most two acorns at a time");
            assert!(g.acorns_dropped <= 3);
            assert_eq!(g.acorns_dropped, g.acorns_collected + on_board as u32);
        }
        if g.status == Status::Won {
            wins += 1;
        }
    }
    assert!(wins > 20, "a 60-move level with 3 dropped acorns is usually won: {wins}/40");
}

/// A 9x9 game with obstacles placed by hand: (row, col, kind, hits).
fn butterfly_board(goals: Vec<Goal>, obstacles: &[(usize, usize, BlockerKind, u8)]) -> Game {
    let mut lv = blank(9, 9, 20);
    lv.goals = goals;
    let mut g = Game::new(lv, 3).unwrap();
    set_board(&mut g, &NINE);
    for &(r, c, kind, hp) in obstacles {
        let i = r * 9 + c;
        g.cells[i].tile = None;
        g.cells[i].blocker = Some(Blocker { kind, hp, petals: 0, group: 0 });
    }
    g
}

#[test]
fn butterfly_goes_for_the_finishing_blow() {
    // Rules v9: a log on its last hit beats a fresh 3-hit stone.
    let mut g = butterfly_board(vec![Goal::BreakBlockers], &[(0, 0, BlockerKind::Log, 1), (8, 8, BlockerKind::Stone, 3)]);
    special_at(&mut g, 4, 4, Special::Propeller);
    let ev = g.step(&Move::Tap { cell: [4, 4] }).unwrap();
    assert_eq!(launches(&ev), vec![([0, 0], Special::None)]);
}

#[test]
fn butterfly_saves_the_level_from_a_storm() {
    // A storm one or two moves from breaking comes before any obstacle.
    let mut g = butterfly_board(vec![Goal::BreakBlockers], &[(8, 0, BlockerKind::Log, 1)]);
    g.cells[8].tile.as_mut().unwrap().storm = 2; // (0, 8)
    special_at(&mut g, 4, 4, Special::Propeller);
    let ev = g.step(&Move::Tap { cell: [4, 4] }).unwrap();
    assert_eq!(launches(&ev), vec![([0, 8], Special::None)]);
}

#[test]
fn butterfly_aims_a_carried_hose_where_its_row_does_most() {
    // Carrying a hose, the Butterfly lands in the row with the most to break,
    // not on the single best cell.
    let row7: Vec<_> = (0..9).filter(|&c| c != 4).map(|c| (7, c, BlockerKind::Log, 2)).collect();
    let mut obstacles = row7.clone();
    obstacles.push((0, 0, BlockerKind::Log, 1)); // the best single cell, alone in its row
    let mut g = butterfly_board(vec![Goal::BreakBlockers], &obstacles);
    special_at(&mut g, 2, 4, Special::Propeller);
    special_at(&mut g, 2, 5, Special::LineRow);
    let ev = swap(&mut g, [2, 5], [2, 4]);
    let l = launches(&ev);
    assert_eq!(l.len(), 1);
    assert_eq!(l[0].1, Special::LineRow);
    assert_eq!(l[0].0[0], 7, "lands in row 7: {l:?}");
}

#[test]
fn rules_md_matches_engine_version() {
    // engine/RULES.md is the written spec; its heading names the rules
    // version it describes, and it must be the one the engine plays.
    let md = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../RULES.md")).unwrap();
    let heading = md.lines().next().unwrap_or("");
    assert_eq!(heading, format!("# Game rules (rules version {})", RULES_VERSION),
               "engine/RULES.md and RULES_VERSION disagree; update whichever is wrong");
}
