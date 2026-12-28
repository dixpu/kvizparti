# Kvízparti • python server.py • egy közös terem, egy szerverfolyamat
import os,json,time,random,threading,uuid,html,re,hashlib
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from email.utils import parsedate_to_datetime
from urllib.request import Request,urlopen
from urllib.parse import urlsplit,quote
from xml.etree import ElementTree as ET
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

def near(x,step=1,minimum=1,maximum=99999):
    choices=[i for i in range(-4,5) if minimum<=x+i*step<=maximum]
    windows=[choices[i:i+4] for i in range(len(choices)-3) if 0 in choices[i:i+4]]
    return [str(x+i*step) for i in random.choice(windows) if i] if windows else []

def chart(book):
    url=('https://itunes.apple.com/hu/rss/toppaidebooks/limit=100/json' if book else
         'https://rss.marketingtools.apple.com/api/v2/hu/music/most-played/100/songs.json')
    data=json.loads(get(url))['feed']
    rows=[]
    for x in data['entry' if book else 'results']:
        if book:
            title,who,link,genre=x['im:name']['label'],x['im:artist']['label'],x['link']['attributes']['href'],x['category']['attributes']['label']
        else:
            title,who,link,genre=x['name'],x['artistName'],x['url'],x['genres'][0]['name']
        if len(title)<=70 and len(who)<=38 and who.lower() not in title.lower() and 'feat.' not in title.lower():
            rows.append((title,who,link,genre))
    for title,who,link,genre in rows:
        if sum(t.casefold()==title.casefold() for t,*_ in rows)>1:continue
        pool=[(w,g) for t,w,l,g in rows if not set(w.lower().split())&set(who.lower().split())]
        pool=[(w,g) for w,g in pool if g==genre and ('&' in w)==('&' in who)]
        if len(set(w for w,g in pool))<3:continue
        random.shuffle(pool)
        pool.sort(key=lambda p:(p[1]!=genre,('&' in p[0])!=('&' in who),abs(len(p[0].split())-len(who.split()))))
        yield make('Könyvek' if book else 'Zene',
            ('Ki a szerzője ennek a könyvnek?' if book else 'Ki adja elő a magyar toplistán szereplő dalt?')+'\n„'+title+'”',
            who,[w for w,g in pool],'Apple Books' if book else 'Apple Music',link,title)

def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',s)).split())

def wiki(day):
    month='Január Február Március Április Május Június Július Augusztus Szeptember Október November December'.split()[day.month-1]
    url='https://hu.wikipedia.org/wiki/'+quote(month+'_'+str(day.day))
    page=get(url).decode()
    events,sep,people=page.partition('<h2 id="Születések"')
    if not sep:return
    label=month.lower()+' '+str(day.day)+'.'
    source='Wikipédia • '+label+' • CC BY-SA 4.0, átdolgozva'
    for row in re.findall(r'<li\b[^>]*>(.*?)</li>',events,re.S):
        m=re.fullmatch(r'(\d{4})\.? [–-] (.{22,116})',clean(row))
        if not m:continue
        y,ev=m.groups()
        if re.search(r'\b\d{4}\b|\[|\]|†|\*',ev) or int(y)>day.year:continue
        yield make('Évforduló','Melyik évben történt? • '+label+'\n'+ev,y,near(int(y),random.choice([1,2,5,10]),1,day.year),source,url,ev)
    for row in re.findall(r'<li\b[^>]*>(.*?)</li>',people.split('<h2')[0],re.S):
        m=re.match(r'(\d{4})\.? [–-] (.+)',clean(row))
        links=re.findall(r'<a\b[^>]*>(.*?)</a>',row,re.S)
        if not m or len(links)<2:continue
        y,desc=m.groups()
        name=clean(links[1])
        if not desc.startswith(name+' ') or not 5<len(name)<32 or int(y)<1800:continue
        role=re.split(r'[,;(\[]',desc[len(name):])[0].strip()
        if not 4<len(role)<48 or role[0].isupper():continue
        jobs=['színész','labdarúgó','író','költő','énekes','festőművész','zeneszerző','rendező','kézilabdázó','úszó','vízilabdázó','tornász','vívó','kosárlabdázó','zongoraművész','hegedűművész','szobrász','történész','fizikus','matematikus','orvos','építész','kémikus','csillagász']
        matched=[j for j in jobs if re.search(r'\b'+j+r'(?:nő)?\b',desc)]
        if len(matched)==1 and role.endswith(matched[0]):
            job=matched[0]
            category=next(group for group in (jobs[7:13]+[jobs[1]],jobs[17:],jobs[:7]+jobs[13:17]) if job in group)
            wrong=random.sample([j for j in category if j!=job and j not in desc],3)
            yield make('Hírességek',f'Melyik megnevezés szerepel {name} neve mellett az évfordulónaptárban?\nSzületett {y}. {label}',job,wrong,source,url,name)
            continue
        yield make('Hírességek',f'Melyik évben született {name} ({role})?\nA születésnapja {label}',y,near(int(y),random.choice([2,4,5]),1,day.year),source,url,name)

