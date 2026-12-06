"""PGN (fastchess, eval comments) -> positions: fen|result_white|score_white_cp   (quiet positions only)"""
import sys, re, chess, chess.pgn
pgn, out = sys.argv[1], sys.argv[2]
RES = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
rx = re.compile(r"^([+-]\d+\.\d+)/(\d+)")
n = g = 0
with open(pgn) as f, open(out, "w") as o:
    while True:
        game = chess.pgn.read_game(f)
        if game is None: break
        res = RES.get(game.headers.get("Result"))
        if res is None: continue
        g += 1
        b = game.board(); ply = 0
        for node in game.mainline():
            mv = node.move
            m = rx.match(node.comment or "")
            if m and ply >= 2 and not b.is_check() and not b.is_capture(mv) and not mv.promotion:
                s = float(m.group(1)) * 100 * (1 if b.turn else -1)       # white's point of view
                if abs(s) <= 1000: o.write(f"{b.fen()}|{res}|{int(s)}\n"); n += 1
            b.push(mv); ply += 1
print(g, "games", n, "positions")
