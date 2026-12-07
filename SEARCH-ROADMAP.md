# Apex-Z classical engine: search and speed roadmap

Goal: make the hand-written engine (no NNUE) stronger, with evidence. Nothing is "better" until it wins at **equal time** with a stated error bar.
Machine: 2 cores, so every experiment is expensive. That shapes the plan: build cheap, low-noise measurements first, use games only to confirm.

## 0. Measuring (do first; without it every later number is noise)
| tool | what it gives | cost |
|---|---|---|
| fixed-node self-play (`go nodes N`) | removes timing noise; same result on every run | needs a `nodes` limit in UCI |
| SPRT script (early stop, H0 = 0 Elo, H1 = +5) | stops a match when the answer is clear | small script on top of `match.py` |
| bench (fixed depth over ~40 positions) | node count + nps: any change that should be speed-neutral must not move it | exists in `nnue/bench.py` |
| search statistics (`info string stats`) | first-move cutoff %, TT hit %, LMR re-search %, null-move cut %, nodes per depth | small counters in the engine |
| `Features` bitmask | every new idea ships behind a bit, so one binary A/B-tests itself | raise the option max |
Rule: a feature is switched on by default only after >= 1500 games (or an SPRT accept) at 100 ms and again at 400 ms, and the README gets the measured number.

## 1. Known techniques Apex-Z does not have yet (high prior, cheap)
1. **Correction history** (pawn / material / non-pawn keyed corrections of the static eval; also used for pruning margins). Typically the largest single gain left in a classical search.
2. **Node-type-aware reductions**: reduce more at expected cut nodes, less at PV nodes, less when the TT move is a capture, more when the TT move is noisy; deeper/shallower re-search after a reduced search.
3. **TT probe in quiescence** + storing quiescence results; stand-pat from the TT static eval.
4. **Fifty-move and repetition aware eval**: scale the score toward 0 as the halfmove clock grows; 2-fold repetition inside the search tree.
5. **Time manager**: stop early when the best move holds a large share of the nodes and the score is stable; give more time after a fail-low or a score drop (node-fraction + stability).
6. **Endgame scaling**: opposite-coloured bishops, pawnless endings, KPK bitbase (small, exact), KBN corner drive, rook-pawn draws. Scale factors on the eval.
7. **Quiet-check generation at the first qsearch ply** and check evasions that are not stand-pat.

## 2. Synthesised ideas (new combinations; each one has an offline metric so it can be judged before spending games)
A. **Self-calibrating LMR.** Reductions today come from a fixed ln(depth)*ln(move) table. Instead keep a running estimate of the re-search rate per (depth, move-number bucket, node type) and nudge the table so every bucket re-searches about 12-20 % of the time. Hypothesis: robust to eval changes and to time control, no hand tuning. Metric: re-search rate, bench nodes, games.
B. **Learned move ordering.** Logistic model over features of a move (TT, SEE sign, victim/attacker, main history, continuation histories, capture history, killer, counter, gives check, PST delta) trained on the engine's own search logs (label: "caused the cutoff"). Metric: first-move-cutoff % and nodes to depth, measured offline on logs before any game.
C. **Calibrated pruning margins.** Futility/razoring/reverse-futility margins are constants. Log |search score - static eval| by depth and phase, set each margin at a fixed quantile (and adapt it with the correction-history residual). Metric: wrongly pruned best moves per 1000 nodes vs nodes saved.
D. **Search-informed eval blending without a net**: use the correction history as a small online-learned eval residual (keyed by pawn structure + material) that is reset per game. Cheap cousin of NNUE with none of its cost.
E. **Pruning by trend instead of a flag**: replace the boolean `improving` by the eval trend over 2 and 4 plies (continuous), used in LMR, LMP and futility.
F. **Best-move-stability reductions** inside the search: if a node's first move has been best on the last 3 iterations, reduce the other moves one more ply at the root only (root-level search shaping).
G. **ProbCut and multi-cut re-tune** (both exist and are off or marginal): tune thresholds with SPSA at fixed nodes.

