import re,sys,json
sys.stdout.reconfigure(encoding='utf-8')
X=json.load(open(sys.argv[1],encoding='utf-8')); VAR=sys.argv[2]; out=sys.argv[3]; head=sys.argv[4]
C='①②③④⑤⑥⑦⑧⑨⑩⑪⑫'
def per(s):
    s=s.replace(' ','')
    if not s: return '2025~2027'
    m=re.match(r'(\d{4})\.1\.1\.?~(\d{4})\.12\.31',s)
    if m: return m.group(1) if m.group(1)==m.group(2) else m.group(1)+'~'+m.group(2)
    if '평가일' in s or '현행' in s: return '평가일 현재'
    return s[:24]
def clean(t): return re.sub(r'\s+[A-E]\d{1,2}-\d\s.*$','',re.sub(r'\s+',' ',t).replace('(필수)','')).strip()
def groups(tiers):
    G=[]
    for a,p,c in tiers:
        if a=='탁월' or not G: G.append([])
        G[-1].append((a,p,c))
    return G
def isCount(g): return all(re.search(r'\d+개|해당\s*항목이\s*없|항목\s*이하',c) or p==0 for a,p,c in g) and any(re.search(r'\d+개',c) for a,p,c in g)
def cmap(g,n):
    mp={}
    for a,p,c in g:
        m=re.search(r'(\d+)개',c)
        if not m or p==0: continue
        k=int(m.group(1))
        if '이하' in c: k=0
        for cnt in range(k,n+1): mp[str(cnt)]=max(mp.get(str(cnt),0),p)
    return mp
def lab(a): return {'탁월':'탁월','우수':'우수','양호':'양호','보통':'보통','미흡':'미흡','매우미흡':'매우 미흡'}.get(a,a)
def pickpart(title,g):
    return {'t':title,'pick':[[('%s — %s'%(lab(a),re.sub(r'^[①-⑤]\s*','',c).rstrip('.'))) [:70],p] for a,p,c in g]}
