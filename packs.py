"""Собирает словари для скачивания: изучаемый язык (de, en) + родной язык человека → packs/de-fr.db.gz и list.json.
Источники (Викисловарь, CC BY-SA 4.0, выгрузки kaikki.org):
  de: kaikki.org/dewiktionary/raw-wiktextract-data.jsonl.gz, en: kaikki.org/dictionary/English/…-English.jsonl.gz,
  курдский для немецкого: kaikki.org/kuwiktionary/Almanî (jsonl) — там объяснения сразу на курманджи.
Запуск: python3 -I packs.py de dewikt.gz <папка assets> <куда> [ku.jsonl]
Формат тот же, что у assets/dict.db; формы слов, которые там уже есть, не повторяются."""
import collections,gzip,hashlib,json,os,re,sqlite3,sys
L,src,assets,out=sys.argv[1:5]; kurd=sys.argv[5] if len(sys.argv)>5 else None
LEAST=2500 # меньше слов — это не словарь
SAME={'cmn':'zh','zh-cn':'zh','zh-tw':'zh','nb':'no','kmr':'ku','fil':'tl'}
SKIP={'ru','la','grc','eo','gmh','goh','ang','non','sa','vo','ia','ie','io','mul','de-formal','osx','enm','fro','akk','got','cu','arc','egy','xcl'} # русский уже внутри приложения; мёртвые и придуманные языки
POS={'noun':'сущ.','verb':'глагол','adj':'прил.','adv':'нареч.','num':'числ.','prep':'предлог','pron':'мест.','conj':'союз','intj':'межд.','particle':'частица','phrase':'выражение','name':'имя собств.','det':'определитель','article':'артикль','abbrev':'сокр.','proverb':'выражение'}
GEN={'masculine':'der','feminine':'die','neuter':'das','gender-neutral':'das'}
MARKS=re.compile('[\u0301\u0640\u064b-\u0652\u0670]')
norm=lambda s:MARKS.sub('',s.lower().replace('’',"'").replace('ё','е')).strip()
WORD=re.compile(r"[^\W\d_][^\W\d_'’.-]*(?:[ -][^\W\d_][^\W\d_'’-]*){0,3}")
base=sqlite3.connect(f'file:{assets}/dict.db?mode=ro',uri=True)
known={x for x, in base.execute('select form from form where lang=?',(L,))}
lev={}
for x in open(f'{assets}/level-{L}.txt',encoding='utf8'):
    p=x.rstrip('\n').split('\t'); w=(p[1] or p[0]).lower(); lev[w]=min(int(p[2]),lev.get(w,9))
clean=lambda t:re.sub(r'\s+',' ',re.sub(r'\[\d+\]','',t)).replace(' ,',',').strip(' ;,.')
def short(g): g=clean(g).replace(' — ',' - '); return g if len(g)<=70 else g[:68].rsplit(' ',1)[0]+'…'
rows=collections.defaultdict(list); forms=collections.defaultdict(set); name={}
def head(o):
    ipa=next((s['ipa'].strip('[]/ ') for s in o.get('sounds',[]) if s.get('ipa')),'')
    return (f'[{ipa}] ' if ipa and not set('[]')&set(ipa) else '')+POS[o['pos']]
def shown(o):
    if L!='de' or o['pos']!='noun': return o['word']
    a=list(dict.fromkeys(GEN[t] for t in o.get('tags') or [] if t in GEN)); return (a[0]+' ' if len(a)==1 else '')+o['word']
def add(c,o,means):
    """means: [(варианты, пояснение)]"""
    one=collections.OrderedDict() # «maison» пять раз подряд ничему не учит: одинаковые значения сливаются
    for v,g in means: one.setdefault(tuple(v),g)
    means=[(list(v),g) for v,g in one.items()][:7]; l=[', '.join(v)+(f' — {g}' if g else '') for v,g in means]
    rows[c].append((o['word'],shown(o),head(o),l,[v for v,_ in means],o['pos']))