## 3. Speed (Elo per doubling of nps is roughly +50..70, so this competes with everything above)
- Profile the compiled engine (`perf` if available, else counters): move generation, make/unmake, eval, TT, history updates.
- Compiler work that helps the engine and every other program: more `--regs` candidates, inlining small `define`s, bounds-check hoisting in loops over fixed arrays, `popcnt`/`tzcnt` use already present (`pext`/`pdep` for magic-free attacks is an option).
- TT: prefetch-like ordering (compute the index early), smaller entries (two entries per 16 bytes).

## 4. Eval (offline metric: loss on the 4.1M TCEC depth-20 labels, no games needed to reject)
- Add a term, refit all weights by regression (`fitfeat.py`/`fitsub.py`), keep it only if held-out loss drops: threats on pieces, passed-pawn support/blockers, king-attack weights, rook on open/semi-open files tuned, bishop pair by pawn count, mobility by piece with safe squares.
- Then confirm with equal-time games.

## 5. Order of work
1. Phase 0 tools and baselines (nps, bench nodes, search statistics, SPRT).
2. 1.1 correction history, 1.2 node-type reductions, 1.3 qsearch TT, 1.5 time manager (each one SPRT-tested alone, in this order).
3. Speed profile; fix the top two hotspots (compiler or engine).
4. Ideas A, C, E (cheap, mostly parameters/logic), then B (needs logging + training), then D.
5. Eval terms (section 4) in parallel with games because they use the other core's idle time.
6. Every result goes in `depth_benchmark.md` or this file, including the ones that failed.

## Results log (fixed nodes, 1 thread, `nnue/sprt.py`, colour-swapped pairs, base = Features 21233615)
| experiment | Features bit | games | result | decision |
|---|---|---|---|---|
| 1.1 correction history, pruning only (pawn-keyed, per side, 16384 slots, weight min(depth+1,16)/256, cap 100 cp) | 536870912 | 2000 @20k nodes | -10.4 +- 12.4 | off |
| 1.1b same, also in quiescence stand-pat | 536870912 + 1073741824 | 2000 @20k nodes | -0.5 +- 12.5 | neutral, off. Offline metric: mean abs(search - eval) fell from 29.2 to 23.9 cp (-18 %), but that did not become strength at this node count |
Lesson: the correction must be applied everywhere the eval is used (leaves and pruning), otherwise the tree is inconsistent. 20k nodes is shallow for a table that has to learn; re-test at 100k+ nodes before discarding.
| 1.2a expected-cut-node reduction +1 (is_cut flag flipped parent to child) | 2147483648 | 2000 @20k nodes | -9.6 +- 12.5 | off |
| 1.2b reduce +1 when the TT move is a capture | 4294967296 | 2000 @20k nodes | -1.9 +- 12.5 | off |
| E eval-trend reduction (+-1 when the eval rose/fell by 80 cp over two plies; continuous `improving`) | 8589934592 | 2000 @20k nodes | +1.2 +- 12.3 | neutral, off |
| A self-calibrating LMR (per depth/move-number bucket, target 10-30 % re-search) | 17179869184 | 1220 @20k nodes | -36.9 +- 16.1 (H0 accepted) | rejected. Measured re-search rates are only 0-8 % in nearly every bucket, so the target pushed everything toward MORE reduction |
| LMR one ply less for late moves | 34359738368 | 800 @20k nodes (interrupted) | -11.7 +- 19.6 | off |
Also: `feature()`/`use()` now use bitwise and instead of divide+mod (identical search, about +1 % nps). Profile (sampled with gdb + `zoomy.py --map`): search 20 %, pick_best 13 %, eval and movegen the rest.
Reading: the engine's reduction table has already been tuned against its own history/improving terms; extra textbook reductions do not add anything measurable here. The measurement floor at 2000 games is about +-12 Elo, so only effects bigger than that can be found: next, speed (nps), time management and eval terms, where gains are larger than +-12.