J=[]
for x in X:
    no=x['no'];area=no[0]
    name=re.sub(r'^\((전체공통|생활공통|이용공통)\)\s*','',x['name']).strip()
    md=x['md'];gp=per(x['gp'])
    raw=x['items']
    sets=sum(1 for t in raw if t[0]=='①')
    its=[]
    for i,t in enumerate(raw):
        m=md.get(t[0],{}) if sets<=1 else {}
        it={'t':clean(t[1:]),'p':per(m.get('p','')) if m.get('p') else gp}
        if '(필수)' in t: it['req']=True
        if m.get('docs'): it['docs']=m['docs'][:140]
        its.append(it)
    G=groups(x['tiers'])
    r={'no':no,'area':area,'name':name,'i':its}
    note=[]
    if x.get('type'): note.append('해당 유형: '+x['type'])
    calc=None
    if not G:
        tp=x['tp']; pairs=re.findall(r'([^\n]+?)\s*\n\s*([\d.]+)점',tp)
        pairs=[(re.sub(r'\s+',' ',a).strip(),float(b)) for a,b in pairs]
        if no=='E3' or any('수정' in a for a,b in pairs):
            r['max']=max(b for a,b in pairs) if pairs else 0.5
            calc={'parts':[{'t':'현장평가에서 고쳐질 것 같은 지표 수','pick':[[a.replace('자체평가 대비 현장평가 수정','').strip('() ').replace('평가지표 ',''),b] for a,b in pairs]}]}
            r['who']='자체평가와 현장평가가 얼마나 같은지 봅니다.'
        elif len(pairs)>=2:
            r['max']=sum(b for a,b in pairs); r['i']=[{'t':a,'p':gp} for a,b in pairs]
            mp={};acc=0
            for k,(a,b) in enumerate(pairs): acc+=b
            r['rule']={'map':{str(k+1):round(sum(b for a,b in pairs[:k+1]),2) for k in range(len(pairs))}}
            r['who']=' · '.join('%s %g점'%(a,b) for a,b in pairs)+'.'
        else:
            mx=pairs[-1][1] if pairs else float((re.findall(r'([\d.]+)\s*점',tp) or ['0'])[-1])
            r['max']=mx; r['who']=(re.sub(r'\s*[\d.]+점\s*$','',re.sub(r'\s+',' ',tp).strip())[:120] or '평가위원 인터뷰')+'. 계산 규칙이 없어 예상 점수를 직접 적어 주세요.'
            if not its: r['i']=[{'t':'인터뷰·현장평가 준비','p':'평가일 현재'}]
    elif len(G)==1 and isCount(G[0]) and its:
        g=G[0];r['max']=max(p for a,p,c in g)
        r['rule']={'map':cmap(g,len(its))}
        if any(i.get('req') for i in its):
            # value when required item missing: lowest nonzero tier mentioning 필수 not 포함
            r['rule']['reqFail']=next((p for a,p,c in g if '포함하지' in c),0)
        r['who']=' · '.join('%s %g점: %s'%(lab(a),p,re.sub(r'\s+',' ',c).rstrip('.').replace('항목이 해당된다','')[:34]) for a,p,c in g)+'.'
    elif len(G)>1 and all(isCount(g) for g in G) and sets==len(G) and its:
        # 묶음별(시설장/중간관리자 등)
        idx=[i for i,t in enumerate(raw) if t[0]=='①']+[len(raw)]
        r['max']=sum(max(p for a,p,c in g) for g in G)
        gl=[list(range(idx[k],idx[k+1])) for k in range(len(G))]
        maps=[cmap(g,len(gl[k])) for k,g in enumerate(G)]
        if all(m==maps[0] for m in maps):
            r['rule']={'groups':gl,'map':maps[0]}
        else:
            calc={'parts':[{'t':'묶음 %d: 해당 항목 수'%(k+1),'pick':[['%s개'%c,v] for c,v in sorted(maps[k].items(),key=lambda z:-int(z[0]))]+[['그 아래',0]]} for k in range(len(G))]}
        r['who']='묶음마다 따로 셉니다. '+' / '.join(' · '.join('%s %g'%(lab(a),p) for a,p,c in g) for g in G)+'.'
    elif len(G)>1 and all(isCount(g) for g in G) and sets<=1 and its:
        # 시설 유형에 따라 다른 기준표 — 첫 표를 쓰고 나머지는 설명
        g=G[0];r['max']=max(p for a,p,c in g);r['rule']={'map':cmap(g,len(its))}
        if any(i.get('req') for i in its): r['rule']['reqFail']=next((p for a,p,c in g if '포함하지' in c),0)
        r['who']='일반 시설 기준: '+' · '.join('%s %g'%(lab(a),p) for a,p,c in g)+'.'
        note.append('시설 유형에 따라 기준표가 다릅니다(원문 확인). 여기서는 첫 기준표로 계산')
    else:
        parts=[]
        for k,g in enumerate(G):
            ttl='배점기준에서 해당하는 것' if len(G)==1 else '배점기준 %d'%(k+1)
            parts.append(pickpart(ttl,g))
        r['max']=round(sum(max(p for a,p,c in g) for g in G),2)
        calc={'parts':parts}
        r['who']='배점기준에서 해당하는 칸을 고르면 점수가 나옵니다.'+(' 상대평가 지표라 실제 점수는 다른 시설과 견주어 정해집니다.' if '상대평가' in x['pre'] else '')
        if not its: r['i']=[{'t':'배점기준에 필요한 숫자와 증빙 정리','p':gp}]
    if re.search(r'Ⅰ\s*,\s*Ⅱ',tp_:=x['tp']) and '각 1점' in re.sub(r'\s+',' ',tp_) and r.get('rule'):
        r['max']=2;r['rule']['map']={a:round(b*2,2) for a,b in r['rule']['map'].items()}
        r['who']='특성화 사업 Ⅰ·Ⅱ를 각각 매깁니다(각 1점). 여기서는 두 사업이 같다고 보고 2배로 셉니다 — 다르면 두 점수의 합을 예상 점수로 적으세요.'
    if x['ex']: r['ex']=True; note.append('평가 제외: '+x['exw'].strip())
    if note: r['note']=' / '.join(note)
    s=json.dumps(r,ensure_ascii=False)
    if calc: s=s[:-1]+',"calc":'+json.dumps(calc,ensure_ascii=False)+'}'
    J.append(s)
AREAS=json.loads(sys.argv[5])
txt="/* "+head+" */\n(function(){\nwindow.EVAL_"+VAR+"=[\n"+',\n'.join(J)+"\n];\nwindow.EVAL_"+VAR+"_AREAS="+json.dumps(AREAS,ensure_ascii=False)+";\n})();\n"
open(out,'w',encoding='utf-8').write(txt);print(VAR,len(J))
