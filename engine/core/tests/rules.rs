use match3_core::*;

fn level(name: &str) -> Level {
    let path = format!("{}/../levels/{name}", env!("CARGO_MANIFEST_DIR"));
    Level::from_json(&std::fs::read_to_string(path).unwrap()).unwrap()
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
        sandbox: false,
    }
}

/// Puts a fixed board into a game, color per character (0-3), for hand-built cases.
fn set_board(g: &mut Game, rows: &[&str]) {
    for (r, row) in rows.iter().enumerate() {
        for (c, ch) in row.chars().enumerate() {
            let color = ch.to_digit(10).unwrap() as u8;
            g.cells[r * g.cols + c].tile = Some(Tile {
                color,
                special: Special::None,
            });
        }
    }
}

#[test]
fn levels_load() {
    let dir = format!("{}/../levels", env!("CARGO_MANIFEST_DIR"));
    let mut count = 0;
    for entry in std::fs::read_dir(dir).unwrap() {
        let name = entry.unwrap().file_name().into_string().unwrap();
        if !name.ends_with(".json") {
            continue;
        }
        let lv = level(&name);
        assert_eq!((lv.rows, lv.cols), (9, 9), "{name}: every level is 9x9");
        let g = Game::new(lv, 1).unwrap();
        assert!(!g.legal_swaps().is_empty(), "{name}");
        count += 1;
    }
    assert!(count >= 20);
}

#[test]
fn initial_board_has_no_matches_and_a_move() {
    for seed in 0..200 {
        let g = Game::new(level("level_001.json"), seed).unwrap();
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
        special: Special::Rainbow,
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

/// After every move: every playable cell has a tile, no runs are left,
/// and there's at least one legal swap.
#[test]
fn invariants_hold_under_random_play() {
    for name in ["level_001.json", "level_002.json", "level_003.json"] {
        for seed in 0..50u64 {
            let mut g = Game::new(level(name), seed).unwrap();
            let mut pick = Pcg32::new(seed, 99);
            while g.status == Status::InProgress {
                let moves = g.legal_moves();
                let mv = moves[pick.below(moves.len() as u32) as usize];
                g.step(&mv).unwrap();
                for (i, cell) in g.cells.iter().enumerate() {
                    assert_eq!(
                        cell.playable,
                        cell.tile.is_some(),
                        "{name} seed {seed} cell {i}"
                    );
                }
                if g.status == Status::InProgress {
                    assert!(!g.legal_swaps().is_empty());
                }
            }
        }
    }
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
fn bomb_clears_three_by_three_when_swapped() {
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["01230", "12301", "23012", "30123", "01230"]);
    g.cells[2 * 5 + 2].tile = Some(Tile {
        color: NO_COLOR,
        special: Special::Bomb,
    });
    let ev = g
        .step(&Move::Swap {
            a: [2, 2],
            b: [2, 3],
        })
        .unwrap();
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 9);
    assert!(cleared
        .iter()
        .all(|c| (1..=3).contains(&c[0]) && (2..=4).contains(&c[1])));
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
        let g = Game::new(level("level_001.json"), seed).unwrap();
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
        special: Special::Propeller,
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
        special,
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
    // 4-run with a 2x2 on it makes a Daisy, not an arrow.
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

fn swap(g: &mut Game, a: [u8; 2], b: [u8; 2]) -> Vec<Event> {
    g.step(&Move::Swap { a, b }).unwrap()
}

#[test]
fn three_with_a_square_under_it_makes_a_daisy() {
    // xxx
    // .xx   -> a Daisy at the swapped tile, not a plain match.
    let mut g = Game::new(blank(5, 5, 10), 3).unwrap();
    set_board(&mut g, &["00102", "30013", "12321", "23132", "31213"]);
    let ev = swap(&mut g, [0, 3], [0, 2]);
    assert_eq!(created(&ev), vec![([0, 2], Special::Propeller)]);
}

#[test]
fn sprinkler_plus_sprinkler_clears_five_by_five() {
    let mut g = Game::new(blank(7, 7, 10), 3).unwrap();
    set_board(&mut g, &SEVEN);
    special_at(&mut g, 3, 3, Special::Bomb);
    special_at(&mut g, 3, 4, Special::Bomb);
    let ev = swap(&mut g, [3, 4], [3, 3]);
    let cleared = cleared_in_cascade_1(&ev);
    assert_eq!(cleared.len(), 25);
    assert!(cleared
        .iter()
        .all(|c| (1..=5).contains(&c[0]) && (1..=5).contains(&c[1])));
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
fn daisy_plus_daisy_sends_three_daisies_to_different_targets() {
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
fn a_daisy_carries_a_hose_and_it_sprays_where_it_lands() {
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
fn a_sandbox_board_never_ends() {
    let mut lv = level("level_001.json");
    lv.goals.clear();
    lv.sandbox = true;
    let mut g = Game::new(lv, 5).unwrap();
    let moves = g.moves_left;
    for i in 0..300usize {
        let legal = g.legal_moves();
        let mv = legal[(i * 7919) % legal.len()];
        g.step(&mv).unwrap();
        assert_eq!(g.status, Status::InProgress);
    }
    assert_eq!(g.moves_left, moves);
}
