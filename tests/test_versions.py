#!/usr/bin/env python3
"""The engine version must be the same in Apex-Z.zmy (header, UCI name, banner), README.md, docs/APEX-Z.md and the newest CHANGELOG entry."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda *p: open(os.path.join(R, *p), encoding="utf-8").read()
src = rd("Apex-Z.zmy"); ev = re.search(r"APEX-Z\s+- v(\d+\.\d+) : NATIVE", src).group(1)
fails = 0
def check(n, got, want):
    global fails
    if got != want: fails += 1; print("FAIL", n, got, "!=", want)
check("UCI name", re.search(r'id name APEX-Z (\S+)"', src).group(1), ev)
check("console banner", re.search(r"APEX-Z \(v(\d+\.\d+)\) : CHESS ENGINE", src).group(1), ev)
check("README.md badge", re.search(r"badge/APEX--Z-(\d+\.\d+)-", rd("README.md")).group(1), ev)
check("docs/APEX-Z.md", re.search(r"## APEX-Z chess engine\s+v(\d+\.\d+)", rd("docs", "APEX-Z.md")).group(1), ev)
check("CHANGELOG", re.search(r"^## APEX-Z (\d+\.\d+)", rd("CHANGELOG.md"), re.M).group(1), ev)
print("versions: engine", ev, "FAIL" if fails else "ok"); sys.exit(1 if fails else 0)
