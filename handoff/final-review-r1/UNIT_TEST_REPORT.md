# Unit test report

```
.............                                                            [100%]
13 passed in 1.09s
```

verify_all:
```
PASS counts sum to sample
PASS determinable matches
PASS positives list matches k
PASS no unescaped % in tex
PASS cited mobile
PASS cited checklist
PASS cited eslint
PASS cited toolkit
PASS cited scan60
PASS headline in RESULTS_SUMMARY.md
PASS headline in README.md
ALL PASS
```

## tests/test_core.py

```
import os, sys, json, subprocess, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from mobile_break.core import classify
from mobile_break.cli import check, main
M = {"isDesktopOnly": False}
def sb(u, t=None, att=None):
    return {"undef": {"status": u, "attempted": att or []}, "throw": {"status": t or u, "attempted": att or []}}
def test_strict():
    assert classify(M, sb("error", "mobile_unavailable", ["fs"])) == "strict_positive"
def test_unconditional():
    assert classify(M, sb("loaded", "mobile_unavailable", ["fs"])) == "unconditional_require"
def test_resolved():
    assert classify(M, sb("loaded")) == "resolved"
def test_indeterminate_no_attempt():
    assert classify(M, sb("error")) == "sandbox_indeterminate"
def test_desktop_only():
    assert classify({"isDesktopOnly": True}, None) == "desktop_only"
def test_missing():
    assert classify({}, None) == "isDesktopOnly_missing"
def test_sandbox_fs_deref_strict():
    status, _ = check(M, b"const fs=require('fs');fs.readFileSync('x');")
    assert status == "strict_positive"
def test_sandbox_fs_assign_only_unconditional():
    status, _ = check(M, b"const fs=require('fs');module.exports=class{};")
    assert status == "unconditional_require"
def test_sandbox_guarded_resolved():
    code = b"const {Platform}=require('obsidian');if(Platform.isDesktop){require('fs').readFileSync('x')}module.exports=class{};"
    status, _ = check(M, code)
    assert status == "resolved"
def test_sandbox_try_catch_resolved():
    status, _ = check(M, b"try{require('fs').readFileSync('x')}catch(e){}module.exports=class{};")
    assert status == "resolved"
def test_sandbox_codemirror_resolved():
    status, _ = check(M, b"const {StateField}=require('@codemirror/state');StateField.define({});module.exports=class{};")
    assert status == "resolved"
def test_cli_local_strict(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(M))
    (tmp_path / "main.js").write_text("const fs=require('fs');fs.readFileSync('x');")
    assert main([str(tmp_path)]) == 1
def test_cli_local_resolved(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(M))
    (tmp_path / "main.js").write_text("module.exports=class{};")
    assert main([str(tmp_path), "--json"]) == 0
```

## scripts/verify_all.py

```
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
```

## src/mobile_break/core.py

```
"""Classification logic shared by CLI and census analysis."""
def classify(manifest, sandbox):
    if not isinstance(manifest, dict):
        return "indeterminate"
    if manifest.get("isDesktopOnly") is True:
        return "desktop_only"
    if manifest.get("isDesktopOnly") is not False:
        return "isDesktopOnly_missing"
    if not sandbox:
        return "sandbox_indeterminate"
    undef = sandbox.get("undef", {})
    throw = sandbox.get("throw", {})
    if undef.get("status") == "error" and undef.get("attempted"):
        return "strict_positive"
    if throw.get("status") == "mobile_unavailable" and undef.get("status") == "loaded":
        return "unconditional_require"
    if undef.get("status") == "loaded":
        return "resolved"
    return "sandbox_indeterminate"

ELIGIBLE = {"strict_positive", "unconditional_require", "resolved", "sandbox_indeterminate", "oversize"}
DETERMINABLE = {"strict_positive", "unconditional_require", "resolved"}
```

## src/mobile_break/cli.py

```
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
```

## src/mobile_break/sandbox.js

