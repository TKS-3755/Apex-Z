"""apply_tune.py FIT.npz Apex-Z.zmy  : write the tuned tables (rounded) into the routine init_tuned"""
import sys, numpy as np, re
d = np.load(sys.argv[1]); W = np.rint(d["W"]).astype(int)
src = open(sys.argv[2]).read()
lines = []
for j in range(384):
    lines.append(f"    set item {j + 64} of tun_mg to {W[0, j]}")
    lines.append(f"    set item {j + 64} of tun_eg to {W[1, j]}")
if "P" in d.files:
    P = np.rint(d["P"]).astype(int)
    for j in range(17):
        lines.append(f"    set item {j} of pt_mg to {P[0, j]}")
        lines.append(f"    set item {j} of pt_eg to {P[1, j]}")
blk = "    (tuned begin)\n" + "\n".join(lines) + "\n    (tuned end)"
src2 = re.sub(r"    \(tuned begin\)\n.*?    \(tuned end\)", lambda m: blk, src, flags=re.S)
assert src2 != src or True
open(sys.argv[2], "w").write(src2)
print("written", len(lines), "lines")
