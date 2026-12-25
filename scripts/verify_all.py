import json, os, re, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def chk(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: sys.exit(1)
s = json.load(open(os.path.join(BASE, "results/summary.json")))
chk(sum(s["counts"].values()) == s["sample"] == 1000, "counts sum to sample")
chk(s["headline_unweighted"]["n"] == s["determinable"], "determinable matches")
chk(len(s["positives"]) == s["headline_unweighted"]["k"], "positives list matches k")
tex = open(os.path.join(BASE, "paper/paper.tex")).read()
chk(not re.search(r"(?<!\\)%", tex.replace("\\%", "")), "no unescaped % in tex")
for key in re.findall(r"\\bibitem\{([^}]+)\}", tex):
    cited = any(key in g.split(",") for g in re.findall(r"\\cite\{([^}]+)\}", tex))
    chk(cited, f"cited {key}")
for doc in ("RESULTS_SUMMARY.md", "README.md"):
    t = open(os.path.join(BASE, doc)).read()
    chk(f"{s['headline_frame_weighted_pct']:.2f}" in t, f"headline in {doc}")
print("ALL PASS")
