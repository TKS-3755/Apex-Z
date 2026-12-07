"""Texel-style fit of the mg/eg tables (kinds 1..6 x 64 squares) of APEX-Z.
usage: tune.py ENGINE POSITIONS.txt OUT.npz [lambda_blend] [reg]"""
import sys, subprocess, numpy as np, scipy.sparse as sp, os, time
eng, posf, out = sys.argv[1], sys.argv[2], sys.argv[3]
LAMB = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0        # 1 = game result only
REG = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
rows = [l.rstrip("\n").split("|") for l in open(posf)]
fens = [r[0] for r in rows]; res = np.array([float(r[1]) for r in rows]); sc = np.array([float(r[2]) for r in rows])
n = len(fens); print(n, "positions", flush=True)
# engine static eval (white point of view) ----------------------------------------------------------------
cache = posf + ".E.npy"
if os.path.exists(cache) and not os.environ.get("REEVAL"):
    E = np.load(cache)
else:
    t = time.time(); v = []; T = []
    for k0 in range(0, n, 200000):
        inp = "uci\nsetoption name Threads value 1\nsetoption name OwnBook value false\nsetoption name Features value %d\nisready\n" % (int(os.environ.get("FEAT", "2597323885355728847"))) + "".join(f"position fen {f}\nhceval\nevterms\n" for f in fens[k0:k0 + 200000]) + "quit\n"
        o = subprocess.run([eng], input=inp, capture_output=True, text=True).stdout.splitlines()
        v += [int(l.split()[1]) for l in o if l.startswith("hceval")]
        T += [[float(x) for x in l.split()[1:32]] for l in o if l.startswith("terms")]
    assert len(v) == n and len(T) == n, (len(v), len(T), n)
    E = np.array(v, float) * np.array([1 if f.split()[1] == "w" else -1 for f in fens])
    np.save(cache, E); np.save(posf + ".T.npy", np.array(T, np.float32)); print("engine eval %.0fs" % (time.time() - t), flush=True)
# tables of the engine ---------------------------------------------------------------------------------------
tab = subprocess.run([eng], input="uci\ntabdump\nquit\n", capture_output=True, text=True).stdout
W0 = np.zeros((2, 384)); 
for l in tab.splitlines():
    if l.startswith("pe "):
        pass
    if l.startswith("tab "):
        _, i, a, b = l.split(); W0[0, int(i) - 64] = int(a); W0[1, int(i) - 64] = int(b)
# features ----------------------------------------------------------------------------------------------------
KIND = {'p': 0, 'n': 1, 'b': 2, 'r': 3, 'q': 4, 'k': 5}
r_, c_, v_ = [], [], []; ph = np.zeros(n)
for i, fen in enumerate(fens):
    p = 0
    for ri, rk in enumerate(fen.split()[0].split("/")):
        r = 7 - ri; f = 0
        for ch in rk:
            if ch.isdigit(): f += int(ch); continue
            w = ch.isupper(); c = ch.lower(); rel = r if w else 7 - r
            r_.append(i); c_.append(KIND[c] * 64 + rel * 8 + f); v_.append(1.0 if w else -1.0)
            p += {'n': 1, 'b': 1, 'r': 2, 'q': 4}.get(c, 0); f += 1
    ph[i] = min(24, p)
A = sp.csr_matrix((v_, (r_, c_)), shape=(n, 384))
F = np.load(posf + ".T.npy").astype(float)
P0 = np.zeros((2, 31))
SEL = os.environ.get("TERMS")                          # comma list of term numbers to fit; the others are fixed at 0
if SEL: keep = np.zeros(31, bool); keep[[int(x) for x in SEL.split(",")]] = True; F[:, ~keep] = 0
REGB = float(os.environ.get("REGB", "0.5"))
def lin(W, P): return (A @ W[0] * ph + A @ W[1] * (24 - ph) + (F @ P[0]) * ph + (F @ P[1]) * (24 - ph)) / 24
rest = E - lin(W0, P0)
print("rest: mean %.1f sd %.1f" % (rest.mean(), rest.std()), flush=True)
# split ------------------------------------------------------------------------------------------------------
rng = np.random.default_rng(1); perm = rng.permutation(n); nv = n // 10; va, tr = perm[:nv], perm[nv:]
tgt = LAMB * res
def sig(x): return 1 / (1 + np.exp(-x))
def loss(Ew, s, idx, K=None):
    t = LAMB * res[idx] + (1 - LAMB) * sig(sc[idx] / s)
    return float(np.mean((t - sig(Ew[idx] / s)) ** 2))
# scale s: best fit for the unmodified engine
best = min((loss(E, s, tr), s) for s in range(150, 600, 10)); s = best[1]
print("scale s=%d  loss(W0): train %.5f valid %.5f" % (s, best[0], loss(E, s, va)), flush=True)
# fit: Adam on W, squared error, pull towards W0 -------------------------------------------------------------
W = W0.copy(); P = P0.copy(); m = np.zeros_like(W); mP = np.zeros_like(P); vP = np.zeros_like(P); vv = np.zeros_like(W); lr = 0.6
At = A[tr]; pht = ph[tr]; rt = rest[tr]; Ft = F[tr]
t_t = (LAMB * res[tr] + (1 - LAMB) * sig(sc[tr] / s))
for it in range(1, 601):
    Ew = rt + (At @ W[0] * pht + At @ W[1] * (24 - pht) + (Ft @ P[0]) * pht + (Ft @ P[1]) * (24 - pht)) / 24
    pr = sig(Ew / s)
    g = -2 * (t_t - pr) * pr * (1 - pr) / s / len(tr)          # d loss / d Ew
    G = np.stack([At.T @ (g * pht / 24), At.T @ (g * (24 - pht) / 24)]) + 2 * REG * (W - W0) / len(tr)
    GP = np.stack([Ft.T @ (g * pht / 24), Ft.T @ (g * (24 - pht) / 24)]) + 2 * REGB * (P - P0) / len(tr)
    mP = .9 * mP + .1 * GP; vP = .999 * vP + .001 * GP * GP
    P -= lr * (mP / (1 - .9 ** it)) / (np.sqrt(vP / (1 - .999 ** it)) + 1e-12) * (1 if it < 400 else .3) * 0.2
    m = .9 * m + .1 * G; vv = .999 * vv + .001 * G * G
    W -= lr * (m / (1 - .9 ** it)) / (np.sqrt(vv / (1 - .999 ** it)) + 1e-12) * (1 if it < 400 else .3)
    if it % 100 == 0:
        Ev = rest + lin(W, P)
        print("it %d train %.5f valid %.5f  mean|dW| %.1f" % (it, loss(Ev, s, tr), loss(Ev, s, va), np.abs(W - W0).mean()), flush=True)
print("P0", P0.round(1).tolist()); print("P ", P.round(1).tolist())
np.savez(out, W=W, W0=W0, P=P, P0=P0, s=s)
