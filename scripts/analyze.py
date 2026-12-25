import json, os, sys, math, datetime
from collections import Counter, defaultdict
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))
from mobile_break.core import classify, DETERMINABLE
W_REST = 11945 / 800
def load(name):
    return [json.loads(l) for l in open(os.path.join(BASE, "data", name))]
def wilson(k, n, z=1.959964):
    if n == 0: return [0.0, 0.0]
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0, c - h), 2), round(100 * min(1, c + h), 2)]
def rate(recs, pred=lambda r: True):
    det = [r for r in recs if r["status"] in DETERMINABLE and pred(r)]
    pos = [r for r in det if r["status"] in ("strict_positive", "unconditional_require")]
    strict = [r for r in det if r["status"] == "strict_positive"]
    return {"k": len(pos), "strict_k": len(strict), "n": len(det),
            "pct": round(100 * len(pos) / len(det), 2) if det else None,
            "strict_pct": round(100 * len(strict) / len(det), 2) if det else None,
            "wilson95": wilson(len(pos), len(det))}
def main():
    recs = load("main_records.jsonl")
    for r in recs:
        if r.get("sandbox") and r.get("manifest"):
            r["status"] = classify(r["manifest"], r["sandbox"])
    assert len(recs) == 1000, len(recs)
    counts = Counter(r["status"] for r in recs)
    det = [r for r in recs if r["status"] in DETERMINABLE]
    pos = [r for r in det if r["status"] in ("strict_positive", "unconditional_require")]
    # frame-weighted ratio estimator
    def w(r): return 1.0 if r["stratum"] == "top" else W_REST
    wp = sum(w(r) for r in pos); wd = sum(w(r) for r in det)
    ws = sum(w(r) for r in det if r["status"] == "strict_positive")
    # download-weighted
    dp = sum(r["downloads"] for r in pos); dd = sum(r["downloads"] for r in det)
    def yr(r):
        return datetime.datetime.fromtimestamp(r["updated"] / 1000, datetime.timezone.utc).year if r.get("updated") else None
    def after(r, y, m=1, d=1):
        return r.get("updated") and r["updated"] >= datetime.datetime(y, m, d, tzinfo=datetime.timezone.utc).timestamp() * 1000
    authors = Counter(r["author"] for r in pos)
    top_author = authors.most_common(1)[0] if authors else (None, 0)
    modules = Counter()
    for r in pos:
        att = r["sandbox"]["undef"].get("attempted") or r["sandbox"]["throw"].get("attempted") or []
        if att: modules[att[0].replace("node:", "")] += 1
    eligible = [r for r in recs if r["status"] in DETERMINABLE | {"sandbox_indeterminate", "oversize"}]
    unknown = len(eligible) - len(det)
    summary = {
        "frame": 12145, "sample": len(recs), "seed": 9602,
        "counts": dict(counts),
        "eligible": len(eligible), "determinable": len(det),
        "headline_unweighted": rate(recs),
        "headline_frame_weighted_pct": round(100 * wp / wd, 2),
        "strict_frame_weighted_pct": round(100 * ws / wd, 2),
        "estimated_determinable_in_frame": round(wd),
        "estimated_positives_in_frame": round(wp),
        "download_weighted_pct": round(100 * dp / dd, 2) if dd else None,
        "by_stratum": {s: rate(recs, lambda r, s=s: r["stratum"] == s) for s in ("top", "rest")},
        "recent_2025plus": rate(recs, lambda r: after(r, 2025)),
        "pre_2025": rate(recs, lambda r: r.get("updated") and not after(r, 2025)),
        "after_2026_05_12": rate(recs, lambda r: after(r, 2026, 5, 12)),
        "before_2026_05_12": rate(recs, lambda r: r.get("updated") and not after(r, 2026, 5, 12)),
        "leave_top_author_out": rate(recs, lambda r: r["author"] != top_author[0]),
        "top_author": {"author": top_author[0], "positives": top_author[1]},
        "positive_authors": len(authors),
        "first_attempted_module": dict(modules.most_common()),
        "manski_eligible_pct": [round(100 * len(pos) / len(eligible), 2),
                                 round(100 * (len(pos) + unknown) / len(eligible), 2)] if eligible else None,
        "positives": [{"id": r["id"], "repo": r["repo"], "author": r["author"], "status": r["status"],
                       "version": r["manifest"].get("version"), "downloads": r["downloads"],
                       "updated": datetime.datetime.fromtimestamp(r["updated"] / 1000, datetime.timezone.utc).date().isoformat() if r.get("updated") else None,
                       "attempted": (r["sandbox"]["undef"].get("attempted") or [])[:5],
                       "undef_error": r["sandbox"]["undef"].get("error")} for r in sorted(pos, key=lambda x: -x["downloads"])],
    }
    os.makedirs(os.path.join(BASE, "results"), exist_ok=True)
    with open(os.path.join(BASE, "results", "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "positives"}, indent=1))
    for p in summary["positives"]: print(p)
if __name__ == "__main__":
    main()