## Round 2 (2026-12-05): an audit of the search, tested with fastchess
Tool: fastchess (built from source) with the balanced `UHO_Lichess_4852_v1` book, `nodes=20000`, 1 thread, 32 MB hash, draw/resign adjudication, SPRT with bounds [0, 12] Elo and alpha = beta = 0.1 (pentanomial model). The same two engines through `nnue/sprt.py` agree in direction (checked for the Features-bit bug below). Base = the 7.1 default.

Fixed along the way (not results, but they changed earlier ones): the `cut < 1 -> 1` clamp that ran whenever any experimental bit 2^31..2^35 was on silently removed the "no reduction for good history" rule, so every one of those rows in the table above also measured the clamp. It is now `cut < 0 -> 0` and those experiments are queued again. UCI option values were truncated above 12 digits, which spoiled the first run of bits above 2^40; fixed (16 digits).

| experiment | Features bit | games | Elo (new over base) | decision |
|---|---|---|---|---|
| captures: demote `attacker > victim` only if SEE < 0 (before: whenever the victim square was defended), so winning exchanges stay in the good-capture stage and survive the quiescence filter | 68719476736 (2^36) | 472 | +46.7 +- 26.9 | **kept** |
| quiescence in check: no stand-pat, all evasions, mate score | 137438953472 (2^37) | 906 | -16.9 +- 20.0 | off |
| TT probe/store at depth 1 (was 2+) | 274877906944 (2^38) | 640 | +25.0 +- 18.7 | **kept** |
| mate scores stored in the TT relative to the node | 549755813888 (2^39) | 360 | -3.9 +- 31.3 (undecided) | off for now |
| TT cutoffs only in non-PV nodes | 1099511627776 (2^40) | 800 | -17.4 +- 18.8 | off |
| null-move R = 2 + depth/4 + (stand-beta)/180 (alone; part of the old bundle 2^21) | 2199023255552 (2^41) | 448 | -36.6 +- 26.7 | off |
| reverse futility to depth 8, margin 85, +40 if improving (alone) | 4398046511104 (2^42) | 560 | +30.3 +- 20.9 | **kept** |
| late move pruning count halved when not improving (alone) | 8796093022208 (2^43) | 880 | +25.4 +- 18.4 | **kept** |
| quiet history pruning, depth <= 4, history < -450*depth | 17592186044416 (2^44) | 1000 | -13.0 +- 17.5 | off |
| LMR re-search one ply deeper/shallower (Ethereal style: +1 if score > best+40, -1 if < best+depth-1) | 35184372088832 (2^45) | 900 | -16.3 +- 18.9 | off |
| negative extension when tt score <= alpha at an expected cut node (Sirius style) | 70368744177664 (2^46) | 1100 | -7.4 +- 14.5 | off |
| the four kept ones together | 13537758150607 (default of 7.2) | 312 @20k | +67.7 +- 32.1 | **default in 7.2** |
| the same at 80k nodes | | 1 pentanomial SPRT | +104.8 +- 36.7, LLR 2.25 | **accepted** |

Reading: the old "modern pruning" bundle (2^21) measured neutral because it mixed a good part (reverse futility, late move pruning) with a bad part (the null-move formula). Taking it apart gave +30 and +25 for the good parts and -37 for the bad one. Lesson: never judge a bundle. Also: the extra cheap ideas from other engines did not transfer as they are (history pruning, re-search depth, negative extension); thresholds were taken from engines whose history scale differs from this engine's (`limit 3000`), so they may need tuning rather than abandoning.