```
const fs=require('fs'),vm=require('vm');
const BUILTIN=new Set(require('module').builtinModules.map(m=>m.replace(/^node:/,'')));
function isNode(id){return id==='electron'||id.startsWith('node:')||BUILTIN.has(id.split('/')[0]);}
class MobileUnavailable extends Error{constructor(id){super('MobileUnavailable:'+id);this.code='MOBILE_UNAVAILABLE';this.module=id;}}
function anyClass(name){return class{constructor(...a){this._a=a;} }; }
const Platform={isMobile:true,isDesktop:false,isIosApp:true,isAndroidApp:false,isMobileApp:true,isDesktopApp:false,isWin:false,isMacOS:false,isLinux:false,isSafari:true};
const obsidianBase={Platform,Plugin:anyClass('Plugin'),PluginSettingTab:anyClass('PST'),Setting:anyClass('Setting'),Modal:anyClass('Modal'),Notice:anyClass('Notice'),ItemView:anyClass('ItemView'),MarkdownView:anyClass('MarkdownView'),TFile:anyClass('TFile'),TFolder:anyClass('TFolder'),TAbstractFile:anyClass('TAF'),Component:anyClass('Component'),Events:anyClass('Events'),Vault:anyClass('Vault'),WorkspaceLeaf:anyClass('WL'),Menu:anyClass('Menu'),MenuItem:anyClass('MenuItem'),FuzzySuggestModal:anyClass('FSM'),SuggestModal:anyClass('SM'),AbstractInputSuggest:anyClass('AIS'),Editor:anyClass('Editor'),MarkdownRenderer:{render:()=>{},renderMarkdown:()=>{}},requestUrl:async()=>({status:200,text:'',json:{},arrayBuffer:new ArrayBuffer(0)}),request:async()=>'',normalizePath:p=>p,debounce:f=>f,setIcon:()=>{},addIcon:()=>{},getLanguage:()=>'en',moment:Object.assign((...a)=>({format:()=>'',valueOf:()=>0,locale:()=>({format:()=>''}),fromNow:()=>'',isValid:()=>true}),{unix:()=>({format:()=>''}),locale:()=>'en',duration:()=>({humanize:()=>''}),utc:(...a)=>({format:()=>'',valueOf:()=>0})}),apiVersion:'1.0.0',requireApiVersion:()=>true,loadMathJax:async()=>{},loadMermaid:async()=>{},loadPdfJs:async()=>{},parseYaml:()=>({}),stringifyYaml:()=>'',parseFrontMatterTags:()=>[],getAllTags:()=>[],prepareFuzzySearch:()=>()=>null,prepareSimpleSearch:()=>()=>null,sortSearchResults:()=>{},htmlToMarkdown:s=>s,editorInfoField:{},editorLivePreviewField:{},editorEditorField:{},editorViewField:{}};
const obsidian=new Proxy(obsidianBase,{get:(t,k)=>k in t?t[k]:anyClass(String(k))});
function domEl(){const el={style:{},classList:{add(){},remove(){},toggle(){},contains:()=>false},children:[],appendChild(c){return c;},append(){},prepend(){},remove(){},setAttribute(){},getAttribute:()=>null,addEventListener(){},removeEventListener(){},querySelector:()=>null,querySelectorAll:()=>[],createEl:()=>domEl(),createDiv:()=>domEl(),createSpan:()=>domEl(),setText(){},empty(){},addClass(){},removeClass(){},toggleClass(){},hasClass:()=>false,find:()=>null,findAll:()=>[],onClickEvent(){},instanceOf:()=>false};return new Proxy(el,{get:(t,k)=>k in t?t[k]:(typeof k==='string'?(()=>domEl()):undefined)});}
const documentStub={createElement:()=>domEl(),createElementNS:()=>domEl(),querySelector:()=>null,querySelectorAll:()=>[],getElementById:()=>null,body:domEl(),head:domEl(),documentElement:Object.assign(domEl(),{lang:'en'}),addEventListener(){},removeEventListener(){},createTextNode:t=>({textContent:t}),createEvent:()=>({initEvent(){}}),createDocumentFragment:()=>domEl()};
function generic(name){const f=function(...a){return generic(name+'()')};return new Proxy(f,{get:(t,k)=>{if(k==='prototype')return t.prototype;if(k===Symbol.toPrimitive)return()=>0;if(k==='length')return 0;return generic(name+'.'+String(k))},apply:()=>generic(name+'()'),construct:()=>generic(name+'{}')});}
const cmModule=new Proxy({},{get:(t,k)=>generic(String(k))});
function run(code,mode='throw'){
 const attempted=[];
 const module={exports:{}};
 const req=id=>{if(id==='obsidian')return obsidian; if(id.startsWith('@codemirror/')||id.startsWith('@lezer/')||id==='moment')return id==='moment'?obsidianBase.moment:cmModule; if(isNode(id)){attempted.push(id); if(mode==='undefined')return undefined; throw new MobileUnavailable(id);} const e=new Error('OtherModule:'+id);e.code='OTHER_MODULE';e.module=id;throw e;};
 const sandbox={module,exports:module.exports,require:req,console:{log(){},warn(){},error(){},info(){},debug(){}},setTimeout,clearTimeout,setInterval:()=>0,clearInterval(){},setImmediate,clearImmediate,queueMicrotask,document:documentStub,navigator:{userAgent:'Mozilla/5.0 (iPhone)',platform:'iPhone',language:'en',browserLanguage:'en',languages:['en']},localStorage:{getItem:()=>null,setItem(){},removeItem(){}},sessionStorage:{getItem:()=>null,setItem(){},removeItem(){}},location:{href:'app://obsidian.md/',protocol:'app:',host:'obsidian.md'},TransformStream:anyClass('TransformStream'),WritableStream:anyClass('WritableStream'),ReadableStream:anyClass('ReadableStream'),structuredClone:o=>JSON.parse(JSON.stringify(o)),Text:anyClass('Text'),CharacterData:anyClass('CharacterData'),DocumentType:anyClass('DocumentType'),DocumentFragment:anyClass('DocumentFragment'),Attr:anyClass('Attr'),NamedNodeMap:anyClass('NamedNodeMap'),NodeFilter:{SHOW_ALL:4294967295},DOMParser:anyClass('DOMParser'),Image:anyClass('Image'),Audio:anyClass('Audio'),HTMLCanvasElement:anyClass('HTMLCanvasElement'),CanvasRenderingContext2D:anyClass('CRC2D'),SVGElement:anyClass('SVGElement'),CSS:{escape:s=>s,supports:()=>false},EventTarget:anyClass('EventTarget'),addEventListener(){},removeEventListener(){},dispatchEvent:()=>true,innerWidth:390,innerHeight:844,devicePixelRatio:3,matchMedia:()=>({matches:false,addEventListener(){},removeEventListener(){}}),getComputedStyle:()=>({getPropertyValue:()=>''}),HTMLElement:anyClass('HTMLElement'),Element:anyClass('Element'),Node:anyClass('Node'),Event:anyClass('Event'),CustomEvent:anyClass('CustomEvent'),MutationObserver:anyClass('MO'),ResizeObserver:anyClass('RO'),IntersectionObserver:anyClass('IO'),requestAnimationFrame:cb=>0,cancelAnimationFrame(){},fetch:async()=>{throw new Error('network disabled')},XMLHttpRequest:anyClass('XHR'),WebSocket:anyClass('WS'),Worker:anyClass('Worker'),Blob:anyClass('Blob'),URL,URLSearchParams,TextEncoder,TextDecoder,atob,btoa,crypto:globalThis.crypto,performance,Intl,Buffer:undefined,process:undefined,global:undefined,__filename:'main.js',__dirname:'.'};
 sandbox.window=sandbox;sandbox.self=sandbox;sandbox.globalThis=sandbox;
 vm.createContext(sandbox);
 const wrapped='(function(exports,require,module,__filename,__dirname){'+code+'\n})';
 try{const fn=vm.runInContext(wrapped,sandbox,{timeout:2000,filename:'main.js'});fn(module.exports,req,module,'main.js','.');return{status:'loaded',attempted};}
 catch(e){if(e&&e.code==='MOBILE_UNAVAILABLE')return{status:'mobile_unavailable',module:e.module,attempted};if(e&&e.code==='OTHER_MODULE')return{status:'other_module',module:e.module,attempted};return{status:'error',error:String(e&&e.message||e).slice(0,300),attempted};}
}
if(require.main===module){const code=fs.readFileSync(process.argv[2],'utf8');console.log(JSON.stringify({throw:run(code,'throw'),undef:run(code,'undefined')}));}
module.exports={run,isNode,MobileUnavailable};
```

