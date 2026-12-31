//! An entire pseudo-legal axis is contiguous once its source is added back.
//! Encode both outward runs in one of 36 small displacement templates.
use super::*;
use crate::attacks::influence_rays;
use crate::influence::paired_attacks;

mod leaps;

static OFFSETS: [[[u16; 8]; 64]; 4] = {
    let mut rows = [[[0; 8]; 64]; 4];
    let mut pair = 0;
    while pair < 4 {
        let step = [9, 7, 8, 1][pair] * 64u16;
        let mut lengths = 0;
        while lengths < 64 {
            let high = lengths >> 3;
            let low = lengths & 7;
            if high + low <= 7 {
                let mut i = 0;
                while i < high {
                    rows[pair][lengths][i] = (i as u16 + 1) * step;
                    i += 1;
                }
                while i < high + low {
                    rows[pair][lengths][i] = 0u16.wrapping_sub(((i - high) as u16 + 1) * step);
                    i += 1;
                }
            }
            lengths += 1;
        }
        pair += 1;
    }
    rows
};

#[inline(always)]
fn emit<const PAIR: usize>(from: Square, occupied: u64, forbidden: u64, list: &mut MoveList) {
    let (r, _) = influence_rays(from);
    let visible = paired_attacks(occupied, from, r[2 * PAIR], r[2 * PAIR + 1], PAIR == 3);
    let interval = (visible & !forbidden) | (1u64 << from.0);
    let shift = if PAIR == 3 { 0 } else { 3 };
    let first = interval.trailing_zeros() >> shift;
    let last = (63 - interval.leading_zeros()) >> shift;
    let center = (from.0 as u32) >> shift;
    let forward = last - center;
    let backward = center - first;
    debug_assert!(forward + backward <= 7);
    append_axis::<PAIR>(from, forward, backward, list);
}

#[inline(always)]
fn append_axis<const PAIR: usize>(from: Square, forward: u32, backward: u32, list: &mut MoveList) {
    let lengths = ((forward << 3) | backward) as usize;
    let offsets = &OFFSETS[PAIR][lengths & 63];
    append_template(from, offsets, (forward + backward) as usize, list);
}

// An ordinary move encodes from | (to << 6). Adding source * 65
// adjusts both fields. Only the first count slots become live moves.
#[inline(always)]
fn append_template(from: Square, offsets: &[u16; 8], count: usize, list: &mut MoveList) {
    debug_assert!(count <= 8);
    let base = 65 * u16::from(from.0);
    let dst = &mut list.moves[list.len..list.len + 8];
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    {
        use core::arch::wasm32::{i16x8_add, i16x8_splat, v128_load, v128_store};
        // SAFETY: offsets contains eight initialized u16s. The checked
        // destination slice has eight exclusive transparent Move(u16)
        // slots. Each unaligned access covers exactly these 16 bytes.
        unsafe {
            let delta = v128_load(offsets.as_ptr().cast());
            let moves = i16x8_add(i16x8_splat(base as i16), delta);
            v128_store(dst.as_mut_ptr().cast(), moves);
        }
    }
    #[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
    for i in 0..8 {
        dst[i] = Move(base.wrapping_add(offsets[i]));
    }
    list.len += count;
}

#[inline(always)]
fn sliders<const D: bool, const O: bool>(
    p: &Position,
    occupied: u64,
    excluded: u64,
    list: &mut MoveList,
    kind: PieceKind,
) {
    for &from in p.piece_squares(p.side, kind) {
        if D {
            emit::<0>(from, occupied, excluded, list);
            emit::<1>(from, occupied, excluded, list);
        }
        if O {
            emit::<2>(from, occupied, excluded, list);
            emit::<3>(from, occupied, excluded, list);
        }
    }
}
// Validated positions have at most 15 nonkings. Even a promoting pawn
// contributes at most 12 ordinary-inventory entries, and a queen at most
// 27. Allow both EP and both castle prefixes. The final eight slots cover
// the widest speculative store or the king suffix, which reuse the tail.
const _: () = assert!(2 + 2 + 15 * 27 + 8 <= MOVE_CAPACITY);

