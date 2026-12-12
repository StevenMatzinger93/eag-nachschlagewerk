import re, json, os, glob, math, collections, html, base64, unicodedata
import sys
# Aufruf: python build.py <quellen-ordner> <cache-ordner>
Q=sys.argv[1]; N=sys.argv[2]
CFG=json.load(open(os.path.join(Q,'dokumente.json'),encoding='utf-8'))
def did(e): return re.sub(r'[^A-Za-z0-9_-]','_',os.path.splitext(e['datei'])[0])
META={did(e):(e['name'],e['kuerzel'],e['art']) for e in CFG['dokumente']}
FIXCH={did(e):e.get('kapitel') for e in CFG['dokumente']}
ORDER=list(META)
def fold(s):  # 1:1 char fold for search
    out=[]
    for c in s:
        if c=='ß': out.append('s'); continue
        d=unicodedata.normalize('NFD',c)[0]
        out.append(d.lower() if len(d)==1 else c.lower())
    return ''.join(out)

def parse(id):
    h=open(f'{N}/bbox/{id}.html',encoding='utf-8').read()
    pages=[]
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>',h,re.S):
        W,H=float(pm.group(1)),float(pm.group(2)); blocks=[]
        for bm in re.finditer(r'<block [^>]*>(.*?)</block>',pm.group(3),re.S):
            lines=[]
            for lm in re.finditer(r'<line [^>]*>(.*?)</line>',bm.group(1),re.S):
                ws=[(float(a),float(b),float(c),float(d),html.unescape(t)) for a,b,c,d,t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',lm.group(1))]
                if ws: lines.append(ws)
            if lines: blocks.append(lines)
        pages.append(dict(W=W,H=H,blocks=blocks))
    return pages

def rows_of(page):  # visual rows: merge words with similar y
    ws=[w for b in page['blocks'] for l in b for w in l]
    ws.sort(key=lambda w:(round(w[1]),w[0])); rows=[]
    for w in ws:
        for r in rows:
            if abs(r['y']-w[1])<2.5 and abs(r['h']-(w[3]-w[1]))<3: r['w'].append(w); break
        else: rows.append(dict(y=w[1],h=w[3]-w[1],w=[w]))
    for r in rows:
        r['w'].sort(key=lambda w:w[0]); r['t']=' '.join(w[4] for w in r['w']); r['x']=r['w'][0][0]
    rows.sort(key=lambda r:r['y']); return rows

FOOT=re.compile((CFG['kopf_fuss_muster']+'|' if CFG.get('kopf_fuss_muster') else '')+r'(\.docx?\b.*Seite \d+ von \d+)|(©\s*\d{4} sfb)|^'+re.escape(CFG.get('fach','###'))+r' [|│]',re.I)
docs=[]; SECS=[]; BLOCKS=[]; TITLES=[]; CH={}
# ---------- TOC of Lehrheft
toc=open(f'{N}/toc.txt',encoding='utf-8').read()
# Zeilenumbrüche in Einträgen zusammenfügen (Eintrag ohne Punkte + Folgezeile ohne Nummer)
_tl=[l.strip() for l in toc.splitlines()]; _j=[]
for l in _tl:
    if _j and l and not re.match(r'^\d+(\.\d+)*\s',l) and re.search(r'\.{3,}',l) and re.match(r'^\d+(\.\d+)*\s',_j[-1]) and not re.search(r'\.{3,}',_j[-1]):
        _j[-1]=_j[-1]+' '+l
    else: _j.append(l)
toc='\n'.join(_j)
rows=re.findall(r'^(\d+(?:\.\d+)*)\s+(.+?)\s*\.{3,}\s*(\d+)(?:\s*[–-]\s*\d+)?\s*$',toc,re.M)
tocE=[]; in16=False
for num,t,p in rows:
    if '.' not in num and re.search(r'L(ö|oe)sung',t): in16=num; tocE.append(dict(num=num,t=t,p=int(p),ch=num,lvl=1)); continue
    if in16: tocE.append(dict(num=num,t=t,p=int(p),ch=in16,lvl=2+num.count('.'),disp=in16+' › '+num))
    else: tocE.append(dict(num=num,t=t,p=int(p),ch=num.split('.')[0],lvl=1+num.count('.')))
for e in tocE:
    if e['lvl']==1: CH[e['ch']]=e['t']
report=dict(titles_unsure=[],img_pages=[],heading_notfound=[])
gpage=0; IMGS=[]; SOLCH=None; LHOFF=1
all_lh_ch_text=collections.defaultdict(list)
for di,id in enumerate(ORDER):
    name,short,kind=META[id]; pages=parse(id)
    imgs=sorted(glob.glob(f'{N}/img/{id}/p-*.webp'))
    assert len(imgs)==len(pages),(id,len(imgs),len(pages))
    D=dict(n=name,k=short,kind=kind,pages=[],g0=gpage,id=id,chfix=bool(FIXCH.get(id)) or kind in ('lh','loes','code'))
    prow=[rows_of(p) for p in pages]
    # printed page labels
    norig=0
    for pi,p in enumerate(pages):
        lab=''
        for r in prow[pi]:
            if r['y']<60:
                m=re.search(r'[|│]\s*(\d+[a-z]?)\s*$',r['t']) or re.match(r'^(\d+)\s*[|│]',r['t'])
                if m: lab=m.group(1)
        cont=any(r['y']<60 and 'Lösungen zu Seite' in r['t'] for r in prow[pi])  # eingefügte Lösungsseite
        if kind!='lh':
            if cont and re.fullmatch(r'\d+[a-z]',lab or ''): pass
            else: norig+=1; lab=str(norig)
        D['pages'].append(dict(r=round(p['H']/p['W'],4),l=lab or ('U'+str(pi+1))))
        IMGS.append(base64.b64encode(open(imgs[pi],'rb').read()).decode())
    # header/footer filter
    rep=collections.Counter()
    for pi,rs in enumerate(prow):
        for r in rs:
            if r['y']<0.09*pages[pi]['H'] or r['y']>0.9*pages[pi]['H']: rep[re.sub(r'\d+','#',r['t'])]+=1
    def is_hf(pi,y,t):
        H=pages[pi]['H']
        if FOOT.search(t): return True
        if kind=='tb': return y>0.95*H   # Folien: Titel oben nicht als Kopfzeile behandeln
        if (y<0.09*H or y>0.9*H) and (rep[re.sub(r'\d+','#',t)]>=2 or re.fullmatch(r'\d{1,3}',t.strip())): return True
        if kind=='lh' and (y<55 or y>800): return True
        return False
    # sections
    secs=[]
    if kind=='lh':
        offs=collections.Counter(pi-int(p['l']) for pi,p in enumerate(D['pages']) if p['l'].isdigit())
        LHOFF=offs.most_common(1)[0][0] if offs else 1
        LAB={p['l']:pi for pi,p in enumerate(D['pages'])}
        for e in tocE:
            pi=LAB.get(str(e['p']),e['p']+LHOFF); y=None
            for cand in (pi,pi+1,pi-1,pi-2,pi+2):
                if not 0<=cand<len(pages): continue
                for r in prow[cand]:
                    tw=r['t'].split()
                    if tw and tw[0].rstrip('.')==e['num'] and len(tw)>1 and fold(tw[1])[:4]==fold(e['t'].split()[0])[:4]:
                        y=r['y']; pi=cand; break
                if y is not None: break
            if y is None:
                report['heading_notfound'].append(e['num']+' '+e['t']); y=0; pi=LAB.get(str(e['p']),e['p']+LHOFF)
            secs.append(dict(p=pi,y=y,num=e.get('disp',e['num']),t=e['t'],lvl=e['lvl'],ch=e['ch'],toc=1))
        # Aufgaben in Lösungsvorschlägen
        sol=[s for s in secs if s['lvl']==1 and re.search(r'L(ö|oe)sung',s['t'])]
        start16=sol[0]['p'] if sol else len(pages)
        SOLCH=sol[0]['num'] if sol else None
        extra=[]
        for pi in range(start16,len(pages)):
            for r in prow[pi]:
                m=re.match(r'^(\d{1,2})\.\s+(.*)',r['t'])
                if m and r['x']<215 and not is_hf(pi,r['y'],r['t']) and len(m.group(2))>3:
                    extra.append(dict(p=pi,y=r['y']-0.5,num='',t=f"Aufgabe {m.group(1)}: {m.group(2)[:70]}",lvl=9,ch=SOLCH,task=1))
        secs+=extra
        secs.append(dict(p=0,y=-1,num='',t='Titelseite, Impressum, Inhaltsverzeichnis',lvl=1,ch='0'))
    elif kind in ('loes','code'):
        cur=None
        for pi,rs in enumerate(prow):
            cand=[r for r in rs if not is_hf(pi,r['y'],r['t'])]
            hs=sorted(r['h'] for r in cand); body=hs[len(hs)//2] if hs else 10
            first=None
            for r in cand:
                t=r['t']
                if kind=='code':
                    m=re.match(r'^\d+\s+//\s*Schritt\s+(\d+)\s*\((.+?)\)',t)
                    if m: secs.append(dict(p=pi,y=r['y']-0.5,num='',t=f"Schritt {m.group(1)}: {m.group(2)}",lvl=3,ch=FIXCH.get(id),task=1))
                    continue
                if r['h']>=body*1.15 and not t.startswith('Lösungsheft EAG'):
                    if t.startswith('Teil '): continue
                    m3=re.match(r'^(\d+(?:\.\d+)+)\s+(.+)',t) or re.match(r'^Kap\.\s+(\d+)\s+(.+)',t)
                    if m3: cur=dict(p=pi,y=r['y']-0.5,num=m3.group(1),t=m3.group(2),lvl=2,ch=m3.group(1).split('.')[0])
                    else: cur=dict(p=pi,y=r['y']-0.5,num='',t=t,lvl=2,ch=None)
                    secs.append(cur); first=first or (cur['num']+' '+cur['t']).strip()
                    continue
                m=re.match(r'^(\d{1,2}[a-z]?|[A-Z][A-Z0-9]{0,3}(?: S\.\d+)?(?: [a-z])?)\.\s+(.*)',t)
                if m and r['x']<110 and cur is not None:
                    secs.append(dict(p=pi,y=r['y']-0.5,num='',t=f"Frage {m.group(1)}: {m.group(2)[:70]}",lvl=3,ch=cur['ch'],task=1,parent=cur['num'] or cur['t']))
            ptitle=first or (name if kind=='code' else (([x for x in secs if x['lvl']==2 and x['p']<pi] or [dict(num='',t='')])[-1]['t']))
            if kind=='loes' and not first and pi>0:
                prev=[x for x in secs if x['lvl']==2 and x['p']<pi]
                if prev: ptitle='Fortsetzung: '+((prev[-1]['num']+' ') if prev[-1]['num'] else '')+prev[-1]['t']
            if kind=='code': ptitle=short+' (Seite %d)'%(pi+1)
            D['pages'][pi]['t']=ptitle
            TITLES.append(dict(d=di,p=pi,y=0,t=ptitle,kind='Seite'))
        if kind=='code': D['ch']=('Kapitel '+FIXCH[id]) if FIXCH.get(id) else 'ohne Kapitelzuordnung'
        else: D['ch']='alle Kapitel'
    else:
        cur_ch=None
        for pi,rs in enumerate(prow):
            hs=[r['h'] for r in rs if not is_hf(pi,r['y'],r['t'])]
            body=sorted(hs)[len(hs)//2] if hs else 10
            cand=[r for r in rs if not is_hf(pi,r['y'],r['t'])]
            if cand:
                mh=max(r['h'] for r in cand); tr=[r for r in cand if r['h']>=mh-0.5][0]
                unsure = mh<body*1.12 and not re.match(r'(Lösung|Antwort)',tr['t'])
                if kind=='tb':   # Folien: Titel ist die oberste Zeile
                    top=[r for r in cand if r['y']<0.15*pages[pi]['H'] and len(r['t'])>3]
                    if top: tr=top[0]; mh=tr['h']; unsure=False
                lz=[r for r in cand if re.match(r'^Lösungen zu Seite',r['t'])]
                if lz: tr=lz[0]; unsure=False
                elif re.match(r'^\[(LH|ERG)',tr['t']):
                    tr=None; unsure=False   # Seite enthält nur eingetragene Antworten (z. B. Bilder mit Lösung)
                ptitle=tr['t'][:90] if tr else re.sub(r'\s*\(.*?\)\s*$','',name)+' – Seite %d'%(pi+1)
                secs.append(dict(p=pi,y=-1,num='',t=ptitle,lvl=2,ch=None,pagehead=1,unsure=unsure))
            ans = any(re.match(r'^(Antworten|Lösung)',r['t']) for r in cand[:3])
            for r in cand:
                t=r['t']
                m=re.match(r'^(\d{1,2})[\.\)]\s+(.*)',t)
                m2=re.match(r'^Aufgabe\s+(\d+)\s*:?\s*(.*)',t)
                m3=re.match(r'^(\d+\.\d+(?:\.\d+)*)\s+(.+)',t)
                if m3 and r['h']>body*1.05:
                    secs.append(dict(p=pi,y=r['y']-0.5,num=m3.group(1),t=m3.group(2),lvl=2+m3.group(1).count('.'),ch=None))
                elif (m and r['x']<100) or m2:
                    mm=m or m2; q=re.sub(r'(\s+\d)+\s*$','',mm.group(2))[:70]
                    lab=('Antwort' if ans else ('Lösung Aufgabe' if (m2 and ans) else 'Aufgabe' if kind!='wf' else 'Frage'))
                    if m2: lab='Lösung Aufgabe' if ans else 'Aufgabe'
                    secs.append(dict(p=pi,y=r['y']-0.5,num='',t=f"{lab} {mm.group(1)}"+(f": {q}" if q else ''),lvl=3,ch=None,task=1))
    secs.sort(key=lambda s:(s['p'],s['y']))
    for k,x in enumerate(secs):
        if not x.get('pagehead'): continue
        if x['unsure']:
            onp=[z for z in secs if z['p']==x['p'] and z['num']]
            prev=[z for z in secs[:k] if not z.get('pagehead')]
            if onp: x['t']=onp[0]['num']+' '+onp[0]['t']
            elif prev: x['t']='Fortsetzung: '+((prev[-1]['num']+' ') if prev[-1]['num'] else '')+prev[-1]['t']
            report['titles_unsure'].append(f"{short} S.{x['p']+1}: {x['t']}")
        TITLES.append(dict(d=di,p=x['p'],y=0,t=x['t'],kind='Seite'))
        D['pages'][x['p']]['t']=x['t']
        x['t']='Seite %s: '%D['pages'][x['p']]['l']+x['t']
    s0=len(SECS)
    for s in secs: s['d']=di; SECS.append(s)
    # blocks
    for pi,p in enumerate(pages):
        for b in p['blocks']:
            words=[]
            for li,l in enumerate(b):
                for wi,w in enumerate(l):
                    if is_hf(pi,w[1],' '.join(x[4] for x in l)): continue
                    words.append((w,wi==len(l)-1))
            if not words: continue
            txt='';offs=[];boxes=[]
            for k,(w,eol) in enumerate(words):
                t=w[4]
                if txt and not (txt.endswith('­')):
                    pass
                offs.append(len(txt))
                nxt=words[k+1][0][4] if k+1<len(words) else ''
                if eol and t.endswith('-') and len(t)>2 and nxt[:1].islower():
                    txt+=t[:-1]
                else:
                    txt+=t+(' ' if k+1<len(words) else '')
                sc=1000/p['W']
                boxes+= [round(w[0]*sc),round(w[1]*sc),round(w[2]*sc),round(w[3]*sc)]
            if '.....' in txt: continue
            y0=min(w[0][1] for w in words)
            # section
            si=None
            for j in range(s0,len(SECS)):
                s=SECS[j]
                if (s['p'],s['y'])<=(pi,y0+2): si=j
            BLOCKS.append([di,pi,si,txt,offs,boxes])
            if kind=='lh' and si is not None and SECS[si]['ch'] not in (None,'0',SOLCH):
                all_lh_ch_text[SECS[si]['ch']].append(txt)
    # image-heavy LH pages
    if kind=='lh':
        for pi,p in enumerate(pages):
            nw=sum(len(l) for b in p['blocks'] for l in b)
            if nw<40 and pi>1: report['img_pages'].append(D['pages'][pi]['l'])
    docs.append(D); gpage+=len(pages)

# ---------- chapter assignment for supplementary sections via tf-idf
tok=lambda s:[w for w in re.findall(r'[a-z0-9]{3,}',fold(s))]
STOP=set('und der die das ein eine ist sie mit von den dem des fur auf wie was wird werden kann bei nicht sich auch oder zum zur sind wenn durch aus nach als hat einen einer eines dass dieser diese alle beim uber welche welcher warum'.split())
df=collections.Counter(); tf={}
for c,ts in all_lh_ch_text.items():
    cnt=collections.Counter(w for t in ts for w in tok(t) if w not in STOP); tf[c]=cnt
    for w in cnt: df[w]+=1
nC=len(tf)
def vec(cnt):
    v={w:(1+math.log(n))*math.log((nC+1)/(df[w]+0.5)) for w,n in cnt.items() if w in df}
    nrm=math.sqrt(sum(x*x for x in v.values())) or 1; return {w:x/nrm for w,x in v.items()}
CV={c:vec(cnt) for c,cnt in tf.items()}
def best_ch(text):
    v=vec(collections.Counter(w for w in tok(text) if w not in STOP))
    sc=sorted(((sum(x*CV[c].get(w,0) for w,x in v.items()),c) for c in CV),reverse=True)
    return sc[0] if sc else (0,None)
# group block text per supplementary section
sectext=collections.defaultdict(str)
for b in BLOCKS:
    if docs[b[0]]['kind']!='lh' and b[2] is not None: sectext[b[2]]+=' '+b[3]
for i,s in enumerate(SECS):
    if docs[s['d']]['kind']=='lh': continue
    if FIXCH.get(docs[s['d']]['id']): s['ch']=FIXCH[docs[s['d']]['id']]; continue
    if docs[s['d']]['kind'] in ('code','loes') and (s.get('ch') or s['lvl']==2): continue
    if s.get('pagehead'): continue
    key=re.sub(r'^(Frage|Antwort|Lösung Aufgabe|Aufgabe)\s+(\d+).*$',r'\2',s['t'])
    pair=' '.join(sectext[j]+' '+SECS[j]['t'] for j,t in enumerate(SECS) if t['d']==s['d'] and t.get('task') and t.get('parent')==s.get('parent') and re.sub(r'^(Frage|Antwort|Lösung Aufgabe|Aufgabe)\s+(\d+).*$',r'\2',t['t'])==key) if s.get('task') else ''
    sc,c=best_ch(s['t']+' '+sectext[i]+' '+pair)
    s['ch']=c if sc>0.03 else None; s['auto']=1
# page-head sections: chapter of doc majority
for di,D in enumerate(docs):
    if D['kind'] in ('lh','loes','code'): continue
    chs=collections.Counter(s['ch'] for s in SECS if s['d']==di and s.get('ch') and not s.get('pagehead'))
    if FIXCH.get(D['id']): D['ch']='Kapitel '+FIXCH[D['id']]
    elif chs:
        top=[c for c,_ in chs.most_common()]
        D['ch']=('Kapitel '+', '.join(sorted(set(top),key=int))) 
    else: D['ch']='ohne Kapitelzuordnung'
    for s in SECS:
        if s['d']==di and s.get('pagehead'): s['ch']=None
for s in SECS:
    if docs[s['d']]['kind']=='lh' or s.get('task') or s['num']:
        TITLES.append(dict(d=s['d'],p=s['p'],y=s['y'],t=((s['num']+' ') if s['num'] else '')+s['t'],kind='lh' if docs[s['d']]['kind']=='lh' else 'Abschnitt',lvl=s['lvl']))
CHL=[dict(k=k,t=v) for k,v in sorted(CH.items(),key=lambda x:int(x[0]))]
data=dict(docs=docs,secs=[{k:v for k,v in s.items()} for s in SECS],blocks=BLOCKS,titles=TITLES,chapters=CHL)
json.dump(data,open(f'{N}/data.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump(IMGS,open(f'{N}/imgs.json','w'),separators=(',',':'))
json.dump(report,open(f'{N}/report.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('docs',len(docs),'secs',len(SECS),'blocks',len(BLOCKS),'pages',gpage)
print('data MB',os.path.getsize(f'{N}/data.json')/1e6,'img MB',os.path.getsize(f'{N}/imgs.json')/1e6)
