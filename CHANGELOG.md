# APEX-Z changelog

The engine version is in the header of `Apex-Z.zmy`, the UCI name (`id name`), the console banner, `README.md` and `docs/APEX-Z.md`; `tests/test_versions.py` fails when they disagree. Built with the Zoomy compiler (github.com/TKS-3755/Zoomy).

## APEX-Z 7.5

Fixes from a code review, same version (checked against the build before: 220 games at 80 ms, 64 +70 =86 -, about -35 +- 40 Elo, so no measurable change, and two head-to-head runs of single changes came out level):

* `go infinite` (and `go ponder`) run until the GUI sends `stop` (`ponderhit` also stops), `quit` ends the program, `isready` is answered during the search, and a search that reaches its depth limit waits for `stop`; the book is not used for them. This needs the new statement `read the waiting input into n` of Zoomy 8.9. Fixed-depth, node and timed searches do not look at the input, so piped batches of commands behave as before.
* The transposition table replacement read the entry's age from the wrong digit, so almost every entry looked old and the deeper entry of a bucket was overwritten. It now reads the age correctly (divisor 4194304).
* Zobrist keys are 56 bits instead of 31 (two draws of the generator per key), and the en passant term is scaled to match. This leaves far more bits for verifying a table hit.
* After a tablebase probe in the search the NNUE accumulator pointer is pointed back at the current ply; before, the next evaluation could read a stale accumulator when both were on.
* Tablebase probes in the search only run at plies up to 22, because they borrow the undo and move arrays from ply 24 up and would overwrite a live search path with `Features` 2^20.
* A repetition of a game position is found through all reversible plies of the game (up to 99), not only the last 8.
* `ucinewgame` clears the transposition table, history, counter moves, continuation and capture history, correction history and the pawn cache. `setoption Features` clears the pawn cache.

Found by reading the whole search again and comparing it with Ethereal, Weiss and Sirius; every change was a Features bit first and tested against the version before it (fastchess, 20k nodes per move, UHO openings, SPRT [0, 12]):

* Quiescence search reads the transposition table (bit 2^47): +27 +- 20, accepted.
* Quiescence search writes depth-0 entries, never over a deeper one (bit 2^49): +24 +- 18, accepted.
* Aspiration windows start at 25 and widen 50, 100, 200 before the full window, instead of 60 and then the full window (bit 2^51): +22 +- 17, accepted.
* The fifty-move rule (bit 2^48): the engine did not know it. It reads the halfmove clock from the FEN, counts it through the game and the search and scores 100 reversible plies as a draw. Not tested alone (it hardly shows at 20k nodes), only inside the bundle.
* Together: +34 +- 22 over 7.2, accepted. Default Features 3250499990323151; the option's maximum is now 2^53 - 1.
* Tried and left off: pawnless-endgame scaling (2^50, 0.0 +- 15.8).
* Texel-tuned piece tables (bit 2^58): the knight, bishop, rook and queen values and tables were the same in the middlegame and the endgame; now every piece has its own middlegame and endgame table, material included, fitted by logistic regression to the results of self-play games (8000 games at 5000 nodes per move, 600000 quiet positions, pulled towards the old values). Round 1: +32 +- 22 over 7.5 without it (accepted); round 2, refit on 16000 games: +34 +- 22 over round 1 (accepted); round 3 and a fit of mobility, pawn and rook terms as well: +1 to +14, not accepted, left at their old values (the pe_/pt_ arrays are in, with the old numbers). Without regularisation the fit overfits and loses (37 %).
* Match against 6.0 (8+0.08, 200 games, same openings as before): 7.5 with the tables scores 64.0 % (+100 +- 45 Elo; 108 wins, 52 losses, 40 draws), 7.5 without them 54 %. The 90 % release rule is not met, so 7.5 stays on this branch.
* Default Features 291480876142034895 (was 3250499990323151 + 2^58). Fixed: the tuned tables load when the default is used, not only when Features is set.
* Ideas from the chess books as terms (bit 2^61, off): Capablanca's *Chess Fundamentals* and Edward Lasker's *Chess Strategy* (both on Project Gutenberg) were read for principles that a static evaluation can count, and 28 of them were written as counts in `eval_book` (knight and bishop outposts, bad bishops, rooks behind passed pawns, protected and free passed pawns, king distance to passed pawns, pieces against the number of pawns, pawn pairs, chains, backward pawns and islands, enemy pawns near the king, centre control, space, development, minor pieces defended by pawns, doubled rooks). `evterms` prints the counts, `tools/tune_terms.py` fits the weights on game results. Fitted together with the tables: valid loss 0.1127 to 0.1112, but -16.3 +- 19.2 in play (H0 accepted). Tables frozen and 21 structural terms only: loss 0.11422 to 0.11409, +6.5 +- 14.9 over 1280 games (not accepted), and the terms cost 0.35 us of a 0.74 us evaluation. Left off.
* `tools/extract.py`, `tune.py`, `feats.py`, `apply_tune.py`: games to positions, the fit, the position features and writing the tables into Apex-Z.zmy.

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