/// Private full search scratch only. Each speculative write starts at
/// list.len, and only the legal prefix is committed or read by consumers.
pub(super) fn pieces(position: &Position, list: &mut MoveList, safety: &GenerationSafety) {
    debug_assert!(position.validate().is_ok() && !safety.checked);
    let start = list.len;
    let [a, b, c, black] = *position.attack_planes();
    let occupied = a | b | c;
    let kings = !a & b & c;
    let own = if position.side == Color::White {
        occupied ^ black
    } else {
        black
    };
    let excluded = own | kings;
    for &from in position.piece_squares(position.side, PieceKind::Knight) {
        let mask = crate::attacks::influence_knight_targets(from) & !excluded;
        leaps::append::<true>(from, mask, list);
    }
    sliders::<true, false>(position, occupied, excluded, list, PieceKind::Bishop);
    sliders::<false, true>(position, occupied, excluded, list, PieceKind::Rook);
    sliders::<true, true>(position, occupied, excluded, list, PieceKind::Queen);
    // Pawn legality and special moves are already settled in the prefix.
    // Only pieces with a non-pawn tag can require a second pass here.
    if safety.pinned & (b | c) != 0 {
        filter_pins(position, list, safety, start);
    }
}

/// Keep chronological order, including legal moves along the pin. The
/// ordinary predicate passes unpinned pieces and projects pinned moves.
#[inline(never)]
fn filter_pins(
    position: &Position,
    list: &mut MoveList,
    safety: &GenerationSafety,
    start: usize,
) {
    let mut dst = start;
    for i in start..list.len {
        let movement = list.moves[i];
        if safety.accepts(position, movement) {
            list.moves[dst] = movement;
            dst += 1;
        }
    }
    list.len = dst;
}

