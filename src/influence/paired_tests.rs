//! Independent coordinate witnesses. Pure line algebra includes missing kings,
//! arbitrary piece counts and absent source occupancy; it does not widen runtime
//! coherent admission. Four-state mixtures are exhaustive with <=3 occupied
//! targets; binary paired-attack occupancy is exhaustive without that bound.
use super::*;
use crate::types::{Piece, PieceKind};

const STEPS: [(i8,i8);8] = [(1,1),(-1,-1),(-1,1),(1,-1),(0,1),(0,-1),(1,0),(-1,0)];
fn targets(source: Square, pair: usize) -> Vec<Square> {
    let mut result=Vec::new();
    for &(df,dr) in &STEPS[2*pair..2*pair+2] {
        let mut cursor=source;
        while let Some(next)=cursor.offset(df,dr) {result.push(next);cursor=next;}
    }
    result
}
fn literal_attacks(source: Square, pair: usize, blockers: u64) -> u64 {
    let mut result=0;
    for &(df,dr) in &STEPS[2*pair..2*pair+2] {
        let mut cursor=source;
        while let Some(next)=cursor.offset(df,dr) {
            let bit=1u64<<next.0;result|=bit;
            if blockers&bit!=0 {break;}
            cursor=next;
        }
    }
    result
}
fn literal_masks(board: &[Piece;64], side: Color, source: Square, pair: usize) -> (u64,u64) {
    let (mut normal,mut weak)=(0,0);
    for &(df,dr) in &STEPS[2*pair..2*pair+2] {
        let mut cursor=source;let mut weakened=false;
        while let Some(next)=cursor.offset(df,dr) {
            if weakened {weak|=1u64<<next.0;} else {normal|=1u64<<next.0;}
            let piece=board[next.0 as usize];cursor=next;
            if piece.is_empty() {continue;}
            let own=piece.color()==side;let kind=piece.kind();
            if !own&&kind==PieceKind::King {continue;}
            if own&&kind==PieceKind::Queen {weakened=true;continue;}
            if own&&((pair<2&&kind==PieceKind::Bishop)||(pair>=2&&kind==PieceKind::Rook)) {continue;}
            if own&&kind==PieceKind::Pawn&&pair<2&&dr==if side==Color::White {1}else{-1} {
                if let Some(extra)=next.offset(df,dr) {
                    if weakened {weak|=1u64<<extra.0;} else {normal|=1u64<<extra.0;}
                }
            }
            break;
        }
    }
    (normal,weak)
}
fn planes(board: &[Piece;64]) -> [u64;4] {
    let mut result=[0;4];
    for (square,piece) in board.iter().enumerate() {
        for (bit,plane) in result.iter_mut().enumerate() {
            if piece.0&(1<<bit)!=0 {*plane|=1u64<<square;}
        }
    }
    result
}

#[test]
fn paired_line_attacks_exhaust_all_occupancies_and_bounded_four_state_mixtures() {
    assert_eq!(std::mem::size_of_val(&RANK_PAIR_ATTACKS),2048);
    for source in 0..64 {for pair in 0..4 {
        let source=Square(source);let squares=targets(source,pair);
        let line=squares.iter().fold(0u64,|mask,s|mask|(1u64<<s.0));
        for state in 0..(1usize<<squares.len()) {
            let blockers=squares.iter().enumerate().fold(0u64,|mask,(i,s)|mask|(((state>>i&1)as u64)<<s.0));
            let expected=literal_attacks(source,pair,blockers);
            for source_present in [0,1u64<<source.0] {
                let (rays, _) = influence_rays(source);
                assert_eq!(paired_attacks(blockers | source_present, source, rays[2 * pair], rays[2 * pair + 1], pair == 3), expected);
            }
        }
        for side in [Color::White,Color::Black] {
            for mut state in 0..4usize.pow(squares.len() as u32) {
                let mut board=[Piece::EMPTY;64];let mut occupied=0;
                for square in &squares {
                    let piece=match state&3 {
                        0=>Piece::EMPTY,
                        1=>Piece::new(side.opponent(),PieceKind::Knight), // Opaque.
                        2=>Piece::new(side,PieceKind::Queen), // Transparent and weakening.
                        _=>Piece::new(side,PieceKind::Pawn), // Opaque with forward extension.
                    };
                    occupied+=usize::from(!piece.is_empty());board[square.0 as usize]=piece;state>>=2;
                }
                if occupied>3 {continue;}
                let expected=literal_masks(&board,side,source,pair);
                // Source occupancy/own-queen membership must never stop its rays.
                for source_piece in [Piece::EMPTY,Piece::new(side,PieceKind::Queen)] {
                    board[source.0 as usize]=source_piece;
                    let actual=slider_masks::<4>(&planes(&board),side,source);
                    assert_eq!((actual.0&line,actual.1&line),expected);
                    assert_eq!(actual.0&actual.1,0);
                    assert_eq!((actual.0|actual.1)&(1u64<<source.0),0);
                }
            }
        }
    }}
}

#[test]
fn paired_complete_maps_match_scalar_with_wrap_xrays_and_pawn_queen_order() {
    // The complete-map oracle is the unchanged scalar Influence::build, which
    // walks mailbox coordinates and adds each physical source independently.
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "r3k2r/ppp2ppp/2npbn2/3qp3/3PP3/2N1BN2/PPP2PPP/R2Q1RK1 b kq - 0 10",
        "7k/8/3N1N2/2N3N1/8/2NP1PN1/3N1N2/K7 w - - 0 1",
        "B6k/8/3N1N2/2N3N1/8/2NP1PN1/3N1N2/K7 w - - 0 1",
        "k7/3n1n2/2np1pn1/8/2n3n1/3n1n2/8/7K b - - 0 1",
        "k7/3n1n2/2np1pn1/8/2n3n1/3n1n2/8/b6K b - - 0 1",
        // Queen before the stopping pawn: pawn and its extra square weaken.
        "7k/8/8/8/5r2/4P3/3Q4/K1B5 w - - 0 1",
        "5b1k/4q3/3p4/2R5/8/8/8/K7 b - - 0 1",
        // A queen ON the added square remains included, with no continuation.
        "7k/8/8/8/5Q2/4P3/8/K1B5 w - - 0 1",
        "7k/8/8/8/8/8/8/KQR1R1R1 w - - 0 1",
        "k7/8/8/8/8/8/8/q1r1r1RK b - - 0 1",
    ] {
        let p=Position::from_fen(fen).unwrap();p.validate().unwrap();
        for p in [p,p.null_child()] {assert_eq!(build(&p),Influence::build(&p));}
    }
    let wrap=Position::from_fen("7k/8/3N1N2/2N3N1/8/2NP1PN1/3N1N2/K7 w - - 0 1").unwrap();
    assert_eq!(build(&wrap).code(Color::White,Square::parse("e4").unwrap()),0);
    let slider=Position::from_fen("B6k/8/3N1N2/2N3N1/8/2NP1PN1/3N1N2/K7 w - - 0 1").unwrap();
    assert_eq!(build(&slider).code(Color::White,Square::parse("e4").unwrap()),16);
}