for line in gzip.open(src,'rt',encoding='utf8'):
    if '"translations"' not in line or f'"lang_code": "{L}"' not in line: continue
    o=json.loads(line)
    if o.get('lang_code')!=L or o.get('pos') not in POS or not WORD.fullmatch(o['word']): continue
    tr=list(o.get('translations') or [])
    for s in o.get('senses') or []: tr+=s.get('translations') or []
    by=collections.defaultdict(lambda:collections.OrderedDict())
    for t in tr:
        c=t.get('lang_code') or t.get('code'); c=SAME.get(c,c); w=clean(t.get('word') or '')
        if not c or c==L or c in SKIP or not 0<len(w)<=60 or not re.search(r'[^\W\d_]',w): continue
        v=by[c].setdefault(short(t.get('sense') or ''),[]); 
        if w not in v and len(v)<5: v.append(w)
        if t.get('lang'): name.setdefault(c,t['lang'])
    if not by: continue
    for c,m in by.items(): add(c,o,[(v,g) for g,v in m.items()])
    k=norm(o['word'])
    for f in o.get('forms') or []:
        x=norm(f.get('form') or '').strip('!')
        if 'auxiliary' not in (f.get('tags') or []) and re.fullmatch(r"[^\W\d_]{2,}",x) and x!=k and x not in known: forms[k].add(x)
if kurd:
    own=[]; 
    for line in open(kurd,encoding='utf8'):
        o=json.loads(line); o['pos']=o.get('pos')
        if o['pos'] not in POS or not WORD.fullmatch(o['word']): continue
        m=[]
        for s in o.get('senses',[]):
            if s.get('form_of') or s.get('alt_of') or 'form-of' in (s.get('tags') or []): continue
            g=clean(' '.join(s.get('glosses') or []))
            if 0<len(g)<=120 and g not in [x[0][0] for x in m]: m.append(([g.replace(' — ',' - ')],''))
        if m: own.append((o,m))
    have={norm(o['word']) for o,_ in own}; rows['ku']=[r for r in rows['ku'] if norm(r[0]) not in have]
    for o,m in own: add('ku',o,m)
os.makedirs(out,exist_ok=True); lst=os.path.join(out,'list.json')
packs={p['id']:p for p in json.load(open(lst))['packs']} if os.path.exists(lst) else {}
for i in [i for i in packs if i.startswith(L+'-')]: del packs[i]
for c,r in sorted(rows.items()):
    words={norm(x[0]) for x in r}
    if len(words)<LEAST: continue
    f=os.path.join(out,f'{L}-{c}.db'); 
    if os.path.exists(f): os.remove(f)
    db=sqlite3.connect(f); db.execute('create table w(pair text,key text,word text,body text)'); db.execute('create table form(lang text,form text,lemma text,primary key(lang,form,lemma)) without rowid')
    back=collections.OrderedDict()
    for w,sh,h,l,vs,pos in sorted(r,key=lambda x:lev.get(norm(x[0]),9)):
        db.execute('insert into w values(?,?,?,?)',(f'{L}-{c}',norm(w),sh,h+'\n'+(l[0] if len(l)==1 else '\n'.join(f'{i}. {x}' for i,x in enumerate(l,1)))))
        for v in vs:
            for t in (y for x in v for y in re.split(r'[,;]\s*',x)):
                t=re.sub(r'\s*\(.*?\)','',t).strip()
                if t and len(t.split())<=3:
                    b=back.setdefault((norm(t),pos),[t,[]])[1]
                    if sh not in b and len(b)<6: b.append(sh)
    for (k,pos),(t,b) in back.items(): db.execute('insert into w values(?,?,?,?)',(f'{c}-{L}',k,t,POS[pos]+'\n'+', '.join(b)))
    db.executemany('insert or ignore into form values(?,?,?)',[(L,x,k) for k in words for x in forms.get(k,()) if x not in words])
    db.execute('create index wi on w(pair,key)'); db.commit(); db.execute('vacuum'); db.close()
    raw=open(f,'rb').read(); z=gzip.compress(raw,9,mtime=0); open(f+'.gz','wb').write(z); os.remove(f)
    com=sum(1 for w,v in lev.items() if v<=3 and norm(w) in words); allc=sum(1 for v in lev.values() if v<=3)
    packs[f'{L}-{c}']={'id':f'{L}-{c}','learn':L,'home':c,'words':len(words),'common':round(100*com/allc),'size':len(z),'full':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    print(L,c,name.get(c),len(words),'частых %',packs[f'{L}-{c}']['common'],len(z)//1024,'КБ',len(raw)//1024,'КБ')
json.dump({'version':1,'packs':[packs[k] for k in sorted(packs)]},open(lst,'w'),ensure_ascii=False,indent=1)
