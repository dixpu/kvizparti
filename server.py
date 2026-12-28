# Kvízparti • python server.py • egy közös terem, egy szerverfolyamat
import os,json,time,random,threading,uuid,html,re,hashlib
from urllib.request import Request,urlopen
from urllib.parse import urlsplit,quote
from concurrent.futures import ThreadPoolExecutor,as_completed
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

def get(url):
    with urlopen(Request(url,headers={'User-Agent':'Kvizparti/2.0 (+https://kvizparti.onrender.com)'}),timeout=10) as r:
        return r.read(3000000)

def make(cat,q,answer,others,src,url,key):
    if not url.startswith('https://'): return
    opts=list(dict.fromkeys([answer]+list(others)))[:4]
    if len({o.casefold() for o in opts})!=4 or max(map(len,opts))>52 or min(map(len,opts))<1:return
    random.shuffle(opts)
    return dict(cat=cat,q=q,o=opts,a=opts.index(answer),src=src,url=url,
                id=hashlib.sha256(key.casefold().encode()).hexdigest()[:20])

# Csak a forrásban is megtalált fogalmakból készítünk feladványt.
# Nincs kész kérdéssor. A címszavak a közismert fogalmakra szűkítik a találatokat.
animals={
'Madarak':'gólya sas fecske veréb rigó strucc papagáj tyúk galamb bagoly pingvin harkály hattyú kacsa',
'Emlősök':'kutya macska ló szarvasmarha delfin denevér róka medve oroszlán elefánt tigris zsiráf kenguru sündisznó zebra',
'Rovarok':'hangya méh szúnyog légy tücsök sáska darázs szitakötő lepke bolha',
'Hüllők':'krokodil teknős gyík kígyó kaméleon aligátor gekkó vipera',
'Halak':'ponty csuka harcsa pisztráng lazac hering süllő tonhal cápa angolna'}
instruments={'Fúvós hangszerek':'fuvola trombita klarinét furulya szaxofon fagott oboa harsona tuba kürt',
'Vonós hangszerek':'hegedű cselló brácsa nagybőgő',
'Ütőhangszerek':'dob cintányér triangulum xilofon üstdob gong kasztanyetta'}
continents={'Európa':'Franciaország Németország Olaszország Svédország Spanyolország Portugália Görögország Lengyelország Ausztria Magyarország Finnország Norvégia',
'Ázsia':'Kína Japán India Thaiföld Mongólia Vietnám Nepál Dél-Korea',
'Afrika':'Kenya Marokkó Tunézia Nigéria Etiópia Madagaszkár Tanzánia Algéria',
'Dél-Amerika':'Brazília Argentína Chile Peru Uruguay Kolumbia Venezuela'}
sports={'Labdarúgás':'leshelyzet|szögletrúgás|tizenegyes|Aranycsapat',
'Kosárlabda':'zsákolás|NBA|palánk és a gyűrű|hárompontos dobás',
'Kézilabda':'hétméteres',
'Tenisz':'Wimbledon|Roland Garros|Davis-kupa|Australian Open'}
authors={'Petőfi Sándor':'János vitéz|Nemzeti dal|Szeptember végén|Anyám tyúkja|Füstbement terv',
'Arany János':'Toldi|A walesi bárdok|Családi kör|Ágnes asszony',
'Jókai Mór':'Az arany ember|A kőszívű ember fiai|Egy magyar nábob',
'Gárdonyi Géza':'Egri csillagok|A láthatatlan ember',
'Molnár Ferenc (író)':'A Pál utcai fiúk',
'Móra Ferenc':'Kincskereső kisködmön'}
authors_pool=['Petőfi Sándor','Arany János','Ady Endre','József Attila','Jókai Mór','Gárdonyi Géza','Móra Ferenc','Molnár Ferenc','Mikszáth Kálmán']
planets='Merkúr Vénusz Föld Mars Jupiter Szaturnusz Uránusz Neptunusz'.split()
def words(d):
    return [w for v in d.values() for w in v.split()]

