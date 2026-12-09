import re,sys,json,subprocess,urllib.parse,concurrent.futures as cf
UA='Mozilla/5.0 (Web0S; Linux/SmartTV) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/79 Safari/537.36 WebAppManager'
def curl(u,rng=None,m=8,maxb=400000):
    cmd=['curl','-sL','-m',str(m),'-A',UA,'-w','\n%{http_code}','--max-filesize',str(maxb)]
    if rng: cmd+=['-r',rng]
    cmd.append(u)
    try: o=subprocess.run(cmd,capture_output=True,timeout=m+4).stdout
    except Exception: return 0,b''
    b,_,c=o.rpartition(b'\n')
    try: return int(c),b
    except: return 0,b
def segget(u):
    import subprocess
    try:
        p=subprocess.Popen(['curl','-sL','-m','10','-A',UA,'-o','-','-w','\n__%{http_code}',u],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        buf=b''
        while len(buf)<30000:
            c=p.stdout.read(8192)
            if not c: break
            buf+=c
        p.kill()
        m=re.search(rb'\n__(\d+)$',buf)
        if m: return int(m.group(1)),len(buf)-len(m.group(0))
        return 200,len(buf)
    except Exception: return 0,0
def deep(u):
    try:
        if 'youtube.com' in u or 'ok.ru' in u or 'iframe' in u: return 'SKIP-page'
        cur=u
        for _ in range(3):
            code,b=curl(cur,m=8)
            if code not in (200,206): return 'HTTP%s'%code
            t=b.decode('utf8','ignore')
            if '<MPD' in t: return 'OK-dash'
            if '#EXTM3U' not in t: return 'NOTM3U'
            lines=[x.strip() for x in t.splitlines() if x.strip() and not x.startswith('#')]
            if not lines: return 'NOSEG'
            if '#EXT-X-STREAM-INF' in t:
                # choose first variant
                cur=urllib.parse.urljoin(cur,lines[0]); continue
            seg=urllib.parse.urljoin(cur,lines[-1] if len(lines)>1 else lines[0])
            if 'block' in seg.lower() or 'ENDLIST' in t or 'stub' in seg.lower(): return 'STUB'
            c2,n2=segget(seg)
            if c2 in (200,206) and n2>5000: return 'OK'
            return 'SEG%s/%d'%(c2,n2)
        return 'LOOP'
    except Exception as e: return 'ERR'
def parse(f):
    L=open(f,encoding='utf-8',errors='ignore').read().splitlines(); r=[]
    for i,l in enumerate(L):
        if l.startswith('#EXTINF'):
            j=i+1
            while j<len(L) and L[j].startswith('#'): j+=1
            if j<len(L) and L[j].startswith('http'):
                m=re.search(r'tvg-id="([^"]*)"',l); r.append((l.split(',')[-1].strip(),(m.group(1) if m else '').split('@')[0],L[j].strip(),l))
    return r
if __name__=='__main__':
    items=parse(sys.argv[1])
    with cf.ThreadPoolExecutor(20) as ex: res=list(ex.map(lambda x:deep(x[2]),items))
    for (n,t,u,_),r in zip(items,res): print(r,'|',n,'|',u)
