# makefun-maze-blitz

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bmbngn/makefun-maze-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bmbngn/makefun-maze-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**:
given a batch of up to 64 grid mazes (each up to 120x120), write the minimum
number of 4-directional steps from `S` to `E` per maze, or `-1` if unreachable.
The program reads `/input/<id>.in` and writes `/output/<id>.out` (with a
stdin/stdout fallback for local testing).

## How it works

- **Bitboard BFS.** The whole input is translated once, in C, to `0`/`1`
  bytes (open cells `1`; walls *and* each row's LF `0`). `int(block, 2)`
  turns a maze into a big-integer bitboard with row stride `C+1`, so the LF
  column is a built-in wall column and left/right shifts can never wrap
  into the neighbouring row — no column masks needed. One BFS layer is a
  handful of big-int shifts/ors/ands in C over the whole grid at once.
- **Bidirectional, smaller frontier first.** Both ends are searched,
  always expanding the frontier with fewer cells (`bit_count` is a C scan),
  so mazes where `S` or `E` is shut in a small pocket finish after
  exploring only the pocket. The visited sets are disjoint before every
  expansion, so the first layer that touches the other side gives the exact
  distance `da + db + 1`, however unbalanced the frontiers were.
- **Corridor fallback.** Bitboard layers cost O(grid bits) each, which
  loses on serpentine/perfect mazes where a layer covers one or two cells
  but there are thousands of layers. If the first dozen expansions cover
  fewer cells per layer than the break-even width for the grid size, the
  maze restarts with a flat-index bidirectional cell BFS (wall rows padded
  top and bottom, so neighbour checks need no bounds tests).
- `os._exit(0)` after the single unbuffered write skips interpreter
  teardown, which is part of the timed run.

## Verification

- All three kit examples (`ex1-brief`, `ex2-edges`, `p1-practice`) match
  the reference outputs exactly.
- Fuzzed against a naive deque BFS on 300 random mazes (sizes 2-30, wall
  densities 0-60%, including unreachable exits): all answers match.
- Edge cases covered by the kit's edge example and the fuzz: 2x2 mazes,
  `S` adjacent to `E`, boxed-in `S`, diagonal-only `E`, 2x120 and 120x2
  corridors, serpentine 120x120 (answer 7140, via the cell-BFS fallback),
  perfect maze 119x119.

## Measured time

Local machine, Python 3.12, CPU time of the whole process (interpreter
start included), minimum of 15 runs: **~46 ms on the kit practice test**
(40 mazes, 215 KB input), of which ~25 ms is bare interpreter startup on
this machine. The grader runs Python 3.13.
