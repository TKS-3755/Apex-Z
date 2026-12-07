"""feats.py POSITIONS.txt OUT.npy : per position (white - black) counts of the linear terms of eval_pawns / eval_pieces
columns: 0 doubled-pawn count, 1 isolated, 2 rook on open file, 3 rook on semi-open, 4 rook on 7th (relative),
         5-8 mobility (mob - default_k) for N,B,R,Q, 9-16 passed pawns by relative rank 0..7"""
import sys, numpy as np, chess
from chess import BB_FILES, BB_RANKS, BB_SQUARES, square_file, square_rank
pos, out = sys.argv[1], sys.argv[2]
KD = {chess.KNIGHT: 4, chess.BISHOP: 6, chess.ROOK: 6, chess.QUEEN: 10}
fens = [l.split("|")[0] for l in open(pos)]
F = np.zeros((len(fens), 17), np.float32)
adj = [(BB_FILES[f - 1] if f else 0) | (BB_FILES[f + 1] if f < 7 else 0) for f in range(8)]
def ahead(color, sq):
    f, r = square_file(sq), square_rank(sq); m = 0
    for ff in range(max(0, f - 1), min(7, f + 1) + 1):
        for rr in (range(r + 1, 8) if color else range(0, r)):
            m |= BB_SQUARES[rr * 8 + ff]
    return m
AH = {(c, s): ahead(c, s) for c in (True, False) for s in range(64)}
def popc(x): return bin(x).count("1")
for i, fen in enumerate(fens):
    b = chess.Board(fen); row = F[i]
    pw, pb = int(b.pieces_mask(chess.PAWN, True)), int(b.pieces_mask(chess.PAWN, False))
    occ = int(b.occupied)
    pat = {}
    for col in (True, False):
        m = 0
        for s in chess.scan_forward(pw if col else pb):
            m |= int(b.attacks_mask(s)) if False else 0
        pat[col] = int(chess.SquareSet(0)) 
    # pawn attack sets
    def pawn_att(col):
        m = 0
        for s in chess.scan_forward(pw if col else pb):
            m |= chess.BB_PAWN_ATTACKS[col][s]
        return m
    pa = {True: pawn_att(True), False: pawn_att(False)}
    for col in (True, False):
        sg = 1 if col else -1
        own, foe = (pw, pb) if col else (pb, pw)
        ownocc = int(b.occupied_co[col])
        for s in chess.scan_forward(own):
            f, r = square_file(s), square_rank(s); rel = r if col else 7 - r
            if popc(own & BB_FILES[f]) > 1: row[0] += sg
            if not (own & adj[f]): row[1] += sg
            if not (foe & AH[(col, s)]): row[9 + rel] += sg
        blocked = ownocc | pa[not col]
        for kind in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
            for s in chess.scan_forward(int(b.pieces_mask(kind, col))):
                mob = popc(int(b.attacks_mask(s)) & ~blocked & 0xFFFFFFFFFFFFFFFF)
                row[5 + kind - 2] += sg * (mob - KD[kind])
                if kind == chess.ROOK:
                    f, r = square_file(s), square_rank(s); rel = r if col else 7 - r
                    if not (own & BB_FILES[f]):
                        row[2 if not (foe & BB_FILES[f]) else 3] += sg
                    if rel == 6: row[4] += sg
np.save(out, F)
print("done", F.shape, F.mean(0).round(3))