/// Only committed destinations are passed to the ordered leap emitter.
#[inline]
pub(super) fn king(position: &Position, from: Square, list: &mut MoveList) {
    let safe = position.attack_view().legal_king_steps(from, position.side);
    leaps::append::<false>(from, safe, list);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_axis_matches_consecutive_rays() {
        let mut list = MoveList::new();
        for from in 0..64 {
            for pair in 0..4 {
                let rays = &ATTACK_RAYS.0[from as usize][pair * 2..pair * 2 + 2];
                let mut axis = 0u64;
                let n = rays[0].len + rays[1].len;
                for ray in rays {
                    for &t in &ray.squares[..ray.len as usize] {
                        axis |= 1u64 << t;
                    }
                }
                for mut digits in 0..3u32.pow(n as u32) {
                    let mut occupied = !axis;
                    let mut forbidden = !axis;
                    let mut expected = [Move::NONE; 7];
                    let mut count = 0;
                    for ray in rays {
                        let mut open = true;
                        for &t in &ray.squares[..ray.len as usize] {
                            let class = digits % 3;
                            digits /= 3;
                            if class > 0 {
                                occupied |= 1u64 << t;
                            }
                            if class == 2 {
                                forbidden |= 1u64 << t;
                            }
                            if open && class != 2 {
                                expected[count] =
                                    Move::new(Square(from), Square(t), MoveKind::Ordinary);
                                count += 1;
                            }
                            open &= class == 0;
                        }
                    }
                    list.clear();
                    match pair {
                        0 => emit::<0>(Square(from), occupied, forbidden, &mut list),
                        1 => emit::<1>(Square(from), occupied, forbidden, &mut list),
                        2 => emit::<2>(Square(from), occupied, forbidden, &mut list),
                        _ => emit::<3>(Square(from), occupied, forbidden, &mut list),
                    }
                    assert_eq!(list.as_slice(), &expected[..count]);
                }
            }
        }
    }
    fn generate_search(position: &Position, list: &mut MoveList, coherent: bool) {
        if coherent {
            generate_known(position, list, in_check(position, position.side));
        } else {
            generate_legal(position, list);
        }
    }

    #[test]
    fn reuse_after_pins_exposes_only_committed_king_moves() {
        let mut reused = MoveList::new();
        reused.moves.fill(Move(0xffff));
        reused.len = reused.moves.len();
        for (index, fen) in [
            "4r2k/8/8/8/8/8/4R3/4K3 w - - 0 1",
            "7k/6Q1/5K2/8/8/8/8/8 b - - 0 1",
            "7k/6Q1/8/8/8/8/8/K7 b - - 0 1",
        ]
        .into_iter()
        .enumerate()
        {
            let p = Position::from_fen(fen).unwrap();
            p.validate().unwrap();
            let mut reference = MoveList::new();
            generate_legal(&p, &mut reference);
            generate_search(&p, &mut reused, true);
            assert_eq!(reused.as_slice(), reference.as_slice());
            if index == 0 {
                assert!(reused.len > 2);
            } else {
                assert_eq!(reused.len, index - 1);
            }
        }
    }

    fn compare(position: &Position) {
        position.validate().unwrap();
        let mut packed = MoveList::new();
        let mut scalar = MoveList::new();
        generate_search(position, &mut packed, true);
        generate_legal(position, &mut scalar);
        assert_eq!(packed.as_slice(), scalar.as_slice(), "{position:?}");
    }

    #[test]
    fn dense_and_reordered_lists_and_special_prefixes() {
        for fen in [
            "4k3/8/8/2PpP3/8/8/PP1P1PPP/R3K2R w KQ d6 0 1",
            "7k/Q1Q1Q1Q1/1Q1Q1Q1Q/Q1Q1Q1Q1/1Q1Q1Q2/8/8/K7 w - - 0 1",
            "7k/8/8/3q1q2/q1b1r1b1/1n1n1n1n/1r4r1/K7 b - - 0 1",
            "r3k2r/8/8/2PnP3/8/8/8/R3K2R w KQkq d6 0 1",
            "3n1n1k/4P3/8/8/8/8/8/K1NQQ1RR w - - 0 1",
            "7k/8/8/8/8/8/3rP3/K2R4 w - d3 0 1",
        ] {
            let mut position = Position::from_fen(fen).unwrap();
            compare(&position);
            // Self-consistent source lists need not be sorted by square.
            let side = position.side.index();
            let mut start = 0;
            for count in position.counts[side] {
                let end = start + count as usize;
                position.squares[side][start..end].reverse();
                start = end;
            }
            compare(&position);
        }
    }

    #[test]
    fn pinned_slider_leaper_and_pawn_keep_order_and_special_prefix() {
        for fen in [
            "k3r3/8/8/8/8/4R3/8/RN2K2R w - - 0 1",
            "4k3/8/2n5/8/B7/8/8/7K b - - 0 1",
            "k7/1b6/8/3Q4/4KB1r/8/8/8 w - - 0 1",
            "4r2k/8/8/2PpP3/8/8/8/R3K2R w KQ d6 0 1",
            "4r2k/P7/8/8/8/4N3/8/2N1K2R w K - 0 1",
        ] {
            let mut p = Position::from_fen(fen).unwrap();
            assert!(!in_check(&p, p.side), "{fen}");
            let king = p.piece_squares(p.side, PieceKind::King)[0];
            assert_ne!(p.attack_view().absolute_pins(king, p.side), 0, "{fen}");
            compare(&p);
            let side = p.side.index();
            let mut start = 0;
            for count in p.counts[side] {
                let end = start + count as usize;
                p.squares[side][start..end].reverse();
                start = end;
            }
            compare(&p);
        }
    }

    #[test]
    fn stale_planes_do_not_drive_slider_targets() {
        let mut pos = Position::from_fen("7k/8/8/8/8/8/8/R3K3 w - - 0 1").unwrap();
        let mut search = crate::engine::Search::<false>::new(&pos);
        search.bind_geometry_permission(&pos);
        assert!(search.geometry_permission());
        let a3 = Square::parse("a3").unwrap();
        pos.board[a3.0 as usize] = Piece::new(Color::White, PieceKind::Bishop);
        search.bind_geometry_permission(&pos);
        assert!(!search.geometry_permission());
        let mut list = MoveList::new();
        generate_search(&pos, &mut list, search.geometry_permission());
        let mut scalar = MoveList::new();
        generate_legal(&pos, &mut scalar);
        assert_eq!(list.as_slice(), scalar.as_slice());
        assert!(!list.as_slice().iter().any(|m| m.to() == a3));
    }

    #[test]
    fn search_and_scalar_agree_over_playouts() {
        let mut state = 718281828u64;
        let mut a = MoveList::new();
        let mut b = MoveList::new();
        for _ in 0..128 {
            let mut pos =
                Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
                    .unwrap();
            for _ in 0..150 {
                generate_legal(&pos, &mut a);
                generate_search(&pos, &mut b, true);
                assert_eq!(a.as_slice(), b.as_slice(), "{pos:?}");
                if a.len == 0 {
                    break;
                }
                state ^= state << 13;
                state ^= state >> 7;
                state ^= state << 17;
                pos = pos.played_unchecked(a.moves[state as usize % a.len]);
            }
        }
    }
}

#[test]
fn stale_list_tail_revokes_native_king_lookup() {
    let mut p = Position::from_fen("r6k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
    let mut search = crate::engine::Search::<false>::new(&p);
    search.bind_geometry_permission(&p);
    assert!(search.geometry_permission());
    let mut expected = MoveList::new();
    generate_legal(&p, &mut expected);
    // No live list, mailbox or plane changes. A sentinel-based lookup
    // would now find b1 instead of the checked king on a1.
    p.squares[Color::White.index()][1] = Square::parse("b1").unwrap();
    search.bind_geometry_permission(&p);
    let coherent = search.geometry_permission();
    assert!(!coherent);
    assert_eq!(p.king_for_search(Color::White, coherent), Square(0));
    assert!(in_check_for_search(&p, coherent));
    let mut observed = MoveList::new();
    generate_legal(&p, &mut observed);
    assert_eq!(observed.as_slice(), expected.as_slice());
}
