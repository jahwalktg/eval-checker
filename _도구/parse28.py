import re,sys,json
sys.stdout.reconfigure(encoding='utf-8')
raw=open(sys.argv[1],encoding='utf-8').read().translate({0x2780+i:0x2460+i for i in range(10)})
L=[x for x in raw.split('\n') if not x.startswith('<<p') and not re.match(r'\s*-\s*\d+\s*-\s*$',x)]
heads=[]
for i,l in enumerate(L):
    m=re.match(r'^\s*([A-E]\d{1,2})\.\s*(.+)',l)
    if m and i>0 and ('지표' in L[i-1] or '항목' in L[i-1]) and any(re.match(r'\s*평가\s*$',x) or re.match(r'\s*평가\s*목',x) for x in L[i+1:i+8]) and not re.match(r'\s*[ŸⅠ]',L[i+1]):
        heads.append((i,m.group(1),m.group(2).strip()))
# merge consecutive repeats
blocks=[];
for k,(i,no,nm) in enumerate(heads):
    if blocks and blocks[-1]['no']==no: continue
    blocks.append({'no':no,'name':nm,'start':i})
for k,b in enumerate(blocks):
    b['end']=blocks[k+1]['start'] if k+1<len(blocks) else len(L)
C='①②③④⑤⑥⑦⑧⑨⑩⑪⑫'
res=[]
for b in blocks:
    blk='\n'.join(L[b['start']:b['end']])
    blk=re.sub(r'\n평가\s*\n(?:지표|항목)\n[A-E]\d{1,2}\.[^\n]*','',blk)  # page repeat headers
    pre,_,meth=blk.partition('\n평가\n방법')
    if not _: pre,_,meth=blk.partition('평가방법')
    cont=re.split(r'\n배점\s*\n?기준',pre)
    body=cont[0]; tierpart=cont[1] if len(cont)>1 else ''
    if len(cont)>2: tierpart='\n'.join(cont[1:])
    its=[]
    for seg in re.split(r'\n(?=\s*[①-⑫])',body):
        s=seg.strip()
        if s and s[0] in C:
            t=re.sub(r'\s+',' ',s[1:]).strip()
            its.append(s[0]+t)
    tiers=re.findall(r'[∙·•]\s*(탁\s*월|우\s*수|양\s*호|보\s*통|미\s*흡|매우\s*미흡)\s*\(\s*([\d.]+)\s*점\)\s*\n?\s*([^\n∙·•]*)',tierpart)
    md={}
    for mm in re.finditer(r'□\s*[A-E]\d{1,2}-([①-⑫])[^\n]*((?:\n(?!□)[^\n]*)*)',meth):
        t=mm.group(2);d=re.search(r'평가자료\s*:\s*([^\n]+)',t);p=re.search(r'대상기간\s*:\s*([^\n]+)',t)
        md.setdefault(mm.group(1),{'docs':d.group(1).strip() if d else '','p':p.group(1).strip() if p else ''})
    gp=re.search(r'대상기간\s*:\s*([^\n]+)',meth)
    res.append({'no':b['no'],'name':b['name'],'items':its,'tiers':[(a.replace(' ',''),float(p.rstrip('.')),c.strip()) for a,p,c in tiers],'md':md,'gp':gp.group(1).strip() if gp else '','type':(re.search(r'해당\s*\n\s*유형\s*\n([^\n]+)',pre[:300]) or [None,''])[1].strip(),'tp':tierpart[:1500],'pre':pre[:4000],'ex':bool(re.search(r'평가\s*제외',pre[:300])),'exw':(re.search(r'평가\s*제외\s*\n?([^\n]+)',pre[:300]) or [None,''])[1]})
json.dump(res,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for x in res: print(x['no'],x['name'][:24],'| 항목',len(x['items']),'|',' / '.join('%s%g:%s'%(a,p,c[:14]) for a,p,c in x['tiers'][:8]),'| 제외' if x['ex'] else '')
