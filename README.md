<p align="center">
  <img src="docs/assets/apexz-logo.svg" alt="APEX-Z" width="560">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/APEX--Z-7.5-blue" alt="version 7.5">
  <img src="https://img.shields.io/badge/UCI-chess%20engine-green" alt="UCI">
  <img src="https://img.shields.io/badge/written%20in-Zoomy-orange" alt="written in Zoomy">
</p>

**APEX-Z** is a UCI chess engine written entirely in [Zoomy](https://github.com/TKS-3755/Zoomy), a programming language with human-like syntax, and compiled to a single zero-dependency static x86-64 Linux binary of about 190 KB. Magic bitboards, principal-variation search with the usual pruning and reductions, a transposition table, Lazy SMP threads, Polyglot books, Syzygy tablebase probing and an optional NNUE.

## Build and run

You need the Zoomy compiler (Python 3, nothing else):

    git clone https://github.com/TKS-3755/Zoomy
    python3 Zoomy/zoomy.py Apex-Z.zmy --native --layout apexz.layout -o apexz
    ./apexz               console game; type uci at the first prompt for UCI mode

Zoomy 8.9 or newer is needed (`go infinite` and `stop` use `read the waiting input`). `--layout apexz.layout` (Zoomy 8.3 or newer) packs the functions the search runs all the time at the start of the binary, where they fit the CPU's instruction cache; it only moves code, so every search gives the same nodes and moves. Make a fresh file with `python3 Zoomy/tools/hot_layout.py Apex-Z.zmy input.txt apexz.layout` (needs valgrind). Without it the build still works, a few percent slower.

It works in Arena, cutechess-cli, fastchess and Lichess bots. UCI options: `Threads`, `Hash` (1 to 256 MB), `OwnBook`, `Features` (sum of feature bits, default 291480876142034895; the bits are listed in the header of `Apex-Z.zmy`). Put `apexz_book.txt` (and optionally a Polyglot `book.bin`) next to the binary. `go nodes N` gives deterministic searches.

## Strength

* Not released: the threat terms measured +13 +- 11 Elo over 2400 games (SPRT never accepted), ProbCut, a tempo bonus and the v8 evaluation terms measured no gain. A new version is only released when it beats the previous one in an accepted SPRT.
* 7.2 over 7.1: the four search fixes together measured +68 +- 32 Elo at 20k nodes and +105 +- 37 at 80k nodes (fastchess, balanced openings). The rejected experiments are in [SEARCH-ROADMAP.md](SEARCH-ROADMAP.md).
* 7.5 over 7.2: quiescence-table read and write, step-wise aspiration windows and the fifty-move rule, +34 +- 22 Elo (SPRT accepted); then the Texel-tuned middlegame and endgame piece tables, +32 +- 22 and +34 +- 22 over the previous round (both accepted). 7.5 against 6.0: 200 games, 64.0 %, +100 +- 45 Elo ([PGN](apexz_bench/MATCH_7.5tuned_vs_6.0.pgn)).
* 7.2 against the 6.0 that was in this repository: 100 games, 51.5 %, +10 +- 57 Elo (inconclusive); the same games with the unreleased threat-term build: 200 games, 53.5 %, +24 +- 34. See [apexz_bench/RESULTS_7.2_vs_6.0.md](apexz_bench/RESULTS_7.2_vs_6.0.md).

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

## Release rule

The aim is a version that scores at least 90 % against APEX-Z 6.0 in a match. 7.5 does not meet it yet (64.0 % over 200 games); the owner merged it to `main` anyway, because every change in it passed an SPRT against the version before it. Later versions keep the rule as the target.
