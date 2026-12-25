import argparse, json, os, subprocess, sys, tempfile, urllib.request
from .core import classify
SANDBOX = os.path.join(os.path.dirname(__file__), "sandbox.js")
def fetch(url, cap=12_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "mobile-break/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(cap + 1)
def check(manifest, js_bytes):
    with tempfile.NamedTemporaryFile(suffix=".js", delete=False) as f:
        f.write(js_bytes); path = f.name
    try:
        out = subprocess.run(["node", SANDBOX, path], capture_output=True, text=True, timeout=15)
        sandbox = json.loads(out.stdout.strip().splitlines()[-1])
    finally:
        os.unlink(path)
    return classify(manifest, sandbox), sandbox
def main(argv=None):
    ap = argparse.ArgumentParser(prog="mobile-break", description="Check whether an Obsidian plugin declaring isDesktopOnly:false breaks at load time without Node/Electron.")
    ap.add_argument("target", help="GitHub owner/repo, or local directory containing manifest.json and main.js")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if os.path.isdir(a.target):
            manifest = json.load(open(os.path.join(a.target, "manifest.json")))
            js = open(os.path.join(a.target, "main.js"), "rb").read()
        elif "/" in a.target and " " not in a.target:
            manifest = json.loads(fetch(f"https://github.com/{a.target}/releases/latest/download/manifest.json", 200000))
            if manifest.get("isDesktopOnly") is not False:
                status, sandbox = classify(manifest, None), None
                print(json.dumps({"target": a.target, "status": status, "manifest": manifest}) if a.json else f"{a.target}: {status}")
                return 0
            js = fetch(f"https://github.com/{a.target}/releases/latest/download/main.js")
        else:
            ap.error("target must be owner/repo or a local directory")
        if len(js) > 12_000_000:
            status, sandbox = "oversize", None
        else:
            status, sandbox = check(manifest, js)
    except Exception as e:
        print(json.dumps({"target": a.target, "status": "indeterminate", "error": str(e)}) if a.json else f"{a.target}: indeterminate ({e})")
        return 2
    if a.json:
        print(json.dumps({"target": a.target, "status": status, "manifest": manifest, "sandbox": sandbox}))
    else:
        print(f"{a.target}: {status}")
        if sandbox:
            print(f"  undef-model: {sandbox['undef']}  throw-model: {sandbox['throw']}")
    return 1 if status == "strict_positive" else (2 if status in ("sandbox_indeterminate", "oversize") else 0)
if __name__ == "__main__":
    sys.exit(main())
