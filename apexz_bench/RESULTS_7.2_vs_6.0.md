# APEX-Z 7.2 vs APEX-Z 6.0 (the version that was in this repository before)

* 100 games (50 openings from UHO_Lichess_4852_v1, each played with both colours), fastchess, 8 s + 0.08 s per move, 1 thread, 32 MB hash, no opening book, 2 games at a time on 2 cores.
* Both engines compiled with Zoomy 8.2. 6.0's source needed only the Zoomy 6.2 wording migration (`tools/migrate.py --wording-only`), which does not change what the program does.
* Result for 7.2: **34 wins, 31 losses, 35 draws, 51.5 %, +10 +- 57 Elo** (pentanomial [5, 11, 17, 10, 7]). No time losses or crashes.

The interval is far too wide to say that 7.2 is stronger than 6.0: 100 games cannot resolve a difference of less than about 100 Elo, so this match confirms nothing and refutes nothing. (6.0 has no `go nodes`, so the fixed-node tests used elsewhere in `SEARCH-ROADMAP.md` could not be used.)

# APEX-Z 7.2 plus threat terms (not released) vs APEX-Z 6.0 (200 games, same setup, other opening seed)

66 wins, 52 losses, 82 draws, **53.5 %, +24 +- 34 Elo** (pentanomial [4, 23, 37, 27, 9]). The 7.5 target was 90 % (about +380 Elo); it was not reached. Both matches together (300 games) give about 52.8 %, roughly +20 Elo against 6.0.