## scripts/analyze.py

```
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
```

## scripts/collect.py

```
import json,random,sys,os,hashlib,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor,as_completed
import urllib.request,urllib.error
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def fetch(url,cap=12_000_000):
    req=urllib.request.Request(url,headers={'User-Agent':'mobile-break-research/0.1'})
    with urllib.request.urlopen(req,timeout=20) as r:
        data=r.read(cap+1)
        return r.status,data
def one(p):
    rec={'id':p['id'],'repo':p['repo'],'author':p.get('author')}
    try:
        _,m=fetch(f"https://github.com/{p['repo']}/releases/latest/download/manifest.json",200000)
        man=json.loads(m); rec['manifest']={k:man.get(k) for k in ('id','version','isDesktopOnly','minAppVersion')}
    except Exception as e:
        rec['status']='manifest_fetch_error';rec['error']=str(e)[:200];return rec
    if man.get('isDesktopOnly') is not False:
        rec['status']='desktop_only' if man.get('isDesktopOnly') is True else 'isDesktopOnly_missing';return rec
    try:
        _,js=fetch(f"https://github.com/{p['repo']}/releases/latest/download/main.js")
    except Exception as e:
        rec['status']='main_fetch_error';rec['error']=str(e)[:200];return rec
    rec['main_bytes']=len(js);rec['main_sha256']=hashlib.sha256(js).hexdigest()
    if len(js)>12_000_000:
        rec['status']='oversize';return rec
    # static scan
    import re
    mods=re.findall(rb"""require\(\s*['\"]([^'\"]+)['\"]\s*\)""",js)
    rec['static_requires']=sorted(set(x.decode() for x in mods))[:50]
    with tempfile.NamedTemporaryFile(suffix='.js',delete=False,dir='/tmp') as f:
        f.write(js);path=f.name
    try:
        out=subprocess.run(['node',os.path.join(BASE,'src/mobile_break/sandbox.js'),path],capture_output=True,text=True,timeout=10)
        rec['sandbox']=json.loads(out.stdout.strip().splitlines()[-1]) if out.stdout.strip() else {'status':'error','error':out.stderr[:300]}
    except Exception as e:
        rec['sandbox']={'status':'error','error':str(e)[:200]}
    finally: os.unlink(path)
    sb=rec['sandbox'];u=sb.get('undef',{});t=sb.get('throw',{})
    if u.get('status')=='error' and u.get('attempted'):rec['status']='strict_positive'
    elif t.get('status')=='mobile_unavailable' and u.get('status')=='loaded':rec['status']='unconditional_require'
    elif u.get('status')=='loaded':rec['status']='resolved'
    else:rec['status']='sandbox_indeterminate'
    return rec
def main():
    mode=sys.argv[1]; seed=int(sys.argv[2]); n_top=int(sys.argv[3]); n_rest=int(sys.argv[4]); out=sys.argv[5]; top_pool=int(sys.argv[6]) if len(sys.argv)>6 else 100
    plugins=json.load(open(os.path.join(BASE,'data/community-plugins.json')))
    stats=json.load(open(os.path.join(BASE,'data/community-plugin-stats.json')))
    removed={x['id'] for x in json.load(open(os.path.join(BASE,'data/community-plugins-removed.json')))}
    plugins=[p for p in plugins if p['id'] not in removed]
    for p in plugins:
        st=stats.get(p['id'],{});p['_dl']=st.get('downloads',0);p['_upd']=st.get('updated')
    plugins.sort(key=lambda p:-p['_dl'])
    rng=random.Random(seed)
    top=rng.sample(plugins[:top_pool],n_top) if n_top else []
    rest=rng.sample(plugins[top_pool:],n_rest) if n_rest else []
    sample=top+rest
    print('sample',len(sample),'frame',len(plugins),flush=True)
    outpath=os.path.join(BASE,out); done=set()
    if os.path.exists(outpath):
        for line in open(outpath):
            try:done.add(json.loads(line)['id'])
            except:pass
    sample=[p for p in sample if p['id'] not in done]
    print('resume remaining',len(sample),flush=True)
    recs=[]
    with ThreadPoolExecutor(max_workers=32) as ex:
        futs={ex.submit(one,p):p for p in sample}
        with open(outpath,'a') as f:
            for fut in as_completed(futs):
                p=futs[fut];r=fut.result();r['downloads']=p['_dl'];r['updated']=p['_upd'];r['stratum']='top' if p in top else 'rest';recs.append(r);f.write(json.dumps(r)+'\n');f.flush()
    recs=[json.loads(l) for l in open(outpath)]
    from collections import Counter
    print(Counter(r['status'] for r in recs))
    for r in recs:
        if r['status']=='strict_positive':print(r['id'],r['repo'],r.get('sandbox'),r['manifest'])
if __name__=='__main__':main()
```