def questions(page,text):
    url='https://hu.wikipedia.org/wiki/'+quote(page.replace(' ','_'))
    def emit(cat,prompt,a,pool,key):
        wrong=sorted(set(pool)-{a})
        if len(wrong)<3:return
        return make(cat,prompt,a,random.sample(wrong,3),'Wikipédia • '+page,url,cat+key)
    def has(w):return ' '+w.lower() in text
    if page=='Európa országai':
        names='Ausztria Belgium Csehország Dánia Finnország Franciaország Görögország Hollandia Horvátország Írország Lengyelország Magyarország Németország Norvégia Olaszország Portugália Románia Spanyolország Svédország Szerbia Szlovákia Ukrajna'.split()+['Egyesült Királyság']
        capitals='Bécs Brüsszel Prága Koppenhága Helsinki Párizs Athén Amszterdam Zágráb Dublin Varsó Budapest Berlin Oslo Róma Lisszabon Bukarest Madrid Stockholm Belgrád Pozsony Kijev London'.split()
        for country in names:
            m=re.search(r'\b'+country.lower()+r' [a-z]{3} ([a-záéíóöőúüű]+) ',text)
            if not m or m[1].title() not in capitals:continue
            city=m[1].title()
            if country!='Egyesült Királyság' and random.choice([0,1]):yield emit('Fővárosok',f'Mi {country} fővárosa?',city,capitals,country)
            else:yield emit('Fővárosok',f'Melyik ország fővárosa {city}?',country,names,country)
    elif page=='Magyarország vármegyéi':
        seats='Székesfehérvár Pécs Debrecen Szeged Eger Szekszárd Kaposvár Győr Miskolc Veszprém Szolnok Tatabánya Kecskemét Szombathely Nyíregyháza'.split()
        for county in 'Fejér Baranya Hajdú-Bihar Csongrád-Csanád Heves Tolna Somogy Győr-Moson-Sopron Borsod-Abaúj-Zemplén Veszprém Jász-Nagykun-Szolnok Komárom-Esztergom Bács-Kiskun Vas Szabolcs-Szatmár-Bereg'.split():
            m=re.search(r'\b'+county.lower()+r' (\w+) ',text)
            if m and m[1].title() in seats:
                yield emit('Itthon',f'Melyik város {county} vármegye székhelye?',m[1].title(),seats,county)
    elif page in authors:
        who=page.split(' (')[0]
        for book in authors[page].split('|'):
            if has(book):
                pool=authors_pool[:4] if who in authors_pool[:2] else authors_pool[4:]
                yield emit('Irodalom',f'Ki írta ezt a művet?\n„{book}”',who,pool,book)
    elif page in sports:
        for clue in sports[page].split('|'):
            if has(clue):
                yield emit('Sport',f'Melyik sportághoz kapcsolódik?\n{clue}',page,list(sports)+['Röplabda','Vízilabda','Asztalitenisz'],clue)
    elif page in continents:
        for country in continents[page].split():
            if has(country):yield emit('Nagyvilág',f'Melyik földrészen található {country}?',page,list(continents)+['Észak-Amerika'],country)
    elif page in animals or page in instruments:
        d=animals if page in animals else instruments
        group={'Madarak':'madár','Emlősök':'emlős','Rovarok':'rovar','Halak':'hal','Hüllők':'hüllő','Vonós hangszerek':'vonós hangszer','Fúvós hangszerek':'fúvós hangszer','Ütőhangszerek':'ütőhangszer'}[page]
        found=[w for w in d[page].split() if has(w)]
        others=[w for w in words(d) if w not in d[page].split()]
        for w in found:
            yield emit('Állatvilág' if d==animals else 'Zene',f'Melyik az alábbiak közül {group}?',w.capitalize(),[o.capitalize() for o in others],page+w)
    elif page=='Naprendszer':
        for i,p in enumerate(planets):
            if has(p) and i<4:
                yield emit('Világűr',f'A Naptól számítva melyik a(z) {i+1}. bolygó?'.replace('a(z)','az' if i in (0,4) else 'a'),p,planets,p)
        for word,answer in [('vörös bolygó','Mars'),('legnagyobb bolygó','Jupiter'),('gyűrűrendszer','Szaturnusz'),('esthajnalcsillag','Vénusz')]:
            if has(word):yield emit('Világűr',{'vörös bolygó':'Melyik a vörös bolygó?','legnagyobb bolygó':'Melyik a Naprendszer legnagyobb bolygója?','gyűrűrendszer':'Melyik bolygó híres látványos gyűrűrendszeréről?','esthajnalcsillag':'Melyik bolygót nevezik Esthajnalcsillagnak?'}[word],answer,planets,word)
    elif page in ('Duna','Balaton'):
        bank={'Duna':'Budapest Bécs Pozsony Belgrád Dunaújváros Baja Vác Esztergom Mohács Szentendre Kisapostag','Balaton':'Siófok Balatonfüred Tihany Keszthely Fonyód Zamárdi Balatonalmádi'}
        for place in bank[page].split():
            if has(place):
                yield emit('Vízpart',f'Melyik település fekszik a {page} partján?',place,['Pécs','Debrecen','Szeged','Eger','Kaposvár','Miskolc','Veszprém','Sopron','Kecskemét','Szolnok'],place)

cache={}
def online(page):
    if page not in cache or time.monotonic()-cache[page][0]>3600:
        url='https://hu.wikipedia.org/wiki/'+quote(page.replace(' ','_'))
        raw=get(url).decode()
        text=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).lower().split())
        cache[page]=(time.monotonic(),text)
    return list(questions(page,cache[page][1]))