def news(url):
    for item in ET.fromstring(get(url)).iter('item'):
        try:date=parsedate_to_datetime(item.findtext('pubDate')).timestamp()
        except Exception:continue
        if not -600<time.time()-date<72*3600:continue
        title=clean(item.findtext('title') or '')
        if len(title)>114 or len(title)<32:continue
        hits=list(re.finditer(r'(?<![\w.,\-])([1-9]\d{0,2}) (?=éve\b|éves\b|millió|milliárd|százalék|méter|kilométer|nap|ór|perc|gól|fok|ember|ország|pont|hely|ezer)',title))
        if len(hits)!=1:continue
        m=hits[0]; a=m[1]
        if m.start()>1 and title[m.start()-2].isdigit():continue
        if re.search(r'\baz? $',title[:m.start()],re.I):continue
        label=urlsplit(url).hostname+' • '+datetime.fromtimestamp(date).strftime('%m.%d.')
        yield make('Friss hírek','Melyik szám hiányzik a hírcímből?\n„'+title[:m.start()]+'___'+title[m.end(1):]+'”',a,near(int(a),max(1,int(a)//10)),label,item.findtext('link') or '',title)

def sport():
    url='https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard'
    rows=[]
    for x in json.loads(get(url))['events']:
        a,b=[t['team']['displayName'] for t in x['competitions'][0]['competitors']]
        rows.append((a,b,x['date'][:10],x['links'][0]['href']))
    for a,b,date,link in rows:
        others=[w for pair in rows for w in pair[:2] if w not in (a,b)]
        random.shuffle(others)
        yield make('Sport',f'Premier League • {date}\nMelyik csapat az ellenfele ezen a játéknapon?\n{a}',b,others,'ESPN',link,date+a)

def rates():
    url='https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'
    root=ET.fromstring(get(url))
    date=next(x.get('time') for x in root.iter() if x.get('time'))
    names=dict(HUF='forint',JPY='japán jen',CZK='cseh korona',TRY='török líra',INR='indiai rúpia',NOK='norvég korona',SEK='svéd korona',MXN='mexikói peso',ISK='izlandi korona',KRW='dél-koreai von')
    for x in root.iter():
        c=x.get('currency')
        if c in names:
            v=round(float(x.get('rate')))
            yield make('Gazdaság',f'Hány {names[c]} volt egy euró az EKB árfolyamán, egészre kerekítve?\n{date}',str(v),near(v,max(1,v//9)),'Európai Központi Bank',url,date+c)

def fetch(n,used):
    day=datetime.now(ZoneInfo('Europe/Budapest')).date()
    jobs=[(chart,True),(chart,False),(sport,),(rates,)]+[(wiki,day-timedelta(days=i)) for i in range(3)]+[(news,url) for url in ('https://telex.hu/rss','https://hvg.hu/rss','https://index.hu/24ora/rss/')]
    groups={}
    with ThreadPoolExecutor(max_workers=10) as pool:
        for fut in as_completed([pool.submit(lambda f,*a:list(f(*a)),*j) for j in jobs]):
            try:
                for q in fut.result():
                    if q and q['id'] not in used:groups.setdefault(q['cat'],{})[q['id']]=q
            except Exception as e:print('Forráshiba',type(e).__name__,flush=True)
    print('Elérhető:',{k:len(v) for k,v in groups.items()},flush=True)
    result=[]
    while groups and len(result)<n:
        keys=list(groups);random.shuffle(keys)
        for k in keys:
            g=groups[k]
            result.append(g.pop(random.choice(list(g))))
            if not g:del groups[k]
            if len(result)==n:break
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
            G['error']=f'Most csak {len(qs)} új kérdés érhető el. Válassz rövidebb játékot, vagy próbáld később!'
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
        used=seen.union(str(x) for x in d.get('used',[])[:2500])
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
</style>
<div class="stage"><div class="drape"></div><div class="drape r"></div></div><canvas id="fx"></canvas><div id="net"></div>
<main><header>★ KVÍZPARTI <button class="small" id="sound">Hang bekapcsolva</button></header><div id="view"></div><div id="scores"></div><div id="foot"></div></main>
<script>
const $=id=>document.getElementById(id), E=x=>String(x).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'), pts=x=>String(x).replace('.',',')
function goat(m=''){
return `<svg class="goat ${m}" viewBox="0 0 180 158" aria-label="Kecske Karcsi">
<g stroke="#331739" stroke-width="4" stroke-linejoin="round"><path fill="#239daf" d="M37 155 Q40 116 90 116T143 155Z"/><path fill="#fff3ca" d="M64 120L90 155 116 120"/>
${[0,1].map(i=>`<g transform="translate(${180*i} 0) scale(${1-2*i} 1)"><path fill="#edb562" d="M58 48 Q34 36 50 5 Q52 25 77 32Z"/><path fill="#fff0c8" d="M54 57Q31 36 5 54Q26 94 55 74"/><path fill="#fd9488" stroke="none" d="M47 61Q33 49 16 56Q33 75 47 67"/></g>`).join('')}
<path fill="#fff4d8" d="M47 81 Q32 27 81 30L76 16 98 27 113 20 110 33Q148 41 130 87L118 109 98 119 90 135 81 118 63 110Z"/>
<g class="eyes" fill="#331739"><ellipse cx="70" cy="69" rx="6" ry="10"/><ellipse cx="110" cy="69" rx="6" ry="10"/></g>
<path fill="#ffb5a1" d="M57 99C55 75 125 75 123 99 S57 124 57 99Z"/>
<path stroke-linecap="round" fill="none" d="M77 92l3 2M103 92l-3 2M81 104q9 ${m=='sad'?-8:10} 18 0"/>
<path fill="#ff4156" d="M90 137L68 127V148L90 139 112 148V127Z"/>
${m=='win'?'<path fill="#1a183c" d="M48 58H132L122 78H99L90 64 81 78H58Z"/><path stroke="white" d="M61 69l7-7M103 69l7-7"/>':m=='sad'?'<path fill="#63daff" d="M55 76q-16 21 0 21T55 76Z"/>':''}
</g></svg>`}
let ctx,muted=false
function unlock(){
 try{ctx=ctx||new (window.AudioContext||window.webkitAudioContext)();ctx.resume()}catch(e){}
}
$('sound').onclick=()=>{unlock();muted=!muted;$('sound').textContent=muted?'Némítva':'Hang bekapcsolva';if(!muted)bleat(true)}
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
function bleat(ok){for(let i=0;i<7;i++)beep((ok?260:190)+i*(ok?14:-10),.12,i*.058,ok?440:100)}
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
 v.innerHTML=goat()+logo+(pid?
 `<div class="box"><div class="tag">${s.host?'Te vagy a házigazda':'Játékra kész'}</div><h2>Szia, ${E(s.name)}!</h2>
 ${s.host?`<p><label for="count">Hány kérdés legyen?</label></p><div class="row"><input id="count" style="width:28%" type="number" min="1" max="100" value="10"><button onclick="start()">Játék indítása ▶</button></div><p class="hint">1–100 kérdés • 20 mp kérdésenként</p>`:'A házigazda indítja a játékot.'}
 <p class="gold">${E(s.error)}</p></div>
 <details><summary>Meghívás QR-kóddal</summary><img width="154" alt="Kvízparti" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJQAAACUAQAAAABdRz15AAABIklEQVR4nO2WsW0EMQwEhw/nyw6u/7Kug2UF6+AMB/Z/8OaFViJoAS6GIgWqws81j18S/GsvtarqGqaqq6rXfkoQ3ZGV3MBcjTnhbKqXfh/X1pCK+22WF9rJiedvsb/4QnMeuELonV+FAn2dBuTV+yBJEmLZSpJ46SeMjUCytfYjMZGFUPZ+EoqDJYt9voAlE0l38CFQEhxbN9QjMSYmCku+BzDd6jTueTv2GZ+JhYMSL/N9AIfrIMIzdQNfsBPiYN/QL1LkJI6v4mz5fJUVR2u/B0xTnAVH3XN/uXo6Utj23/XeBESWuKFflKBk3Pjd2Gd8QgqRA9Iy3+/5NqMhZd0yLydkmknj9byMSdUcEXN6PX+niia44HiX5eeq///kSvsEyTboaWK1638AAAAASUVORK5CYII="><br>kvizparti.onrender.com</details>`:
 `<div class="box"><div class="tag">Kecske Karcsi bemutatja</div><h2>Ki lesz ma a bajnok?</h2>
 <form onsubmit="event.preventDefault();join()"><p><input required id="name" autocomplete="nickname" maxlength="16" placeholder="Játékosnév" aria-label="Játékosnév"></p>
 <button>Beszállok a játékba ▶</button></form></div>`)+
 '<p class="hint">20 másodperc • 1 pont a jó válaszért<br>+0,5 pont a leggyorsabb helyes válaszért</p>'
 }else if(s.phase=='load'||s.phase=='ready'){
 v.innerHTML=goat()+logo+(s.phase=='load'?'<h2>Karcsi friss kérdéseket gyűjt…</h2><p>Hírek, sport, zene, évfordulók</p>':'<h2>Vigyázz, kész…</h2><b class="gold" style="font-size:98px" id="ready"></b>')
 }else if(live||reveal){
 let ok=s.ans===s.a
 v.innerHTML=`<div class="box"><div class="row"><div class="tag">${E(s.cat)}</div><b>${s.i+1} / ${s.total}</b>${live?'<div class="clock" id="clock"><b id="num"></b></div>':'<b class="gold">Megoldás</b>'}</div>
 ${live?'<div class="track"><i id="bar"></i></div>':''}<h2>${E(s.q)}</h2></div>
 <div class="answers">${s.o.map((o,i)=>`<button style="--c:${['#ca2558','#205fd3','#08756b','#9140c7'][i]};--s:${['#81103b','#153688','#004d49','#4f1d83'][i]};animation-delay:${i*.04}s" class="opt ${reveal&&s.a==i?'good':s.ans===i?(live?'pick':'bad'):reveal||s.ans!=null?'dim':''}" onclick="vote(${i})" ${!pid||reveal||s.ans!=null?'disabled':''}><b>${['▲ A','◆ B','● C','■ D'][i]} ${reveal&&s.a==i?'✓':s.ans===i?'• tipped':''}</b>${E(o)}</button>`).join('')}</div>
 ${live?`<div class="gold"><strong>${!pid?'A következő játékba tudsz beszállni.':s.ans!=null?'Várakozás a többi játé-KOS-ra.':'Melyik a helyes válasz?'}</strong><p id="answered"></p></div>`:
 `<div class="row">${goat(!pid?'':ok?'win':'sad')}<div style="flex:1"><b class="gold">${!pid?'Megoldás':ok?(s.gain==1.5?'Te voltál a leggyorsabb! +1,5 pont':'Helyes! +1 pont'):s.ans==null?'Lejárt az idő!':'Ez most mellément!'}</b><h2>${E(s.o[s.a])}</h2><a href="${E(s.url)}" target="_blank" rel="noopener noreferrer">${E(s.src)}</a></div></div>`}`
 if(reveal&&pid)bleat(ok)
 }else if(s.phase=='end'){
 let winners=s.top.filter(x=>x[1]==s.top[0][1])
 v.innerHTML=goat('win')+'<div class="tag">★ '+(winners.length>1?'Holtverseny':'A bajnok')+' ★</div><h1 style="overflow-wrap:anywhere" class="gold">'+winners.map(x=>E(x[0].toLocaleUpperCase('hu'))).join(' • ')+'</h1><div class="podium">'+s.top.slice(0,3).map(([name,n],i)=>`<div class="ped" style="min-height:${140-22*s.top.findIndex(x=>x[1]==n)}px"><h2>${s.top.findIndex(x=>x[1]==n)+1}.</h2><b>${E(name)}</b><br>${pts(n)} pont</div>`).join('')+'</div><p>'+(s.host?'<button onclick="ask(\'reset\')">Új játék</button>':'Várjuk a házigazdát…')+'</p>'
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
function join(){unlock();ask('join',{name:$('name').value})}
function start(){unlock();let c=$('count');if(c.value&&c.reportValidity())ask('start',{n:+c.value,used})}
function vote(k){if(pending||state.ans!=null)return;pending=true;unlock();ask('answer',{run:state.run,i:state.i,k})}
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