## data/manual_audit.json

```json
{
 "seed": 9603,
 "n": 40,
 "annotator": "single (Muse)",
 "cases": [
  {
   "id": "obsidian-reminder-plugin",
   "status": "strict_positive",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.10.5; throw=mobile_unavailable undef=error attempted=['electron'] error=Cannot read properties of undefined (reading 'get')"
  },
  {
   "id": "obsidian-another-quick-switcher",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v14.9.0; throw=mobile_unavailable undef=loaded attempted=['child_process'] error=None"
  },
  {
   "id": "url-into-selection",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.11.4; throw=mobile_unavailable undef=loaded attempted=['path'] error=None"
  },
  {
   "id": "obsidian-auto-link-title",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.5.5; throw=mobile_unavailable undef=loaded attempted=['electron'] error=None"
  },
  {
   "id": "code-styler",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.1.7; throw=mobile_unavailable undef=loaded attempted=['path'] error=None"
  },
  {
   "id": "obsidian-git",
   "status": "strict_positive",
   "agree": true,
   "note": "manifest isDesktopOnly=False v2.45.0; throw=mobile_unavailable undef=error attempted=['path', 'child_process', 'os', 'fs/promises'] error=Cannot read properties of undefined (reading 'get')"
  },
  {
   "id": "obsidian-custom-attachment-location",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v17.7.0; throw=mobile_unavailable undef=loaded attempted=['electron', 'electron'] error=None"
  },
  {
   "id": "metadata-menu",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.8.12; throw=mobile_unavailable undef=loaded attempted=['timers/promises', 'timers/promises', 'timers/promises', 'timers/promises'] error=None"
  },
  {
   "id": "obsidian-link-embed",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v2.10.5; throw=mobile_unavailable undef=loaded attempted=['path', 'crypto', 'electron'] error=None"
  },
  {
   "id": "obsidian-map-view",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v6.1.4; throw=mobile_unavailable undef=loaded attempted=['path', 'child_process'] error=None"
  },
  {
   "id": "obsidian-markmind",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v3.7.5; throw=mobile_unavailable undef=loaded attempted=['electron', 'fs', 'crypto', 'path'] error=None"
  },
  {
   "id": "latex-compiler",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.7; throw=mobile_unavailable undef=loaded attempted=['electron'] error=None"
  },
  {
   "id": "simple-graph-builder",
   "status": "strict_positive",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.12.4; throw=mobile_unavailable undef=error attempted=['events'] error=Cannot read properties of undefined (reading 'EventEmitter')"
  },
  {
   "id": "lighthouse",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.3.0; throw=mobile_unavailable undef=loaded attempted=['path'] error=None"
  },
  {
   "id": "github-wiki-sync",
   "status": "strict_positive",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.1.0; throw=mobile_unavailable undef=error attempted=['buffer'] error=Cannot read properties of undefined (reading 'Buffer')"
  },
  {
   "id": "local-media-embedder",
   "status": "unconditional_require",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.1.4; throw=mobile_unavailable undef=loaded attempted=['fs', 'path'] error=None"
  },
  {
   "id": "s3-attachments-storage",
   "status": "strict_positive",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.1.2; throw=mobile_unavailable undef=error attempted=['http', 'fs', 'path', 'stream'] error=Cannot read properties of undefined (reading 'EventEmitter')"
  },
  {
   "id": "latex-references",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "zettelkasten-outliner",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.2; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "floating-toc",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v2.7.1; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "mdbridge",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.9.4; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "obsidian42-brat",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v2.2.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "binderwise",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.2.2; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "obsidian-annotator",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.3.10; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "folder-note-plugin",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.7.3; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "obsidian-relative-line-numbers",
   "status": "sandbox_indeterminate",
   "agree": true,
   "note": "manifest isDesktopOnly=False v3.0.0; throw=error undef=error attempted=[] error=import_state.Compartment is not a constructor"
  },
  {
   "id": "tiff-viewer",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.2.6; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "scribe-of-lagash-visualization",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.1.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "smart-relations",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.1.2; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "wayfinder",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.1.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "deepseek-chat",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.2.1; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "better-mermaid",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.8; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "sitelen-pona",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.1; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "smart-link-alias",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "vault-stickies-bridge",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.4.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "mark-kit",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.1.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "meld-encrypt",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v3.1.1; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "canvas-mindmap",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.2; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "shortcut-bar",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v0.2.0; throw=loaded undef=loaded attempted=[] error=None"
  },
  {
   "id": "custom-counter",
   "status": "resolved",
   "agree": true,
   "note": "manifest isDesktopOnly=False v1.0.1; throw=loaded undef=loaded attempted=[] error=None"
  }
 ]
}```
