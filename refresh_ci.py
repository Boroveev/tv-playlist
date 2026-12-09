#!/usr/bin/env python3
"""GitHub Actions refresher for ru.m3u8 (runner is NOT in Turkey, so it must be conservative).
The Mac in Turkey is authoritative (it pushes its fully verified result here when it is on).
Here we only do geo-neutral maintenance:
  1. refresh expiring tokens (wmsAuthSign / token=) of the SAME resource from the public lists;
  2. replace an entry only when it is provably dead for everybody (HTTP 404/410 or geo-block stub)
     and a candidate for the same federal channel passes live-segment + stub + frame checks here.
Anything ambiguous (timeouts, 403, geo) is kept as is. Entries are never dropped."""
import re,os,sys,subprocess,urllib.request,shutil
from deep import deep,parse
SRC={'dimonovich.m3u':'https://raw.githubusercontent.com/Dimonovich/TV/Dimonovich/FREE/TV',
     'iptvorg_ru.m3u':'https://iptv-org.github.io/iptv/countries/ru.m3u',
     'iptvorg_rus.m3u':'https://iptv-org.github.io/iptv/languages/rus.m3u',
     'freetv_ru.m3u8':'https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_russia.m3u8'}
os.makedirs('src',exist_ok=True)
for f,u in SRC.items():
    try:
        b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
        if b'#EXTINF' in b[:3000]: open('src/'+f,'wb').write(b)
    except Exception as e: print('fetch fail',f,e)
FF=shutil.which('ffmpeg')
def key(u):
    u=re.sub(r'(wmsAuthSign|token)=[^&]*','',u); u=re.sub(r'&+','&',u); return re.sub(r'[?&]+$','',u).replace('?&','?')
def tokenized(u): return bool(re.search(r'wmsAuthSign=|[?&]token=',u))
FED={'Первый канал':r'^(первый канал|channel one( \(russia\))?( europa)?)$','Матч ТВ':r'^матч( тв)?$','Пятый канал':r'^пятый канал$',
 'Россия-24':r'^(россия[ -]?24|russia[ -]?24)$','Карусель':r'^карусель$','ОТР':r'^(отр|otr)$','ТВ Центр':r'^(тв ?центр|твц)$',
 'Рен ТВ':r'^(рен ?тв)$','Спас':r'^спас$','СТС':r'^(стс)$','Домашний':r'^домашний$','ТВ-3':r'^(тв-?3)$','Пятница!':r'^(пятница!?)$',
 'ТНТ':r'^(тнт)$','Муз-ТВ':r'^(муз ?-?тв|муз тв)$','Че':r'^че!?$','Ю':r'^ю$','НТВ':r'^нтв$'}
def norm(n):
    n=re.sub(r'\s*[\(\[].*?[\)\]]','',n).lower(); n=re.sub(r'\bhd\b|\bsd\b','',n); return re.sub(r'\s+',' ',n).strip(' Ⓢ')
def bad(n,u): return bool(re.search(r'\+\d|\(\+',n)) or 'ngenix' in u or 'zabava' in u or u.startswith('rtmp')
cand_by_key={}; pool={}
for f in SRC:
    p='src/'+f
    if not os.path.exists(p): continue
    for n,tid,u,l in parse(p):
        cand_by_key[key(u)]=u
        if bad(n,u): continue
        nn=norm(n)
        for k,rx in FED.items():
            if re.search(rx,nn): pool.setdefault(k,{})[u]=n
def frame_ok(u):
    if not FF: return False
    out='/tmp/fr.jpg'
    if os.path.exists(out): os.remove(out)
    try: subprocess.run([FF,'-y','-loglevel','error','-user_agent','Mozilla/5.0','-rw_timeout','8000000','-i',u,'-t','8','-frames:v','1','-vf','scale=64:-1',out],timeout=30,capture_output=True)
    except Exception: return False
    return os.path.exists(out) and os.path.getsize(out)>500
def score(u):
    if re.search(r'smotrim|cdn\.ntv\.ru|tvzvezda|matchtv\.ru|tvc-hls|vgtrk',u): return 0
    if tokenized(u): return 3
    if 'thestream.cyou' in u or 'tuva.ru' in u: return 1
    return 2
L=open('ru.m3u8',encoding='utf-8').read().splitlines()
changed=0; i=0
while i<len(L):
    if not L[i].startswith('#EXTINF'): i+=1; continue
    name=re.sub(r'\s*[ⒸⒼⓈⓋⓎⓄ]+\s*$','',L[i].split(',')[-1]).strip(); cur=L[i+1]
    if tokenized(cur):
        fresh=cand_by_key.get(key(cur))
        if fresh and fresh!=cur:
            print('token refresh:',name); L[i+1]=cur=fresh; changed+=1
    r=deep(cur)
    if r in ('STUB','HTTP404','HTTP410'):
        k=next((k for k in FED if k==name or k.split(' (')[0]==name.split(' (')[0]),None)
        for u in sorted(pool.get(k,{}),key=score) if k else []:
            if u==cur: continue
            if deep(u).startswith('OK') and frame_ok(u):
                print('replace dead (%s):'%r,name,'->',u[:80]); L[i+1]=u; changed+=1; break
        else: print('dead but no replacement:',name,r)
    i+=2
if changed:
    open('ru.m3u8','w',encoding='utf-8').write('\n'.join(L)+'\n')
print('changed',changed)
