# APEX-Z changelog

The engine version is in the header of `Apex-Z.zmy`, the UCI name (`id name`), the console banner, `README.md` and `docs/APEX-Z.md`; `tests/test_versions.py` fails when they disagree. Built with the Zoomy compiler (github.com/TKS-3755/Zoomy).

## APEX-Z 7.5

The threat terms (pieces attacked by pawns or left hanging, Features bit 134217728) are on by default: +13 +- 11 Elo over 2400 games (two fastchess runs, 20k nodes, base 7.2). Re-tested the same way and left off: ProbCut (-11 +- 16), tempo bonus (-25 +- 22), v8 evaluation terms (-5.5 +- 16). Default Features 13537892368335.

## APEX-Z 7.2

Four search fixes, found by an audit of the search and tested one at a time with fastchess (balanced openings, 20k nodes per move, 1 thread, SPRT [0, 12] Elo), then together. Default `Features` is now 13537758150607.

* Captures that give up a bigger piece for a smaller one are demoted only when SEE says the exchange loses (bit 2^36): +47 +- 27.
* The transposition table is probed and stored at depth 1 (2^38): +25 +- 19.
* Reverse futility pruning to depth 8, margin 85, +40 when the evaluation is rising (2^42): +30 +- 21.
* Late move pruning halves its move count when the evaluation is not rising (2^43): +25 +- 18.
* All four together: +68 +- 32 at 20k nodes; see `SEARCH-ROADMAP.md` for the rejected experiments and the 80k-node check.
* Killer moves are private to each search thread (they were shared by the helper threads); UCI option numbers may have 16 digits.

## APEX-Z 7.1

Static exchange evaluation (SEE) prunes losing captures and late losing captures are reduced: +45 +- 39 Elo over 200 games, on by default.

Since 7.1, in the source but off by default (UCI `Features`, see the header of `Apex-Z.zmy`): `go nodes N`, pawn hash, correction history, node-type reductions, eval trend, self-calibrating reductions. None of the first group measured stronger at 20k nodes; see `SEARCH-ROADMAP.md` for the log.

## APEX-Z 7.0

Optional NNUE (HalfKAv2). Not measurably stronger than 6.2, so off by default. `Features` 1048576 lifts the 22 ply limit to 60; 2097152 is a modern pruning set (neither measured stronger, both off).

## APEX-Z 6.x

6.0: tapered evaluation, safe mobility, king safety, pawn cache; two-entry TT buckets with ageing and a `Hash` option; history with gravity, continuation and capture history; staged move generation; singular extensions with multi-cut and double extensions; PV-stability and node-based time control; automatic depth (14 / 13 / 17 plies); optional PEXT tables.

## APEX-Z 2.1 to 5

2.1 rewrite on Zoomy 5.1 (loops, functions, recursion); 3.0 real search (iterative deepening, aspiration windows, PVS, TT, null move, LMR/LMP, futility, razoring, check extensions, quiescence, killers and history); 3.1 richer evaluation, mate-distance pruning, internal iterative reduction; 4 UCI and Polyglot books; 5 magic bitboards.
