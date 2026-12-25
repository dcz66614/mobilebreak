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
