<p align="center">
  <img src="docs/assets/apexz-logo.svg" alt="APEX-Z" width="560">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/APEX--Z-7.5-blue" alt="version 7.5">
  <img src="https://img.shields.io/badge/UCI-chess%20engine-green" alt="UCI">
  <img src="https://img.shields.io/badge/written%20in-Zoomy-orange" alt="written in Zoomy">
</p>

**APEX-Z** is a UCI chess engine written entirely in [Zoomy](https://github.com/TKS-3755/Zoomy), a programming language with human-like syntax, and compiled to a single zero-dependency static x86-64 Linux binary of about 190 KB. Magic bitboards, principal-variation search with the usual pruning and reductions, a transposition table, Lazy SMP threads, Polyglot books, Syzygy tablebase probing and an optional NNUE.

(This repository used to hold APEX-Z 6.0; that version is in the git history before this layout. APEX-Z now lives here on its own; it was developed inside the Zoomy repository until 7.2.)

## Build and run

You need the Zoomy compiler (Python 3, nothing else):

    git clone https://github.com/TKS-3755/Zoomy
    python3 Zoomy/zoomy.py Apex-Z.zmy --native --layout apexz.layout -o apexz
    ./apexz               console game; type uci at the first prompt for UCI mode

`--layout apexz.layout` (Zoomy 8.3 or newer) packs the functions the search runs all the time at the start of the binary, where they fit the CPU's instruction cache; it only moves code, so every search gives the same nodes and moves. Make a fresh file with `python3 Zoomy/tools/hot_layout.py Apex-Z.zmy input.txt apexz.layout` (needs valgrind). Without it the build still works, a few percent slower.

It works in Arena, cutechess-cli, fastchess and Lichess bots. UCI options: `Threads`, `Hash` (1 to 256 MB), `OwnBook`, `Features` (sum of feature bits, default 291480876142034895; the bits are listed in the header of `Apex-Z.zmy`). Put `apexz_book.txt` (and optionally a Polyglot `book.bin`) next to the binary. `go nodes N` gives deterministic searches.

## Strength

* 7.5 over 7.2 (SPRT accepted at 20k nodes per move, fastchess, balanced openings): +34 +- 22 Elo for the four changes together; alone each was accepted too: quiescence TT probe +27 +- 20, quiescence TT store +24 +- 18, step-wise aspiration windows +22 +- 17; the fifty-move rule was missing and is checked only inside the bundle. Not released: the threat terms (+13 +- 11, never accepted), pawnless-endgame scaling (0 +- 16), ProbCut, a tempo bonus and the v8 terms (no gain). Confirmed at 80k nodes per move: +34 +- 21, accepted. A version is only released when it beats the previous one in an accepted SPRT.
* 7.2 over 7.1: the four search fixes together measured +68 +- 32 Elo at 20k nodes and +105 +- 37 at 80k nodes (fastchess, balanced openings). The rejected experiments are in [SEARCH-ROADMAP.md](SEARCH-ROADMAP.md).
* 7.5 against the 6.0 that was in this repository: 66 wins, 50 losses, 84 draws in 200 games at 8 s + 0.08 s, 54.0 %, +28 +- 34 Elo. See [apexz_bench/RESULTS_7.2_vs_6.0.md](apexz_bench/RESULTS_7.2_vs_6.0.md).

## Files

| | |
| :-- | :-- |
| `Apex-Z.zmy` | the engine: search, evaluation, NNUE reader, Syzygy prober |
| [docs/APEX-Z.md](docs/APEX-Z.md) | full documentation: features, UCI, books, tablebases, NNUE |
| [CHANGELOG.md](CHANGELOG.md) | what each version added |
| [SEARCH-ROADMAP.md](SEARCH-ROADMAP.md) | search experiments: tried, measured, kept or dropped |
| `nnue/` | network training and testing tools (`sprt.py` is the home-made A/B tester) |
| `apexz_bench/` | match scripts and results |
| `tablebase_dev/` | Syzygy prober development and checks |
| `tests/` | exact-integer NNUE tests and the version check; they need a Zoomy checkout next to this folder or `ZOOMY=/path/to/Zoomy` |
| `depth_benchmark.md`, `pg_test.py`, `random64.txt`, `apexz_book.txt` | benchmark, Polyglot check, book data |

License: see [LICENSE](LICENSE).