Findings from the primary sources (search.c / search.cpp of the current engines), for the next round:
* Ethereal: singular `depth >= 8`, `rBeta = ttValue - depth`, verification at `(depth-1)/2`, double extension if `value < rBeta - 16` and fewer than 7 earlier double extensions on the path, negative extension -1 if `ttValue >= beta` or `<= alpha`; NMP `R = 4 + depth/5 + min(3, (eval-beta)/191)`; re-search depth +1 if `value > best + 35`, -1 if `value < best + newDepth`.
* Weiss: singular `depth > 4`, `sBeta = ttScore - depth*(2 - pv)`, double extension if `score < sBeta - 1` and `doubleExtensions <= 5`, negative -1 if `ttScore >= beta || cutnode`; history pruning `quiet && lmrDepth < 3 && hist < -1024*depth`; RFP `depth < 7`, margin `77*(depth - improving) + prevHist/131`; NMP `R = 4 + depth/4 + min(3, (eval-beta)/227)`; correction history added to the static eval, scaled by `(256 - rule50)/256` after 7 plies; time `ratio = 0.52 + 3.73 * (1 - bestMoveNodes/totalNodes)`.
* Sirius: continuation correction history (keyed by move) on top of the usual tables; the corrected eval feeds RFP, razoring, NMP, futility and LMP, and `|corrected - raw|` ("corrplexity") reduces LMR; triple extension for quiet moves; negative extension -2 (+1 in PV) when `ttScore >= beta`; qsearch stops after 2 moves when not in check, skips moves with SEE < 0, futility with SEE < 1; LMR +1 when the child's fail-high count is high.
* Clockwork and Lynx: same family (history pruning, corrhist, fail-high-count reductions); parameters not read in full.
Common to all of them: a larger null-move R than this engine's 2, which does not help here as a formula alone (row 2^41), and corrected eval used everywhere the eval is used, which is the lesson of row 1.1 above.
Not done yet: node-fraction time scaling (cannot be tested at fixed nodes), non-pawn and continuation correction history, double-extension limit per path, qsearch move cap.

## Round 3 (2026-12-05): older Features bits, tested properly (fastchess, 20k nodes, SPRT [0, 12], base = 7.2 default)
| experiment | Features bit | games | Elo | decision |
|---|---|---|---|---|
| v8 evaluation terms | 2^28 | 1200 | -5.5 +- 16.4 | off |
| ProbCut | 2^23 | 1150 | -10.9 +- 16.1 (H0 accepted) | off |
| tempo bonus | 2^26 | 608 | -24.6 +- 22.0 (H0 accepted) | off |
| threat terms (pieces attacked by pawns or hanging) | 2^27 | 1200 + 1200 (two opening seeds) | +13.6 +- 15.7 and +12.2 +- 15.9, about +13 +- 11 together | undecided, stays off (release rule: SPRT must accept) |

## Round 4 (2026-12-05): what the new audit and the other engines suggested (fastchess, 20k nodes, SPRT [0, 12])
Order matters: each row's base includes the accepted rows above it.

| experiment | Features bit | games | Elo | decision |
|---|---|---|---|---|
| quiescence TT probe (Ethereal, Weiss, Sirius all do it) | 2^47 | 800 | +27.4 +- 19.5 | **accepted** |
| quiescence TT store at depth 0, never over a deeper entry | 2^49 | 898 | +24.4 +- 17.9 | **accepted** |
| scale down the score when the side ahead has no pawns and leads by less than 350 | 2^50 | 1200 | 0.0 +- 15.8 | off |
| aspiration windows 25, 50, 100, 200, then full | 2^51 | 1038 | +22.5 +- 17.3 | **accepted** |
| fifty-move rule (was missing) | 2^48 | in the bundle | | on |
| bundle (2^47 + 2^48 + 2^49 + 2^51) against 7.2 | | 648 | +33.9 +- 22.2 | **accepted** |
| the same bundle as the release binary, at 80k nodes | | 542 | +34.1 +- 21.4 | **accepted** |

The bundle is less than the sum of its parts (+27, +24, +22), which is normal: the quiescence TT write makes the read worth more and aspiration re-searches both profit from a warm table.