def fetch(n,used):
    pages=['Naprendszer','Európa országai','Magyarország vármegyéi',random.choice(['Duna','Balaton'])]
    for d in [animals,instruments,authors,sports,continents]:
        pages+=random.sample(list(d),min(len(d),1+(n+len(used))//12))
    if n>=30:pages+=['Balaton' if pages[3]=='Duna' else 'Duna']
    groups={}
    pool=ThreadPoolExecutor(max_workers=6)
    futures=[pool.submit(online,page) for page in pages]
    try:
        for fut in as_completed(futures,timeout=19):
            try:
                for q in fut.result():
                    if q:groups.setdefault(q['cat'],{})[q['id']]=q
            except Exception as e:print('Forráshiba',type(e).__name__,flush=True)
    except TimeoutError:pass
    finally:pool.shutdown(wait=False,cancel_futures=True)
    if not groups:return []
    result=[]
    prompts=set()
    while groups and len(result)<n:
        keys=list(groups);random.shuffle(keys)
        geo={'Fővárosok','Nagyvilág','Itthon','Vízpart'}
        # A földrajzi témák közé más műfaj is kerüljön.
        other=[k for k in keys if k not in geo]
        places=[k for k in keys if k in geo]
        keys=[]
        while places or other:
            if other:keys.append(other.pop())
            if places:keys.append(places.pop())
        for k in keys:
            g=groups[k]
            if not g:continue
            candidates=[q for q in g.values() if q['id'] not in used]
            if not candidates:continue
            random.shuffle(candidates)
            q=min(candidates,key=lambda x:x['q'] in prompts)
            prompts.add(q['q'])
            result.append(g.pop(q['id']))
            if len(result)==n:break
        else:
            if all(all(x in used for x in g) for g in groups.values()):break
    return result

lock=threading.Lock()
players={}
seen=set()
G=dict(phase='lobby',qs=[],i=0,end=0,run='',error='')
now=time.monotonic
def reset():
    G.update(phase='lobby',qs=[],i=0,end=0,run='',error='')
    for p in players.values():p.update(score=0,ans=None,gain=0)

def load(run,n,used):
    try:qs=fetch(n,used)
    except Exception:qs=[]
    with lock:
        if G['run']!=run or G['phase']!='load':return
        if len(qs)<n:
            reset()
            G['error']=f'Most {len(qs)} új kérdés érhető el. Válassz rövidebb játékot, vagy indíts ismétléssel!' 
        else:G.update(phase='ready',qs=qs,end=now()+3.4)

def tick(t):
    for k in list(players):
        if t-players[k]['seen']>60:del players[k]
    if not players:
        reset()
        return
    phase=G['phase']
    if phase=='load' and t>=G['end']:
        reset()
        G['error']='A források nem válaszoltak időben. Próbáld újra!'
    elif phase in ('ready','show') and t>=G['end']:
        if phase=='show':G['i']+=1
        if G['i']==len(G['qs']):
            G.update(phase='end',end=0)
            return
        for p in players.values():p.update(ans=None,gain=0)
        G.update(phase='q',end=t+20)
        seen.add(G['qs'][G['i']]['id'])
    elif phase=='q' and (t>=G['end'] or all(p['ans']!=None for p in players.values())):
        good=[p for p in players.values() if p['ans']==G['qs'][G['i']]['a']]
        for p in good:p['gain']=1
        if good:min(good,key=lambda p:p['at'])['gain']=1.5
        for p in good:p['score']+=p['gain']
        G.update(phase='show',end=t+6)

def play(d):
    t=now()
    tick(t)
    pid=d.get('pid','')
    action=d.get('action')
    p=players.get(pid)
    if p:p['seen']=t
    if action=='leave' and p:
        del players[pid];p=None
        tick(t)
    if action=='join' and not p and G['phase']=='lobby':
        name=' '.join(str(d.get('name','')).split())[:16]
        if not name or any(x['name'].casefold()==name.casefold() for x in players.values()):
            return dict(error='Válassz másik, még szabad nevet!')
        pid=uuid.uuid4().hex
        p=players[pid]=dict(name=name,seen=t,score=0,ans=None,gain=0)
    host=bool(p and pid==next(iter(players)))
    if host and action=='reset':reset()
    if host and action=='start' and G['phase']=='lobby':
        n=max(1,min(100,int(d['n'])))
        run=uuid.uuid4().hex
        G.update(phase='load',run=run,error='',end=t+27)
        if d.get('again') :
            seen.clear()
        used=set() if d.get('again') else seen.union(str(x) for x in d.get('used',[])[:2500])
        threading.Thread(target=load,args=(run,n,used),daemon=True).start()
    if action=='answer' and p and G['phase']=='q' and d.get('run')==G['run'] and d.get('i')==G['i'] and p['ans']==None and type(d.get('k')) is int and 0<=d['k']<4:
        p.update(ans=d['k'],at=t)
        tick(t)
    phase=G['phase']
    s=dict(phase=phase,host=host,run=G['run'],i=G['i'],total=len(G['qs']),left=max(0,G['end']-t),error=G['error'],
           top=sorted([[x['name'],x['score'],x['gain']] for x in players.values()],key=lambda row:-row[1]))
    if p:s.update(pid=pid,name=p['name'],ans=p['ans'],gain=p['gain'])
    if phase in ('q','show'):
        q=G['qs'][G['i']]
        s.update(q=q['q'],cat=q['cat'],o=q['o'],answered=sum(x['ans']!=None for x in players.values()))
        if phase=='show':s.update(q)
    if phase=='end':s['ids']=[x['id'] for x in G['qs']]
    return s

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,data,kind='text/html'):
        b=data.encode()
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(b)
    def do_GET(self):
        if urlsplit(self.path).path in ('/','/play','/play/'):self.send(PAGE)
        else:self.send_error(404)
    do_HEAD=do_GET
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length',0))
            if self.path!='/game' or not 0<n<90000 or self.headers.get_content_type()!='application/json':raise ValueError()
            d=json.loads(self.rfile.read(n))
            with lock:data=json.dumps(play(d))
        except (ValueError,TypeError,KeyError,AttributeError):return self.send_error(400)
        self.send(data,'application/json')

PAGE=r'''<!DOCTYPE html>
<html lang="hu"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kvízparti • Kecske Karcsival</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#fff9ed;background:#120d31;font:16px/1.35 system-ui,sans-serif;text-align:center}
.stage{position:fixed;inset:0;overflow:hidden;z-index:-1;background:radial-gradient(ellipse at 50% 24%,#753abb,#342067 41%,#110f2b 82%)}
.stage:before,.stage:after{content:'';position:absolute;top:-2%;width:46%;height:100%;left:0;transform-origin:50% 0;clip-path:polygon(48% 0,52% 0,100% 100%,0 100%);background:linear-gradient(#fff9c952,transparent 83%);animation:swing 6s ease-in-out infinite alternate}
.stage:after{left:54%;animation-direction:alternate-reverse}
@keyframes swing{from{transform:rotate(-30deg)}to{transform:rotate(30deg)}}
.drape{position:fixed;inset:0 auto 0 0;width:clamp(14px,calc(50vw - 280px),17vw);background:repeating-linear-gradient(90deg,#37052a,#b00e41 28%,#650828 57%,#e82649 76%,#410327);border-right:4px solid #ffbb46;box-shadow:0 0 30px #130425;animation:open 1s both;z-index:2}
.drape.r{left:auto;right:0;transform:scaleX(-1)}
@keyframes open{from{width:51%}}
main{width:min(94%,560px);margin:auto;padding:14px 0 35px}header,.row,.line{display:flex;align-items:center;justify-content:space-between;gap:8px}
header{padding:0 5px;color:#ffdc76;font-weight:950;letter-spacing:1px}
button,input,select{font:inherit;font-weight:750;border:none;border-radius:15px;padding:14px;width:100%;color:#211543;background:#fff9eb;min-height:48px}
button{cursor:pointer;background:linear-gradient(#ffeb82,#ffb332);box-shadow:0 5px #ad521e;transition:transform .14s}
button:active{transform:translateY(4px)}button:disabled{cursor:default}
.small{width:auto;padding:7px 12px;min-height:34px;background:#302559;color:white;border:1px solid #ffffff36;box-shadow:none;font-size:13px}
.box{background:linear-gradient(145deg,#32245bf5,#1e183cf7);border:1px solid #a68eff66;border-radius:24px;padding:18px;margin:14px 0;box-shadow:0 12px 32px #09032355}
h1,h2,p{margin:9px 0}h2{font-size:clamp(18px,4.6vw,24px);line-height:1.26;white-space:pre-line}
.mark{display:inline-block;background:radial-gradient(circle,#fff6ac 2px,transparent 3px) 0 0/14px 14px,#aa2d47;padding:10px;border:3px solid #ffb539;border-radius:25px;box-shadow:0 6px #69193d,0 0 35px #ffae525c;transform:rotate(-3deg);animation:shine 1.4s infinite alternate;margin:4px auto 16px}
.mark b{display:block;background:linear-gradient(#53134e,#220f48);color:#ffdc60;letter-spacing:-2px;border-radius:14px;padding:0 17px 5px;font-size:clamp(36px,10vw,62px);font-weight:1000;text-shadow:0 3px #be4222,0 5px #881935}
@keyframes shine{to{filter:brightness(1.2)}}
.gold,a{color:#ffda69}small,.hint{color:#d5c9f8;font-size:14px}.tag{font-size:12px;font-weight:900;letter-spacing:1.3px;text-transform:uppercase;color:#ffda69}
.goat{width:172px;display:block;margin:auto;overflow:visible;animation:bob 2s infinite ease-in-out}
@keyframes bob{50%{transform:translateY(-5px) rotate(3deg)}}
.eyes{transform-origin:90px 75px;animation:blink 4s infinite}
@keyframes blink{47%,53%{transform:scaleY(1)}50%{transform:scaleY(.05)}}
.win{animation:hop .55s infinite alternate}@keyframes hop{to{transform:translateY(-15px) rotate(-8deg)}}
.sad{transform:rotate(-10deg);animation:none}
.line{padding:9px;border-bottom:1px solid #ffffff19;text-align:left}.line span{flex:1;overflow-wrap:anywhere}.line:first-of-type{color:#ffdb62}
.clock{width:60px;height:60px;flex-shrink:0;padding:5px;border-radius:50%;background:#ffde60}.clock b{display:grid;place-items:center;height:100%;border-radius:50%;background:#1b1443;font-size:26px}
.track{height:6px;border-radius:9px;background:#ffffff20;overflow:hidden;margin:11px 0}.track i{display:block;background:#60f6d5;height:100%}
.answers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 10px;margin-bottom:20px}
.opt{color:white;display:flex;flex-direction:column;align-items:flex-start;text-align:left;gap:6px;background:linear-gradient(130deg,var(--c),#170d3444),var(--c);box-shadow:0 5px var(--s);animation:slide .32s both;overflow-wrap:anywhere;min-height:90px;padding:12px;min-width:0;font-size:clamp(16px,4vw,19px)}
.opt b{font-size:13px;background:#16083849;border-radius:8px;padding:3px 7px}
@keyframes slide{from{opacity:0;transform:translateY(12px)}}
.opt.dim{filter:saturate(.35) brightness(.65)}.opt.pick{outline:3px solid #ffeb8c}.opt.good{outline:4px solid #79ffab}.opt.bad{outline:3px solid #ff7186}
.podium{display:flex;align-items:end;justify-content:center;gap:6px;margin-top:22px}.ped{width:31%;border-radius:13px 13px 0 0;background:linear-gradient(#ada4da,#56458c);padding:10px 3px;overflow-wrap:anywhere;animation:slide .7s both}.ped:first-child{order:2;background:linear-gradient(#ffe584,#ef8a21);color:#3a1836}.ped:nth-child(3){order:3;background:linear-gradient(#bf7757,#7b3949)}
#fx{pointer-events:none;position:fixed;inset:0;width:100%;height:100%;z-index:4}
#net{background:#971c45;position:sticky;top:0;z-index:5}
@media(max-width:640px){.drape{width:7px;border-width:2px}.box{padding:13px}main{width:92%}.goat{width:144px}}
header{font-size:clamp(11px,3vw,16px)}header .small{padding:7px 9px;font-size:12px}
.karcsi{margin:8px auto 16px;max-width:266px;padding:4px 8px 10px;border-radius:22px;background:#170d39;overflow:hidden;box-shadow:0 6px 20px #12072d55}
.karcsi:before{content:'';display:block;margin:-4px -8px 5px;height:24px;background:repeating-linear-gradient(90deg,#ac1335 0 15px,#8d0b28 15px 23px,#be1936 23px 34px)}
.karcsi .goat{width:152px}.bubble{position:relative;font-size:17px;font-weight:750;border-radius:15px;color:#190d33;background:white;padding:9px 10px;margin:9px 2px 0}
.win,.sad{animation:none;transform:none}.win .goat{animation:hop .65s infinite alternate}.win .bubble{background:#42ff9b}.sad .bubble{background:#ffb1ba}
.row .karcsi,.compact .karcsi{width:46%;margin:0 auto}.row .goat,.compact .goat{width:92px}.row .bubble,.compact .bubble{font-size:14px;padding:7px 3px}
.compact .karcsi{width:210px}.row a{overflow-wrap:anywhere}
</style>
<div class="stage"><div class="drape"></div><div class="drape r"></div></div><canvas id="fx"></canvas><div id="net"></div>
<main><header>★ KVÍZPARTI <div class="row"><button class="small" id="sound">♪ Hangpróba</button><button class="small" id="mute">Némítás</button></div></header><div id="view"></div><div id="scores"></div><div id="foot"></div></main>
<script>
const $=id=>document.getElementById(id), E=x=>String(x).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'), pts=x=>String(x).replace('.',',')
function goat(m='',msg=''){
 const win=m=='win',sad=m=='sad'
 return `<div class="karcsi ${m}"><svg class="goat" viewBox="0 0 170 174" role="img" aria-label="Kecske Karcsi">
 <g fill="#e92561"><path d="M56 146L114 172V146L56 172Z"/><circle cx="85" cy="159" r="5" fill="#bc193e"/></g>
 <path fill="#ddd1bb" d="M73 132Q85 173 97 132Z"/>
 <path fill="#ca9b60" d="M69 51Q24 30 55 4Q45 30 84 41M101 51Q146 30 115 4Q125 30 86 41"/>
 <g fill="#f3ead8"><path d="M62 54L14 64Q31 87 61 74M108 54L156 64Q139 87 109 74"/>
 <path fill="#fffbed" d="M49 57C49 25 121 25 121 57L109 115Q105 133 85 134Q65 133 61 115Z"/></g>
 ${win?'<path fill="#121111" d="M51 60H81V63H89V60H119L116 74Q103 84 90 74V68H80V74Q67 84 54 74Z"/>':sad?'<path stroke="#231d1d" stroke-width="4" d="M56 63L75 71M95 71L114 63"/><path fill="#308fff" d="M62 76Q50 96 62 96T62 76Z"><animateTransform attributeName="transform" type="translate" values="0 0;0 10" dur="1s" repeatCount="indefinite"/></path>':'<g class="eyes" fill="#241f20"><circle cx="69" cy="68" r="6.4"/><circle cx="101" cy="68" r="6.4"/></g>'}
 <ellipse fill="#f4c8b7" cx="85" cy="111" rx="23" ry="19"/>
 <g fill="#312527"><circle cx="76" cy="105" r="3.1"/><circle cx="94" cy="105" r="3.1"/></g>
 ${win?'<path fill="#9c0c2e" d="M70 116H100Q85 139 70 116Z"/>':'<path stroke="#342826" stroke-width="3.6" fill="none" d="M73 '+(sad?'124q12 -10 24 0':'118q12 10 24 0')+'"/>'}
 </svg>${msg?'<div class="bubble">'+msg+'</div>':''}</div>`
}
let ctx,muted=false,voice=new Audio('data:audio/mpeg;base64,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WIncc5x6VyQetUujlG6Ysx5Ocw1ZVrpSVXrjEnMFNouDAy12Slt2pEGpp0afAK1GNy2sBLxMnRVgQAQqCGAnQnZW6KzZgKhppZ46OxJerHepBIWUgoWOOESiQsLA7SQmEQ68RGQW4ti7qJUdmAQcZSEdFNUGcXDFid+JJGJLYYX/84TE+S0UIjTI2kwNWdySbwmbaNyLkl0kh6XPUmlEsfLihFoaXvyUJvF9IZEqJLknYHJ1X0ujdnOmcjBhpB6WdFc8oVoGlpFKEtRWklCyR5pCjpWVR8GnRPUZbJUUkZwOrVKF3aDYM3RyeuQtZMpmJFLevpyMIQmvnNcHPFopgmBxn68ZhLr5yK7aPJmH+UqhwKFoKq+LPtCYgakknNeeIBJ0L13oT52ZRJWbaphdKZ80rMyxSSr4+CPKiyjPQq3/84TE9y0kLjTg2kwdjWDTRp0Ec14rqKSKoEiWEU1k4qaZgjirBRDLWE4vWbe0mlFLxjFfXJlyGRd8IlYSWpz9WN9NCgaRLpFNimRh+SOk5Oi6SNE09AsRRVGnL2mds5yLJ7BlhuD2zcVFcRxVp8GGLtYrVv25oJNG4KLJmlcyGqtYVMziw+TakrO11TxQYIEmkMwl0tKMLoweRnFoy03g9szmuCNiZNfCSVmrZAnwkySkMlkSYJsp0JO8EnoilYr/84TE9TAMMjAA2ZJ1T4Yo4otOKMjXS05N9SfFJLHucT5rwsGwwtrLTYYHRUmjB5GUzVJ2SIJIyhKNBk0ByVxRaCZOCSnuxVSaq0ENHdDkGJHvzWFEDDwdKkLWR1MCyjGSIlkxptGQUeMCWSrUrXCSTapRx4EnoKmSdkuOVY1ikwhiR5saRJxVNqSlrJoKQOWeZsnpOOuGjK6FF4VIHAZs1o+LIBGQnJUtDQ6wRK3mr7RR8od0JuZVhUW5Iq2s7XP/84TE5y7EMjAA2kwwnh5SxckUF+Smoq6fthzom5U5UG9rRbfiRzkctn525b5GuxaLPJT8jMnHbVMlWUS3NLhqJJnHeTYJVrTzeyV5SWy85NdwVeO32XicMSWzWjBfrc0lUzQMuprauVV0jud501F1fgszsVTmmmxh84ZKL9txmatbWo6lTEFNRVVVVT19f4AmPRRWdaCX5BlkRIYGSNRYkkck5GCWzNOblJWRxzYJOqoBEGagJMzQM4koxhRQMBT/84TE3yjkOigA0kxEAh1UlUEKpUgxRjVdhQIVSVAI1aiYzVfpMdWNw/1QCjHVgqq1ExvMLRMNnAUAo39JqZSrsdarGua0qTHqSqCAgYmQCBCqpM6yGscgzqwUSzGFGDLG1KwNG9SbMMKCiQwoKJgyoouSJUxBTUUzLjEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/84TE5yaj7hQ0wYY9VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVU='),clip=null,source=null,loading=false
voice.preload='auto'
function unlock(){
 try{
 ctx=ctx||new (window.AudioContext||window.webkitAudioContext)()
 if(ctx.state!='running')ctx.resume().catch(()=>{})
 if(!loading){
 loading=true
 let raw=Uint8Array.from(atob(voice.src.split(',')[1]),x=>x.charCodeAt(0))
 ctx.decodeAudioData(raw.buffer,b=>clip=b,()=>{})
 }
 }catch(e){}
}
function stopVoice(){voice.pause();if(source){try{source.stop()}catch(e){}source=null}}
function bleat(ok=true){
 if(muted)return
 unlock();stopVoice()
 let rate=ok?1.06:.84
 if(clip&&ctx&&ctx.state=='running'){
 source=ctx.createBufferSource();source.buffer=clip;source.playbackRate.value=rate
 source.connect(ctx.destination);source.start();return
 }
 voice.currentTime=0;voice.playbackRate=rate
 let play=voice.play()
 if(play)play.catch(()=>{$('sound').textContent='Hang újra';beep(540,.25)})
}
$('sound').onclick=()=>{muted=false;$('mute').textContent='Némítás';bleat()}
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'Hang be':'Némítás';if(muted){stopVoice();if(ctx)ctx.suspend()}else bleat()}
function beep(hz,len=.1,delay=0,to=hz,noise=false){
 if(!ctx||muted)return
 let t=ctx.currentTime+delay,g=ctx.createGain(),o
 if(noise){
 o=ctx.createBufferSource();let b=ctx.createBuffer(1,Math.floor(ctx.sampleRate*len),ctx.sampleRate),v=b.getChannelData(0)
 for(let i=0;i<v.length;i++)v[i]=Math.random()*2-1;o.buffer=b
 }else{o=ctx.createOscillator();o.type='triangle';o.frequency.value=hz;o.frequency.linearRampToValueAtTime(to,t+len)}
 g.gain.setValueAtTime(noise ? .045 : .13,t);g.gain.exponentialRampToValueAtTime(.001,t+len)
 o.connect(g);g.connect(ctx.destination);o.start(t);o.stop(t+len)
}
function party(){
 for(let i=0;i<190;i++)beep(0,.09,Math.random()*3,0,true)
 const c=$('fx'),p=c.getContext('2d'),w=c.width=innerWidth,h=c.height=innerHeight
 let sparks=[],start=performance.now(),next=0
 function frame(t){
 p.clearRect(0,0,w,h);if(state.phase!='end'||t-start>5500)return
 if(t-start>=next&&next<4050){
 next+=450;beep(0,.4,0,0,true)
 let x=w*Math.random(),y=h*Math.random()*.55,color='hsl('+Math.random()*360+',100%,75%)'
 for(let i=0;i<60;i++){let a=Math.random()*6.28,r=Math.random()*4+1;sparks.push({x,y,v:r*Math.cos(a),u:r*Math.sin(a),color,l:65})}}
 sparks=sparks.filter(s=>s.l-->0)
 for(let s of sparks){s.x+=s.v;s.y+=s.u;s.u+=.066;p.globalAlpha=s.l/65;p.fillStyle=s.color;p.fillRect(s.x,s.y,4,6)}
 requestAnimationFrame(frame)}
 requestAnimationFrame(frame)
}
function read(k){try{return localStorage.getItem('kk2'+k)||''}catch(e){return ''}}
function save(k,v){try{localStorage.setItem('kk2'+k,v)}catch(e){}}
let pid=read('pid'),used=JSON.parse(read('used')||'[]'),state={},key='',deadline=0,last=0,serial=0,latest=0,busy=false,pending=false
const logo='<div class="mark"><b>KVÍZPARTI</b></div>'
function draw(s){
 state=s;deadline=performance.now()+s.left*1000
 if(s.id||s.ids){used=Array.from(new Set(used.concat(s.ids||[s.id]))).slice(-2500);save('used',JSON.stringify(used))}
 pid=s.pid||'';save('pid',pid)
 let k=[s.phase,s.run,s.i,s.host,pid,s.ans,s.error].join('|'),v=$('view'),live=s.phase=='q',reveal=s.phase=='show'
 if(k!=key){
 key=k;window.scrollTo(0,0);last=0;pending=false
 $('foot').innerHTML=pid?'<button class="small" onclick="ask(\'leave\')">Kilépés</button>':''
 if(s.phase=='lobby'){
 v.innerHTML=goat('',pid?'Meee-het a játék?':'Meee-gérkeztél! Hogy hívnak?')+logo+(pid?
 `<div class="box"><div class="tag">${s.host?'Te vagy a házigazda':'Játékra kész'}</div><h2>Szia, ${E(s.name)}!</h2>
 ${s.host?`<p><label for="count">Hány kérdés legyen?</label></p><div class="row"><input id="count" style="width:28%" type="number" min="1" max="100" value="10"><button onclick="start()">Játék indítása ▶</button></div><p class="hint">1–100 kérdés • 20 mp kérdésenként</p>`:'A házigazda indítja a játékot.'}
 <p class="gold">${E(s.error)}</p>${s.error?'<button class="small" onclick="start(true)">Játék korábbi kérdésekkel is</button>':''}</div>
 <details><summary>Meghívás QR-kóddal</summary><img width="154" alt="Kvízparti" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJQAAACUAQAAAABdRz15AAABIklEQVR4nO2WsW0EMQwEhw/nyw6u/7Kug2UF6+AMB/Z/8OaFViJoAS6GIgWqws81j18S/GsvtarqGqaqq6rXfkoQ3ZGV3MBcjTnhbKqXfh/X1pCK+22WF9rJiedvsb/4QnMeuELonV+FAn2dBuTV+yBJEmLZSpJ46SeMjUCytfYjMZGFUPZ+EoqDJYt9voAlE0l38CFQEhxbN9QjMSYmCku+BzDd6jTueTv2GZ+JhYMSL/N9AIfrIMIzdQNfsBPiYN/QL1LkJI6v4mz5fJUVR2u/B0xTnAVH3XN/uXo6Utj23/XeBESWuKFflKBk3Pjd2Gd8QgqRA9Iy3+/5NqMhZd0yLydkmknj9byMSdUcEXN6PX+niia44HiX5eeq///kSvsEyTboaWK1638AAAAASUVORK5CYII="><br>kvizparti.onrender.com</details>`:
 `<div class="box"><div class="tag">Kecske Karcsi bemutatja</div><h2>Ki lesz ma a bajnok?</h2>
 <form onsubmit="event.preventDefault();join()"><p><input required id="name" autocomplete="nickname" maxlength="16" placeholder="Játékosnév" aria-label="Játékosnév"></p>
 <button>Beszállok a játékba ▶</button></form></div>`)+
 '<p class="hint">20 másodperc • 1 pont a jó válaszért<br>+0,5 pont a leggyorsabb helyes válaszért</p>'
 }else if(s.phase=='load'||s.phase=='ready'){
 if(s.phase=='ready')bleat();v.innerHTML=goat('','Meee-het? Indul a móka!')+logo+(s.phase=='load'?'<h2>Karcsi friss kérdéseket gyűjt…</h2><p>Állatok, sport, zene, irodalom</p>':'<h2>Vigyázz, kész…</h2><b class="gold" style="font-size:98px" id="ready"></b>')
 }else if(live||reveal){
 let ok=s.ans===s.a
 v.innerHTML=`<div class="box"><div class="row"><div class="tag">${E(s.cat)}</div><b>${s.i+1} / ${s.total}</b>${live?'<div class="clock" id="clock"><b id="num"></b></div>':'<b class="gold">Megoldás</b>'}</div>
 ${live?'<div class="track"><i id="bar"></i></div>':''}<h2>${E(s.q)}</h2></div>
 <div class="answers">${s.o.map((o,i)=>`<button style="--c:${['#ca2558','#205fd3','#08756b','#9140c7'][i]};--s:${['#81103b','#153688','#004d49','#4f1d83'][i]};animation-delay:${i*.04}s" class="opt ${reveal&&s.a==i?'good':s.ans===i?(live?'pick':'bad'):reveal||s.ans!=null?'dim':''}" onclick="vote(${i})" ${!pid||reveal||s.ans!=null?'disabled':''}><b>${['▲ A','◆ B','● C','■ D'][i]} ${reveal&&s.a==i?'✓':s.ans===i?'• tipped':''}</b>${E(o)}</button>`).join('')}</div>
 ${live?`<div class="gold">${s.ans!=null?'<div class="compact">'+goat('','Meee-gvan a tipped!')+'</div>':''}<strong>${!pid?'A következő játékba tudsz beszállni.':s.ans!=null?'Várakozás a többi játé-KOS-ra.':'Melyik a helyes válasz?'}</strong><p id="answered"></p></div>`:
 `<div class="row">${goat(!pid?'':ok?'win':'sad',!pid?'':ok?'Meee-sés! Talált!':s.ans==null?'Meee-gszólalt az óra!':'Meee-llé ment…')}<div style="flex:1"><b class="gold">${!pid?'Megoldás':ok?(s.gain==1.5?'Te voltál a leggyorsabb! +1,5 pont':'Helyes! +1 pont'):s.ans==null?'Lejárt az idő!':'Most 0 pont'}</b><h2>${E(s.o[s.a])}</h2><a href="${E(s.url)}" target="_blank" rel="noopener noreferrer">${E(s.src)}</a></div></div>`}`
 if(reveal&&pid)bleat(ok);else if(live&&s.ans!=null)bleat()
 }else if(s.phase=='end'){
 let winners=s.top.filter(x=>x[1]==s.top[0][1])
 bleat();v.innerHTML=goat('win','Meee-kkora parti volt!')+'<div class="tag">★ '+(winners.length>1?'Holtverseny':'A bajnok')+' ★</div><h1 style="overflow-wrap:anywhere" class="gold">'+winners.map(x=>E(x[0].toLocaleUpperCase('hu'))).join(' • ')+'</h1><div class="podium">'+s.top.slice(0,3).map(([name,n],i)=>`<div class="ped" style="min-height:${140-22*s.top.findIndex(x=>x[1]==n)}px"><h2>${s.top.findIndex(x=>x[1]==n)+1}.</h2><b>${E(name)}</b><br>${pts(n)} pont</div>`).join('')+'</div><p>'+(s.host?'<button onclick="ask(\'reset\')">Új játék</button>':'Várjuk a házigazdát…')+'</p>'
 party()
 }
 }
 if($('answered'))$('answered').textContent=s.answered+' / '+s.top.length+' válasz érkezett'
 $('scores').innerHTML=s.top.length?`<div class="box"><div class="tag">Játékosok • ${s.top.length}</div>${s.top.map(([name,n,g],i)=>`<div class="line"><b>${s.top.findIndex(x=>x[1]==n)+1}.</b><span>${E(name)}${name===s.name?' (te)':''}</span>${reveal&&g?'<small>+'+pts(g)+'</small>':''}<strong>${pts(n)} pont</strong></div>`).join('')}</div>`:''
 timer()
}
function timer(){
 let left=Math.max(0,(deadline-performance.now())/1000),n=Math.ceil(left)
 if($('ready'))$('ready').textContent=Math.min(3,n)||'Rajt!'
 if(!$('num'))return
 $('num').textContent=n
 let color=n<=5?'#ff5367':'#6ffbd7'
 $('clock').style.background='conic-gradient('+color+' '+left*5+'%,#ffffff20 0)'
 $('bar').style.cssText='width:'+left*5+'%;background:'+color
 if(n!=last&&n<=5&&n>0)beep(900)
 last=n
}
setInterval(timer,60)
function join(){bleat();ask('join',{name:$('name').value})}
function start(again=false){bleat();let c=$('count');if(c.value&&c.reportValidity()){if(again){used=[];save('used','[]')}ask('start',{n:+c.value,used,again})}}
function vote(k){if(pending||state.ans!=null)return;pending=true;if(!muted)unlock();ask('answer',{run:state.run,i:state.i,k})}
async function ask(action='poll',data={}){
 if(action=='poll'&&busy)return
 let id=++serial;busy=true
 let controller=typeof AbortController=='function'?new AbortController():null,timeout=setTimeout(()=>controller&&controller.abort(),6000)
 try{
 let r=await fetch('/game',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pid,action,...data}),signal:controller?controller.signal:undefined})
 let s=await r.json()
 if(id<latest)return
 latest=id;$('net').textContent=''
 if(!s.phase){alert(s.error);return}
 draw(s)
 }catch(e){pending=false;$('net').textContent='Kapcsolódás újra…';console.error(e)}
 finally{clearTimeout(timeout);if(id==serial)busy=false}
}
ask();setInterval(()=>ask(),450)
</script></html>'''
if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