Audit notes. Read through `search` and `quiesce` again: the singular-search table write is correctly guarded, the repetition and TT code are fine. Still open: the position key includes the en passant square even when no capture is possible (transpositions after a double push are missed), `evaluate_tapered` has no scaling for opposite-coloured bishops, and node-fraction time management is untested.

## Round 5 (2026-12-06): ideas taken from Alexandria and Obsidian (fastchess, 20k nodes, SPRT [0, 12], base = 7.5 candidate)
| experiment | Features bit | games | Elo | decision |
|---|---|---|---|---|
| futility pruning by reduced depth (eval + 90 + 70 * lmrDepth <= alpha) | 2^53 | 640 | +1.6 +- 22 (stopped, container restart) | off |
| reverse futility returns (score + beta) / 2 | 2^54 | 1160 | +2.7 +- 16.1 | off |
| TT score replaces the static evaluation when the bound allows | 2^55 | 1200 | -1.7 +- 15.6 | off |
| reduce one ply less for moves that give check | 2^56 | 1200 | +3 +- 16 (never accepted) | off |
| quiescence fail-high returns (stand + beta) / 2 | 2^59 | 1200 | -2.0 +- 15.4 | off |
| singular margin depth instead of 2 * depth | 2^62 | 1200 | -4.1 +- 16.2 | off |
| internal iterative reduction from depth 3 | 2^57 | 1160 | -10.5 +- 15.7 (H0 accepted) | off |
| quiescence stops after 3 moves outside check | 2^60 | 428 | -38.3 +- 26.7 (H0 accepted) | off |

None of the eight helped. The cheap tuning ideas of strong engines are worth little here, which points at the evaluation (hand-written, shared with 6.0) as the limit.

## Round 6: the evaluation (Texel tuning of the piece tables)

Rounds 3 to 5 pointed at the evaluation. The piece values and tables of knights, bishops, rooks, queens and pawns were the same in the middlegame and the endgame (only the king was tapered), with steps of 5 centipawns. Fitting separate middlegame and endgame tables (768 numbers, material included) to game results with a logistic loss, pulled towards the old values, passed SPRT twice:

| step | games | Elo vs previous | result |
|---|---|---|---|
| fit 1, no pull towards the old values | 228 | about -90 | H0 accepted (overfit) |
| fit 1, light pull | 768 | +32.2 +- 22.4 | H1 accepted |
| fit 2 on the games of the new engine only | 1200 | +11.3 +- 16.9 | open |
| fit 2 on all 16000 games | 628 | +34.4 +- 22.4 | H1 accepted |
| fit 3, tables and the mobility, pawn and rook terms, 24000 games | 1200 / 960 | +14.2 +- 16.4 / +1.5 +- 18.1 | open, not shipped |

Each round the gain shrinks; the fit is limited by the labels (games at 5000 nodes) and by the hand-written terms around the tables. Against 6.0: 64 % over 200 games (7.5 before the tables: 54 %).

## Round 7: the ideas of the chess books as evaluation terms

Capablanca (*Chess Fundamentals*) and E. Lasker (*Chess Strategy*) were read for principles that can be counted in a position. Most were already in the engine (bishop pair, rooks on open files and the seventh, passed pawns, king shelter, mobility, centralisation, king activity in the endgame, material imbalances). The rest became 28 counts (bit 2^61; weights fitted by logistic regression on 1.8 million quiet positions from 24000 self-play games).

| fit | valid loss | SPRT vs 7.5 | result |
|---|---|---|---|
| tables and all terms, 600000 positions | 0.1127 to 0.1112 (tables alone 0.1119) | 874 games, -16.3 +- 19.2 | H0 accepted |
| tables frozen, 21 structural terms, 1.8 M positions | 0.11422 to 0.11409 | 1280 games, +6.5 +- 14.9 | open, not shipped |

The terms are mostly redundant with what the engine already has, and counting them costs 0.35 us per evaluation (about 10 % of the nodes per second). A tuned table per piece and square was worth far more than all of them together.
