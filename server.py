# Kvízparti • python server.py • egy közös terem, egy szerverfolyamat
import os,json,time,random,threading,uuid,html,re,hashlib
from urllib.request import Request,urlopen
from urllib.parse import urlsplit,quote
from concurrent.futures import ThreadPoolExecutor,as_completed
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

def get(url):
    with urlopen(Request(url,headers={'User-Agent':'Kvizparti/2.0 (+https://kvizparti.onrender.com)'}),timeout=10) as r:
        raw=r.read(3000001)
        if len(raw)>3000000:raise ValueError('Túl nagy forrás')
        return raw

# Egy partihoz egyetlen friss lekérés forrásonként. Csak az adott játék
# kap kérdéseket, a következő körhöz kizárólag azonosítók maradnak meg.
from collections import Counter, defaultdict
from itertools import combinations


def plain(t):
    t=re.sub(r'<sup\b[^>]*>.*?</sup>','',t,flags=re.S)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',t)).split())

def rows(s):
    for t in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s,re.S):
        cells=re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',t,re.S)
        if cells:yield [plain(x) for x in cells]

def url(page):
    if page in FEEDS:return FEEDS[page]
    if page=='MNB':return 'https://www.mnb.hu/bankjegy-es-erme/bankjegyeink/forgalomban-levo-bankjegyek'
    domain='hu.wikiquote.org' if page.startswith('@') else 'hu.wikipedia.org'
    return 'https://'+domain+'/wiki/'+quote(page.lstrip('@').replace(' ','_'))

def fingerprint(key):
    return hashlib.sha256(key.casefold().encode()).hexdigest()[:20]

def pick(pool,n=3):
    return random.sample(sorted(set(pool)),n)

def article(x):
    return 'az' if x[0].lower() in 'aáeéiíoóöőuúüű' else 'a'

def cluster(items,correct):
    # Azonos típus, a megfejtéshez hasonló terjedelem.
    wrong=sorted(set(items)-{correct})
    random.shuffle(wrong)
    wrong.sort(key=lambda t:abs(len(t)-len(correct))+random.random()*8)
    return wrong[:3]

MUSIC='Magyarország az Eurovíziós Dalfesztiválokon'
PROV='@Magyar közmondások'
BOOK='A Nagy Könyv'
BANK='A magyar forint pénzjegyei'
FILM='Oscar-díj a legjobb férfi főszereplőnek'
ACTRESS='Oscar-díj a legjobb női főszereplőnek'
OLY='Magyarország olimpiai bajnokainak listája'
CITIES='Magyarország városai'
WORLD='A világ országai'
SPACE='Naprendszer'
ABC='Magyar ábécé'
ROM='Római számírás'
KITCHEN='Magyar konyhaművészet'
ZOD='Állatöv'
ELEM='Kémiai elemek listája'
CUP='Labdarúgó-világbajnokság'
BIRD='Magyarország madárfajainak listája'
FISH='Magyarország halfajainak listája'
MAM='Magyarország emlősfajainak listája'
REP='Magyarország hüllőfajainak listája'

def generate(data):
    out=[]
    def add(page,cat,style,level,fact,q,a,wrong):
        if not a or len(q)>98 or len(wrong)<3:return
        options=[a,*wrong[:3]]
        if any('Oscar-gála' in x for x in options):return
        if len(set(x.casefold() for x in options))!=4 or any(not x or len(x)>32 or any(c in x for c in '<>{}[]=') for x in options):return
        if any(re.search(r'(?<!\w)'+re.escape(x)+r'(?!\w)',q,re.I) for x in options if len(x)>2):return
        src='MNB' if page=='MNB' else ('Wikiidézet' if page==PROV else 'Wikipédia')+' • '+page.lstrip('@')
        out.append(dict(cat=cat,q=q,o=options,a=0,src=src,url=url(page),id=fingerprint(cat+str(fact)),
                        style=style,level=level))
    def table(page):
        return list(rows(data.get(page,'')))
    # Egyeztetett szóalakok, nem tárolt közmondások.
    classes=[
        'fecske gólya galamb cinege rigó szarka varjú veréb túzok holló bagoly sas',
        'nyúl róka medve farkas kutya macska szamár disznó lúd ló tehén',
        'arany ezüst réz vas bronz gyémánt',
        'bors kömény paprika só fahéj',
        'nyarat telet tavaszt őszt',
        'almát körtét szilvát cseresznyét barackot',
        'alma körte szilva cseresznye barack',
        'aranyat ezüstöt pénzt kincset gyémántot',
        'fogát fülét hátát lábát szemét farkát',
        'korsó vödör kancsó pohár bögre',
        'szalonna kolbász sonka töpörtyű',
        'százat ezret tízet húszat ötvenet',
        'hal csuka ponty harcsa keszeg',
        'disznót lovat bikát farkast kutyát',
        'cégér reklám hírverés ajánlás',
        'siker győzelem szerencse munka',
        'fénylik ragyog csillog villog',
        'lónak kutyának ökörnek szamárnak tehénnek',
        'vermet gödröt árkot kutat',
        'fehér piros sárga kék zöld fekete',
        'lángja parazsa melege hamuja',
        'kárán hibáján példáján sikerén',
        'makkal búzával kukoricával árpával',
        'tanul dolgozik prédikál olvas',
        'kocsonya puding zselé hab',
        'kardod botod lándzsád késed',
        'gyümölcs sütemény falat étel',
        'takaród lepedőd párnád ágyad',
        'tanácsadó segítő barát útitárs',
        'szél vihar orkán szellő',
        'szó beszéd gondolat hang',
        'embert barátot szomszédot testvért',
        'fát szenet szalmát papírt',
        'szakács pincér cukrász pék',
        'pénz kenyér gazdagság vagyon']
    lex={x:c.split() for c in classes for x in c.split()}
    for line in re.findall(r'<b\b[^>]*>(.*?)</b>',data.get(PROV,''),re.S):
        line=plain(line).strip(' .!„”"')
        if not 13<=len(line)<=68 or re.search('[()/:│]|tótnak|kutyát,|tiszta vizet|bolond',line,re.I):continue
        for match in re.finditer(r'\b\w+\b',line):
            w=match[0].lower()
            if w not in lex or w in ('fénylik','kárán') or 'korán' in line and w!='aranyat':continue
            wrong=[x for x in lex[w] if not re.search(r'\b'+x+r'\b',line,re.I)]
            if line[:match.start()].lower().endswith((' a ',' az ')) or line[:match.start()].lower() in ('a ','az '):
                wrong=[x for x in wrong if article(x)==article(w)]
            if len(wrong)<3:continue
            masked=line[:match.start()]+'…'+line[match.end():]
            add(PROV,'Szólásmondás','szólás',1,line,random.choice(['Hogy szól a mondás?','Melyik szó illik a mondásba?'])+f'\n„{masked}”',w,pick(wrong))
    # A négy válasz mindig azonos szerepű adat ugyanabból a forrásból.
    books=[(r[1],r[2]) for r in table(BOOK) if len(r)==4 and r[3]=='M' and len(r[1])<31 and re.fullmatch(r'[A-ZÁÉÍÓÖŐÚÜŰ][^0-9<>|]{3,30}',r[2])]
    for i,(title,writer) in enumerate(books[:29]):
        if i>=9 and title not in ['A kőszívű ember fiai','Kincskereső kisködmön','A láthatatlan ember','Szent Péter esernyője','Piszkos Fred, a kapitány','Édes Anna','Árvácska','Sorstalanság','Bogáncs','Téli berek','A fekete város','Tóték','A tizennégy karátos autó']:continue
        level=1 if i<9 else 2
        writers=[w for t,w in books[:26] if w!=writer]
        titles=[t for t,w in books[:26] if w!=writer]
        add(BOOK,'Irodalom','szerző',level,title,random.choice([f'Ki a szerző? A könyv címe: „{title}”.',f'Ki írta a következő könyvet?\n„{title}”']),writer,cluster(writers,writer))
        add(BOOK,'Irodalom','könyv',level,title,f'A négy könyv közül melyiket írta {writer}?',title,cluster(titles,title))
    for page in [FILM,ACTRESS]:
        films=[]
        for r in table(page):
            if len(r) not in (4,5):continue
            actor,role,title,original=r[-4:]
            if not 5<len(actor)<26 or not 3<len(role)<27 or not 3<len(title)<=32:continue
            if any(c.isdigit() for c in actor) or 'Oscar' in actor or ' ' not in actor:continue
            if not re.fullmatch(r"[\w .’'-]+",actor) or not re.fullmatch(r"[\w .’'-]+",role):continue
            films.append((actor,role,title))
        familiar='Titanic|Forrest Gump|Ponyvaregény|Gladiátor|A bárányok hallgatnak|A keresztapa|Rocky|A Wall Street farkasa|A Vaslady|Az ördög Pradát visel|A zongorista|A király beszéde|A visszatérő|Taxisofőr|Amerikai szépség|A remény rabjai|A bolygó neve: Halál|Micsoda nő!|Csillag születik|Esőember|A Gyűrűk Ura|A Karib-tenger kalózai|Bohém rapszódia|Joker|A sötét lovag|A muzsika hangja|A napok romjai|Számkivetett|Gravitáció|Oppenheimer|A mindenség elmélete|Barbie|A híd a Kwai folyón|A szarvasvadász|A rettenthetetlen|A sebhelyesarcú|Taxi Driver|A nyughatatlan|A közösségi háló|A Passió|Aki legyőzte az időt'.split('|')
        for idx,(actor,role,title) in enumerate(films):
            if title not in familiar or title in ('Csillag születik','A keresztapa','Rocky','A nyughatatlan','A napok romjai') or role.lower() in ('szerep','szereplő'):continue
            wrong={x for x,_,_ in films[max(0,idx-50):idx+51]}-{x for x,_,t in films if t==title}
            level=1 if title in familiar[:5] else 2
            add(page,'Mozi','színész',level,title,f'Ki játszotta a megadott szerepet?\n{title} • {role}',actor,cluster(wrong,actor))
    champions=[]
    names='Egerszegi Krisztina|Hosszú Katinka|Szilágyi Áron|Puskás Ferenc|Milák Kristóf|Csollány Szilveszter|Darnyi Tamás|Hajós Alfréd|Kozák Danuta|Gyurta Dániel|Benedek Tibor|Berki Krisztián|Kovács Katalin|Kós Hubert|Keleti Ágnes|Balczó András|Kárpáti Rudolf|Kovács Ágnes|Liu Shaolin Sándor|Cseh László|Grosics Gyula|Kásás Tamás|Magyar Zoltán|Fábián László'.split('|')
    for r in table(OLY):
        if len(r)==5 and r[0] in names and r[3] in ('úszás','vívás','torna','öttusa','kajak-kenu','vízilabda','labdarúgás'):champions.append((r[0],r[3]))
    for person,sport in champions:
        level=1 if person in names[:6] else 2
        add(OLY,'Sport','bajnok',level,person,f'Melyik sportágban nyert olimpiai aranyat {person}?',sport,pick([s for p,s in champions if s!=sport]) if len(set(s for p,s in champions))>=4 else [])
        nameset=[p for p,s in champions if s!=sport]
        if len(nameset)>=3:add(OLY,'Sport','sportoló',level,person,f'Ki lett olimpiai bajnok ebben a sportágban?\n{sport.capitalize()}',person,cluster(nameset,person))
    for r in table(CUP):
        if len(r)==8 and re.fullmatch(r'20\d\d',r[0]) and r[0]>='2002' and re.search(r'\d[–-]\d',r[3]):
            teams=[r[j] for j in (2,4,5,7)]
            if all(re.fullmatch(r'[\w -]+',a) for a in teams):
                add(CUP,'Sport','foci',2,r[0],f'Melyik válogatott nyerte a {r[0]}. évi férfi labdarúgó-világbajnokságot?',teams[0],teams[1:])
    # A jelenleg használt sorozatot az utolsó teljes címletsor adja.
    notes={}
    for r in table(BANK):
        if len(r)<5 or not re.fullmatch(r'[\d ]+ Ft',r[2]):continue
        value=int(r[2].replace(' ','')[:-2])
        person=r[4] if 'mm' in r[3] else r[3]
        if 500<=value<=20000 and 6<len(person)<26:notes[value]=person.removeprefix('Gróf ')
    def money(v):return f'{v:,}'.replace(',',' ')+' Ft'
    if set(notes)=={500,1000,2000,5000,10000,20000} and len(set(notes.values()))==6:
        for val,who in notes.items():
            add(BANK,'Pénztárca','bankó',2,who,f'Ki van a mostani {money(val)[:-3]} forintos bankjegyen?',who,cluster(notes.values(),who))
            add(BANK,'Pénztárca','portré',2,who,f'Melyik mai bankjegyünkön látható {who}?',money(val),pick([money(n) for n in notes if n!=val]))
    # Élő címletlista alapján új vásárlási és visszajáró-feladatok.
    values={int(v.replace('-','')) for v in re.findall(r'megujitott-([0-9-]+)-forintos-bankjegy',data.get('MNB',''))}
    for v in sorted(values):
        if not 1000<=v<=20000:continue
        unit=v//10
        for k in range(2,10):
            price=k*unit
            wrong=[money(x*unit) for x in range(1,11) if x!=10-k]
            add('MNB','Fejszámolás','visszajáró',1,(v,k),f'A pénztárnál {money(price)} a végösszeg. {money(v)}-ot adsz. Mennyi jár vissza?',money(v-price),pick(wrong))
    for x,y in combinations(sorted(values),2):
        for k in (2,3,4):
            answer=x*k+y
            wrong={money(v) for v in [answer+x,answer-x,answer+2*x,y+x,k*y+x,y*2+k*x] if v!=answer}
            if len(wrong)>=3:add('MNB','Fejszámolás','összeg',1,(x,y,k),f'Karcsi tárcájában {k} darab {money(x)}-os és egy {money(y)}-os van. Mennyi ez együtt?',money(answer),pick(wrong))
    # Földrajz és helyismeret. Csak azonos táblázatsorba tartozó adatok.
    places='Ausztria Belgium Franciaország Olaszország Németország Görögország Spanyolország Portugália Magyarország Csehország Románia Horvátország Japán Kína Lengyelország Hollandia Norvégia Svédország Finnország Írország Dánia Szlovákia Szerbia Egyiptom Kanada Ausztrália Brazília India Argentína Törökország Svájc Bulgária Mexikó Thaiföld'.split()
    capitals={r[0]:r[1] for r in table(WORLD) if len(r)==5 and r[0] in places and r[0]!='Svájc' and re.fullmatch(r'[\w -]{3,18}',r[1])}
    for country,city in capitals.items():
        level=1 if country in places[:16] else 2
        neighbors=[x for x in capitals if x!=country and (x in places[:23] and x not in ['Japán','Kína'])==(country in places[:23] and country not in ['Japán','Kína'])]
        if len(neighbors)<3:continue
        add(WORLD,'Utazás','főváros',level,country,random.choice([f'Melyik ország fővárosában jársz, ha a város neve {city}?',f'Melyik ország fővárosa {city}?']),country,pick(neighbors))
        add(WORLD,'Utazás','célállomás',level,country,random.choice([f'Melyik város {country} fővárosa?',f'{country} fővárosába utazol. Mi lesz az úti célod?']),city,pick([capitals[x] for x in neighbors]))
    cities={r[0]:r[2] for r in table(CITIES) if len(r)>=8 and 'város' in r[1] and re.fullmatch(r'[\w-]+',r[2]) and ('megyei jogú' in r[1] or r[0] in 'Rácalmás Adony Bicske Sárbogárd Velence Dunaföldvár Paks Siófok Keszthely Balatonfüred Esztergom Vác Szentendre Cegléd Baja Gyula Makó Eger Sopron'.split())}
    for city,county in cities.items():
        other=[x for x in cities if cities[x]!=county and x not in cities[x] and x!='Velence']
        if city in county or city=='Velence' or len(other)<4:continue
        level=1 if county in ['Fejér','Tolna'] else 2
        add(CITIES,'Itthon','megye',level,city,f'Úti célod {city}. Melyik megyében van ez a város?',county,cluster(cities.values(),county))
        add(CITIES,'Itthon','város',level,city,f'A négy város közül melyik fekszik {county} megyében?',city,pick(other))
    # A négy válasz egymáshoz viszonyítva is ellenőrizhető legyen.
    solar=table(SPACE)
    planets=next((r[1:] for r in solar if len(r)==9 and r[0]=='' and 'Föld' in r),[])
    distances=next((r[1:] for r in solar if len(r)==9 and r[0].startswith('Átlagos naptávolság')),[])
    if len(planets)==len(distances)==8:
        ordered=[p for d,p in sorted(zip([float(t.split()[0].replace(',','.')) for t in distances],planets))]
        for i in range(1,7):
            add(SPACE,'Világűr','szomszéd',1 if i<4 else 2,ordered[i],f'Melyik bolygó kering {article(ordered[i-1])} {ordered[i-1]} és {article(ordered[i+1])} {ordered[i+1]} pályája között?',ordered[i],pick([p for j,p in enumerate(ordered) if abs(j-i)>1]))
        for four in combinations(ordered,4):
            far=random.choice([True,False])
            a=four[-1] if far else four[0]
            add(SPACE,'Világűr','sorrend',1 if a in (ordered[0],ordered[-1]) else 2,(four,far),'Melyik kering átlagosan a legközelebb a Naphoz a négy közül?' if not far else 'A négy közül melyik kering a legtávolabb a Naptól?',a,[x for x in four if x!=a])
    # Magyar ábécé, római feliratok és hétköznapi kémia.
    seq=re.search(r'A , Á , B , C , Cs .{1,180}? , Z , Zs',plain(data.get(ABC,'')))
    if seq:
        alphabet=seq[0].split(' , ')
        if len(alphabet)==40:
            for i in range(1,len(alphabet)-1):
                nearby=[x for x in alphabet[max(0,i-5):i+6] if x not in alphabet[i-1:i+2]]
                add(ABC,'Anyanyelv','ábécé',1,alphabet[i],f'Melyik betű maradt ki a 40 betűs magyar ábécéből?\n{alphabet[i-1]} • … • {alphabet[i+1]}',alphabet[i],pick(nearby))
    numerals={int(r[1]):r[0] for r in table(ROM) if len(r)>=2 and re.fullmatch('[IVX]+',r[0]) and r[1].isdigit() and 2<=int(r[1])<=21}
    for i,roman in numerals.items():
        nearby=[j for j in numerals if 0<abs(j-i)<=5]
        if len(nearby)<3:continue
        add(ROM,'Római számok','számjegy',1 if i<13 else 2,i,f'Melyik fejezetnél jársz, ha ezt látod a lap tetején?\n{roman}. fejezet',str(i)+'.',[str(x)+'.' for x in pick(nearby)])
        add(ROM,'Római számok','felirat',1 if i<13 else 2,i,f'Hogyan írnád római számmal ezt a számot?\n{i}',roman,[numerals[x] for x in pick(nearby)])
    symbols={r[2]:r[1] for r in table(ELEM) if len(r)>6 and r[0].isdigit() and r[2] in 'arany ezüst vas réz szén oxigén hidrogén kén hélium nitrogén kalcium nátrium klór magnézium cink alumínium higany ólom jód kálium urán'.split()}
    for el,sym in symbols.items():
        alt=[x for x,y in symbols.items() if x!=el and len(y)==len(sym)]
        if len(alt)<3:continue
        level=1 if el in 'arany vas oxigén hidrogén szén'.split() else 2
        add(ELEM,'Tudomány','vegyjel',level,el,f'Melyik elem vegyjele ez?\n{sym}',el,pick(alt))
        add(ELEM,'Tudomány','elem',level,el,f'Mi {article(el)} {el} vegyjele?',sym,[symbols[x] for x in pick(alt)])
    zodiac=[]
    for r in table(ZOD):
        if len(r)<7:continue
        m=re.search(r'– ([a-záéíóöőúüű]+) (\d+)\.',r[1])
        if m and int(m[2])>14:zodiac.append((r[0].split()[0],m[1]))
    if len(zodiac)==12:
        for i,(name,month) in enumerate(zodiac):
            nearby=[zodiac[(i+k)%12][0] for k in (-2,-1,1,2)]
            d=random.randint(5,14)
            add(ZOD,'Csillagjegyek','születésnap',2,month,f'Születésnap: {month} {d}. Melyik a hozzá tartozó nyugati csillagjegy?',name,pick(nearby))
    # Magyar fogások, szerepek egy étlapon.
    menu={}
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',data.get(KITCHEN,''),re.S):
        cells=re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',row,re.S)
        if len(cells)!=2:continue
        label=plain(cells[0])
        if label not in ('Főételek','Köretek','Édességek, desszertek','Fűszerek'):continue
        menu[label]=[plain(x) for x in re.findall(r'<a\b[^>]*>(.*?)</a>',cells[1],re.S) if re.fullmatch(r'[a-záéíóöőúüű -]{3,22}',plain(x))]
    savory=[x for k in ['Főételek','Köretek'] for x in menu.get(k,[]) if x in 'brassói aprópecsenye|csirkepaprikás|disznótoros|gulyás|harcsapaprikás|hortobágyi palacsinta|hurka|lecsó|paprikás krumpli|pörkölt|ragu|rakott krumpli|székelykáposzta|töltött káposzta|nokedli|tarhonya|tokány'.split('|')]
    sweet=[x for x in menu.get('Édességek, desszertek',[]) if x not in ['palacsinta','négercsók','barátfüle','rétes','túrógombóc','túrós gombóc','szilvás gombóc','fánk']]
    for group,others,clue in [(sweet,savory,'desszert'),(savory,sweet,'sós étel')]:
        for food in group:
            add(KITCHEN,'Konyha','étlap',1,food,random.choice([f'Karcsi összekeverte az étlapot. Melyik a {clue}?',f'Melyik a {clue} az alábbiak közül?']),food,cluster(others,food))
    # Állatnevek közvetlenül a fajlistákból.
    species={'madár':[r[4] for r in table(BIRD) if len(r)>6 and r[4] in ['fehér gólya','fekete gólya','füsti fecske','házi veréb','fekete rigó','széncinege','tőkés réce','szarka','nagy kócsag','szürke gém','holló','búbos banka','erdei fülesbagoly','jégmadár','kakukk','sárgarigó','túzok','hattyú','vörösbegy','barázdabillegető']]}
    for group,page in [('hal',FISH),('emlős',MAM),('hüllő',REP)]:
        species[group]=[]
        for li in re.findall(r'<li\b[^>]*>((?:(?!<li\b).)*?)</li>',data.get(page,''),re.S):
            name=plain(li).split(' (')[0].lower()
            if name in 'ponty|csuka|süllő|angolna|harcsa|balin|dévérkeszeg|amur|márna|kecsege|vörös róka|vaddisznó|mezei nyúl|keleti sün|európai őz|gímszarvas|vadmacska|közönséges vakond|eurázsiai hód|európai vidra|erdei mókus|mocsári teknős|fürge gyík|zöld gyík|fali gyík|vízisikló|erdei sikló|keresztes vipera'.split('|'):
                species[group].append(name)
    for group,page in [('madár',BIRD),('hal',FISH),('emlős',MAM),('hüllő',REP)]:
        for animal in species[group]:
            add(page,'Állatvilág','állat',1,animal,f'Melyik állatcsoportba tartozik {article(animal)} {animal}?',group,[x for x in species if x!=group])
            others=[x for k in species if k!=group for x in species[k]]
            if len(others)>=3:add(page,'Állatvilág','faj',1,animal,f'A négy állat közül melyik {group}?',animal,cluster(others,animal))
    # Két egymástól független sor közös kapcsolata.
    for source,cat,pairs,style,query in [
        (BOOK,'Irodalom',books,'közös szerző','Ki írta mindkét könyvet?'),
        (OLY,'Sport',champions,'közös sport','Melyik sportágban nyertek mindketten olimpiai aranyat?'),
        (CITIES,'Itthon',list(cities.items()),'közös hely','Melyik megyében van mindkét város?')]:
        buckets=defaultdict(list)
        for item,common in pairs:
            if len(item)<=23 and item!='Velence' and not (source==CITIES and item in common):buckets[common].append(item)
        for common,members in buckets.items():
            for one,two in combinations(sorted(set(members)),2):
                if source==BOOK and common not in ('Jókai Mór','Fekete István','Mikszáth Kálmán','Gárdonyi Géza','Móra Ferenc','Szabó Magda','Móricz Zsigmond','Rejtő Jenő'):continue
                if source==CITIES and common not in ('Fejér','Tolna','Pest','Somogy','Veszprém','Baranya','Bács-Kiskun'):continue
                add(source,cat,style,2,(one,two),query+'\n'+one+' • '+two,common,cluster(buckets,common))
    # A dalcím és az előadó közvetlenül a fesztivál táblázatából származik.
    songs=[]
    for r in table(MUSIC):
        if len(r) in (6,7,8) and re.fullmatch(r'\d{4}',r[0]) and ' (' in r[2] and not 'Nem jutott ki' in ' '.join(r):
            songs.append((r[1],r[2].split(' (')[0]))
    for artist,song in songs:
        if artist not in ['ByeAlex','Pápai Joci','Friderika','NOX','AWS','Wolf Kati','Charlie','Rúzsa Magdi','Freddie','Kállay-Saunders András']:continue
        wrong=[x for x,t in songs if t!=song and x!=artist]
        add(MUSIC,'Zene','dal',2,song,f'Ki képviselte Magyarországot ezzel a dallal az Eurovízión?\n„{song}”',artist,cluster(wrong,artist))
    # Szójáték az étlapról származó összetett szavakkal.
    for pool in [sweet,savory]:
        for food in pool:
            parts=food.split()
            if len(parts)!=2:continue
            prefixes={'guba':['somlói','dobos','hortobágyi','brassói'],'aprópecsenye':['somlói','dobos','székely','hortobágyi'],'palacsinta':['brassói','szegedi','debreceni','bajai']}.get(parts[1],[])
            if parts[1] in ('guba','aprópecsenye'):
                add(KITCHEN,'Konyha','kiegészítés',1,food,f'Melyik szóval lesz belőle ismert magyar ételnév?\n… {parts[1]}',parts[0],cluster(prefixes,parts[0]))
    return out

# Friss zenék és hírek. A forrásból csak szöveges adatok kerülnek a játékba.
from email.utils import parsedate_to_datetime
from datetime import datetime
import xml.etree.ElementTree as ET

CHART='Apple Music'
MET='HungaroMet'
NEWS={'Telex':'https://telex.hu/rss','HVG':'https://hvg.hu/rss','Index':'https://index.hu/24ora/rss/'}
FEEDS={**NEWS,CHART:'https://rss.marketingtools.apple.com/api/v2/hu/music/most-played/100/songs.json',MET:'https://www.met.hu/ismeret-tar/meteorologiai_alapismeretek/mi_mennyi/'}
def fresh(stamp,hours):
    try:
        dt=parsedate_to_datetime(stamp)
        if dt.tzinfo is None or not -900<=time.time()-dt.timestamp()<=hours*3600:return None
        return dt.strftime('%m.%d.')
    except (ValueError,TypeError,OverflowError,AttributeError):return None

def special(data):
    out=[]
    def emit(page,cat,style,topic,prompt,a,options,note='',source='',link='',level=1):
        choices=[a]+list(options)[:3]
        if len({x.casefold() for x in choices})!=4 or any(not x or len(x)>32 or '<' in x or '>' in x for x in choices):return
        if len(prompt)>102 or any(re.search(r'(?<!\w)'+re.escape(x)+r'(?!\w)',prompt,re.I) for x in choices):return
        out.append(dict(cat=cat,style=style,level=level,id=fingerprint(str(topic)),q=prompt,a=0,o=choices,note=note,
                        src=source or (page if page in FEEDS else 'Wikipédia • '+page),url=link or url(page)))
    def songs():
        feed=json.loads(data[CHART])['feed']
        stamp=fresh(feed.get('updated'),60)
        if not stamp or feed.get('country')!='hu':return
        entries=feed['results'][:100]
        if len(entries)<12:return
        counts=Counter(x['name'].strip().casefold() for x in entries)
        valid=[]
        for rank,x in enumerate(entries,1):
            title=x['name'].strip()
            artist=x['artistName'].strip()
            if counts[title.casefold()]!=1 or not 2<=len(title)<=40 or not 2<=len(artist)<=31:continue
            if re.search(r'feat\.|remix|\(live|\bft\.|explicit',title,re.I) or artist.casefold() in title.casefold():continue
            if not x['url'].startswith('https://music.apple.com/'):continue
            valid.append((rank,title,artist,x['url'],x.get('genres',[{}])[0].get('name')))
        for rank,title,artist,link,genre in valid:
            if rank>40:continue
            def names(x):return set(re.split(r', | & | és ',x.casefold()))
            pool={b:g for _,_,b,_,g in valid if not names(b)&names(artist) and b.lower() not in title.lower()}
            wrong=list(pool)
            random.shuffle(wrong)
            wrong.sort(key=lambda t:(len(names(t))!=len(names(artist)),pool[t]!=genre))
            if len(wrong)<3:continue
            emit(CHART,'Slágerlista','sláger','dal'+title,'Ki adja elő a magyar toplistán szereplő dalt?\n„'+title+'”',artist,wrong,
                f'{stamp} • {rank}. hely Magyarországon','Apple Music',link,1 if rank<=18 else 2)
    def press(page):
        raw=data[page]
        if '<!ENTITY' in raw:return
        root=ET.fromstring(raw)
        # Közismert témák jellegzetes szavai. A cím és az ajánló együtt adja a nyomokat.
        groups=[
          ('sportág','darts|tenisz|kosárlabda|kézilabda|labdarúgás|vízilabda|jégkorong|ökölvívás|úszás|atlétika|röplabda|Forma–1|kerékpársport|sakk','vb|világbajnokság|válogatott|bajnok|nyolcaddöntő|meccs|olimpia|futam|döntő|gól|csapat|torna|kupa|győzelem'),
          ('közösségi oldal','Facebook|Instagram|TikTok|Reddit|YouTube|Snapchat','lájk|videó|poszt|bejegyzés|gomb|újdonság|követő|megosztás|komment'),
          ('technológiai cég','Apple|Microsoft|Samsung|Nvidia|Google|Sony|Xiaomi|Huawei','telefon|chip|mesterséges intelligencia|újdonság|szerver|GPU|mobil|robot|készülék|laptop|ChatGPT|processzor|fejlesztés'),
          ('zenekar','Coldplay|Queen|Metallica|Imagine Dragons|Linkin Park|AC/DC|Tankcsapda|Halott Pénz|Bagossy Brothers Company','koncert|fellépés|klip|turné|fesztivál|album|zenekar|dal|színpad'),
          ('előadó','Azahriah|Pogány Induló|Rúzsa Magdi|Majka|Tóth Gabi|Taylor Swift|Lady Gaga|Dua Lipa|Beyoncé|Ed Sheeran|Adele|ByeAlex','koncert|klip|turné|fesztivál|album|dal|felvétel|gyerekkori|videó|színpad'),
          ('színész','Emma Watson|Tom Hanks|Brad Pitt|Leonardo DiCaprio|Julia Roberts|George Clooney|Margot Robbie|Tom Cruise|Johnny Depp|Keanu Reeves|Meryl Streep','Harry Potter|Oscar|film|szerep|mozi|premier|diploma|sorozat|színház|forgatás|színpad'),
          ('állat','kakadu|pingvin|elefánt|zsiráf|jegesmedve|oroszlán|panda|fóka|zebra|víziló|tigris|gorilla','állatkert|zene|kölyök|született|kifutó|gondozó|állatpark|csapat|tűzijáték|sláger'),
          ('jármű','vonat|autóbusz|villamos|metró|troli|repülőgép|komp','állomás|járat|közlekedés|menetrend|utas|megálló|útvonal|vonal|indulás|pályaudvar')]
        for item in root.iter('item'):
            stamp=fresh(item.findtext('pubDate'),48)
            link=item.findtext('link') or ''
            if not stamp or not link.startswith('https://') or urlsplit(link).hostname not in (urlsplit(NEWS[page]).hostname,'www.'+urlsplit(NEWS[page]).hostname):continue
            title=plain(item.findtext('title') or '').replace('vármegy','megy').replace('Vármegy','Megy')
            context=title+' '+plain(item.findtext('description') or '')[:340]
            if re.search('halál|meghalt|baleset|háború|áldozat|támadás|bántalmaz|gyilk|gyász|tragédi|szex|sérült|erőszak|temetés|elhunyt',context,re.I):continue
            for kind,subjects,keys in groups:
                matches=[s for s in subjects.split('|') if re.search(r'\b'+re.escape(s)+r'(?:\b|on\b|en\b|ra\b|nál\b|os\w*|ok\w*|világbajnokság\w*|ban\b|ben\b|ot\b|et\b|t\b|ról\b|ről\b)',context,re.I)]
                if len(matches)!=1:continue
                subject=matches[0]
                clues=[k for k in keys.split('|') if re.search(r'\b'+re.escape(k),context,re.I) and not subject.lower().startswith(k.lower())]
                if not clues:continue
                hints=re.findall(r'(?<![\w-])[A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]{2,} [A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]{2,}\b',context)
                if kind=='sportág' and hints and not any(x.lower() in hints[0].lower() for x in ('magyar','egyesült','tavaly','sport','kupa','nagy','európa')):
                    clues.insert(0,hints[0])
                # A hírben talált kifejezéseket párosítjuk. A megoldásnak is
                # szerepelnie kell az adott cikkben, egyetlen más opciónak sem.
                highlights=re.findall(r'\b(?:[a-záéíóöőúüű]+diplomá\w*|[a-záéíóöőúüű]+gomb\w*|[a-záéíóöőúüű]+döntő\w*|[a-záéíóöőúüű]+bérlés\w*|[a-záéíóöőúüű]+fesztivál\w*|ébresztőszó\w*|[a-záéíóöőúüű]+sorozat\w*)\b',context,re.I)
                def noun(text):
                    return re.sub(r'(diploma|diplomá|gomb|döntő|bérlés|fesztivál|ébresztőszó|sorozat)\w*$',lambda m:m[1].replace('diplomá','diploma'),text)
                clues=list(dict.fromkeys([noun(x) for x in highlights]+clues))
                if len(clues)<2:continue
                options=[s for s in subjects.split('|') if s!=subject and s.lower() not in context.lower()]
                if len(options)<3:continue
                if kind=='sportág':
                    if not hints or hints[0] not in clues:continue
                    question=f'Melyik sportághoz kötődik {article(page)} {page} hírében szereplő név?\n{hints[0]}'
                else:
                    # Elsősorban az eredeti cím jellegzetes, rövid szókapcsolatai.
                    words=re.findall(r'[\wÁÉÍÓÖŐÚÜŰáéíóöőúüű-]+',title)
                    phrases=[]
                    for i,w in enumerate(words):
                        if not any(w.casefold().startswith(k.casefold()) for k in clues) or subject.casefold() in w.casefold():continue
                        if i and words[i-1].islower() and words[i-1].endswith(('i','os','es','ás','és','a','ő')) and len(words[i-1])>3 and subject.casefold() not in words[i-1].casefold():
                            phrases.append(words[i-1]+' '+next((k for k in clues if w.casefold().startswith(k.casefold())),w))
                    selected=[]
                    for k in phrases+clues:
                        if any(k.lower() in prev.lower() or prev.lower() in k.lower() for prev in selected):continue
                        if len(k)>24 or subject.casefold() in k.casefold():continue
                        if len(' • '.join(selected+[k]))<=50:selected.append(k)
                        if len(selected)==3:break
                    if len(selected)<2 or (len(selected)<3 and not highlights and not phrases):continue
                    question=f'Melyik {kind} szerepel {article(page)} {page} hírében?\n'+' • '.join(selected)
                if kind=='színész' and 'Harry Potter' in context:
                    options=[x for x in ['Daniel Radcliffe','Emma Watson','Rupert Grint','Tom Felton','Bonnie Wright'] if x not in context]
                if len(question)>99 or len(options)<3:continue
                emit(page,'Hírvadász','hír','aktualitás'+subject.casefold(),question,subject,pick(options),stamp+' • '+page,page+' • Cikk',link,2)
                break
    def forecast():
        met=plain(data.get(MET,''))
        cloud=[('Felhőtlen','nincs felhő','Egyetlen felhőt sem lát.'),('Közepesen felhős','az égbolt felét','Az ég felét felhő takarja.'),('Borult','a teljes égboltot','Az egész égboltot felhő fedi.'),('Szűrt napsütés','a nap átsüt','Fátyolfelhőn át süt a nap.')]
        cloudy=[(name,desc) for name,signal,desc in cloud if name+' :' in met and signal in met.lower()]
        if len(cloudy)==4:
            for name,desc in cloudy:
                emit(MET,'Időjárás','égkép','ég'+name,f'Karcsi lett az időjós. Mit lát, ha ezt mondja?\n„{name}”',desc,[d for t,d in cloudy if t!=name])
        for page,terms,label,clue,desc,options in [
          ('Zápor',['helyi jellegű','rövid ideig','heves eső'],'zápor','A kertben hirtelen szakad, két utcával arrébb száraz az út. Hamar vége. Mi lehet ez?','Rövid, helyi, intenzív eső',['Egész napos, egyenletes eső','Apró cseppekben szitáló víz','A talajon megfagyó eső']),
          ('Zivatar',['villám','mennydörgés'],'zivatar','Karcsi villanást lát, aztán nagyot dördül az ég. Mit jelezne az időjós?','Villámlás és mennydörgés',['Önmagában a heves eső','Ködszitálás hajnalban','Tartós, egyenletes havazás'])]:
            text=plain(data.get(page,'')).lower()
            if all(word in text for word in terms):
                if random.random()<.5:
                    emit(page,'Időjárás','jelenség','idő'+label,clue,label,['szitálás','havas eső','ónos eső'],desc)
                else:
                    emit(page,'Időjárás','jelenség','idő'+label,'Mit jelent az időjárás-jelentésben ez a szó?\n'+label.capitalize(),desc,pick(options))
        wet=[m for m in re.finditer(r'(Néhol|Helyenként|Elszórtan|Szórványosan|Több helyen|Többfelé|Sokfelé) : az adott terület (\d+)–(\d+)%-án',met)]
        if len(wet)>=6:
            for _ in range(6):
                four=sorted(random.sample(wet,4),key=lambda m:int(m[2]))
                if int(four[-1][2])-int(four[0][3])<30:continue
                high=random.choice([True,False])
                if high:four.reverse()
                emit(MET,'Időjárás','felhő','fedettség'+four[0][1],'Melyik előrejelzésben érinti az eső a '+('legnagyobb' if high else 'legkisebb')+' területet?',four[0][1],[m[1] for m in four[1:]],four[0][2]+'–'+four[0][3]+'% a területből',level=2)
    def playtime():
        # Magyar városok valódi névrészeinek újrapárosítása.
        real={r[0] for r in rows(data.get(CITIES,'')) if len(r)>=8 and 'város' in r[1]}
        roots=['Duna','Balaton','Tisza','Hajdú','Kiskun','Nagy','Kis','Szent','Buda','Felső','Alsó','Új']
        bits=[(p,x[len(p):],x) for x in sorted(real) for p in roots if x.startswith(p) and len(x)>len(p)+3]
        if len(real)>275 and len(bits)>=8:
            for p,tail,city in bits:
                other=[t for prefix,t,c in bits if prefix!=p and p+t not in real and p+t not in ('Dunaszerdahely','Dunaszentgyörgy')]
                if not other:continue
                fake=p+random.choice(other)
                emit(CITIES,'Karcsi blöfföl','városnév','blöff'+fake,'Karcsi átírta az egyik táblát. Melyik NEM mai magyarországi város?',fake,[city]+pick([c for _,_,c in bits if c!=city],2),'A többi három valódi város.')
        icons={'egri':'🏰','csillagok':'⭐ ⭐','vuk':'🦊','tüskevár':'🌵 🏰','arany':'🥇','ember':'👨','aranyember':'🥇 👨','vörös':'🔴','fekete':'⚫','két':'2️⃣','lotti':'👧 👧','öreg':'👴','halász':'🎣','tenger':'🌊','testőr':'⚔️','három':'3️⃣','herceg':'🤴','kis':'🤏','gyűrűk':'💍 💍','ura':'👑','háború':'⚔️','béke':'🕊️','micimackó':'🐻 🍯','kőszívű':'🪨 ❤️','fiai':'👦 👦 👦','szél':'💨','farkas':'🐺','kincskereső':'🔎 💰','kisködmön':'🧥','esernyője':'☂️','szent':'😇','legyek':'🪰 🪰','rózsa':'🌹','neve':'🏷️','erdő':'🌲 🌳','téli':'❄️','berek':'🌳','madarak':'🐦','tizennégy':'1️⃣ 4️⃣','autó':'🚗','karátos':'💎'}
        books=[r[1].split(' I–III')[0] for r in rows(data.get(BOOK,'')) if len(r)==4 and r[3] in ('M','V') and len(r[1])<=30]
        for title in books[:75]:
            clues=[icons[w] for w in re.findall(r'\w+',title.lower()) if w in icons]
            if len(clues)<2 and title not in ('Micimackó','Vuk','Tüskevár'):continue
            emit(BOOK,'Képrejtvény','emoji','Irodalom'+title,'Karcsi csak képekkel üzen. Melyik könyvre gondol?\n'+'  '.join(clues),title,cluster(books[:32],title))
        worldrows=list(rows(data.get(WORLD,'')))
        for r in worldrows:
            if len(r)!=5 or r[0] not in ('Magyarország','Franciaország','Olaszország','Spanyolország','Ausztria','Németország','Görögország','Finnország','Lengyelország','Csehország','Dánia','Portugália','Japán'):continue
            name,city=r[:2]
            if not city.isalpha():continue
            wrong=[t[0] for t in worldrows if len(t)==5 and t[0]!=name and t[0] in ('Szerbia','Ausztria','Görögország','Franciaország','Olaszország','Belgium','Németország','Magyarország','Spanyolország','Hollandia')]
            emit(WORLD,'Tükörszöveg','tükör','Utazás'+name,'Karcsi visszafelé írta a fővárost. Melyik országban jár?\n'+city[::-1].upper(),name,pick(wrong),city)
    for task in [songs,forecast,playtime]+[lambda p=p:press(p) for p in NEWS if p in data]:
        try:task()
        except (ValueError,KeyError,AttributeError,TypeError,ET.ParseError,IndexError) as err:
            print('Kimaradt forrás:',type(err).__name__,flush=True)
    return out


def choose(items,n,used):
    # A sorrend a nehézség, a frissesség és a változatosság szerint alakul.
    result=[]
    taken=set(used)
    stems=set()
    counts=Counter()
    styles=Counter()
    answers=Counter()
    slots=Counter()
    recent=[]
    families={'Utazás':'hely','Itthon':'hely','Római számok':'szám','Fejszámolás':'szám','Anyanyelv':'nyelv','Szólásmondás':'nyelv'}
    current={'Hírvadász','Slágerlista'}
    schedule=[{'Slágerlista'},{'Időjárás'},{'Hírvadász'}]
    if random.choice([True,False]):schedule[0],schedule[1]=schedule[1],schedule[0]
    while len(result)<n:
        i=len(result)
        want=1 if i<min(3,n) or random.random()<.54 else 2
        def weight(t):
            cat=t['cat']
            kind=families.get(cat,cat)
            return (int(bool(recent) and kind==recent[-1]),
                    counts[cat]-(.75 if t['style']=='jelenség' else 0)+(kind in recent[-3:])*.75+styles[t['style']]*.22+
                    (t['level']!=want)*(.95 if i>=3 else 3)+answers[t['o'][0]]*1.25+
                    (.35 if cat in ('Római számok','Fejszámolás','Csillagjegyek') else 0)+random.random()*.6)
        pool=[t for t in items if t['id'] not in taken and t['q'] not in stems]
        if not pool:break
        if i%10 in (1,3,6):
            focus=schedule[{1:0,3:1,6:2}[i%10]]
            subset=[t for t in pool if t['cat'] in focus and (not recent or recent[-1]!=t['cat'])]
            if subset:pool=subset
        else:
            other=[t for t in pool if t['cat'] not in current|{'Időjárás'}]
            if other:pool=other
        t=min(pool,key=weight)
        q=t.copy()
        cat=q['cat']
        recent.append(families.get(cat,cat))
        taken.add(q['id'])
        stems.add(q['q'])
        counts[cat]+=1
        styles[q.pop('style')]+=1
        q.pop('level')
        a,*others=q['o']
        answers[a]+=1
        random.shuffle(others)
        idx=min(range(4),key=lambda j:slots[j]+random.random()*1.8+(len(result)>1 and result[-1]['a']==result[-2]['a']==j)*5)
        slots[idx]+=1
        others.insert(idx,a)
        q.update(o=others,a=idx)
        result.append(q)
    return result

def fetch(n,used,with_bonus=False):
    # A forrásszöveg sem marad meg két játék között.
    base=[CHART,MET,BOOK,PROV,'Zápor',CITIES,WORLD,*NEWS,'Zivatar',random.choice([FILM,ACTRESS]),random.choice([MAM,BIRD,FISH,REP]),OLY,KITCHEN]
    extra=[MUSIC,BANK,ABC,ELEM,ZOD,'MNB',SPACE,ROM,CUP]
    random.shuffle(extra)
    pages=base+extra[:min(len(extra),4+n//5)]
    if n>15 or len(used)>30:
        pages+=extra+[FILM,ACTRESS,MAM,BIRD,FISH,REP]
    pages=list(dict.fromkeys(pages))
    data={}
    def request(page):
        return get(url(page)).decode('utf-8-sig',errors='replace')
    pool=ThreadPoolExecutor(max_workers=8)
    try:
        tasks={pool.submit(request,p):p for p in pages}
        for f in as_completed(tasks,timeout=18):
            try:data[tasks[f]]=f.result()
            except Exception as e:print('Nem elérhető:',tasks[f],type(e).__name__,flush=True)
    except TimeoutError:pass
    finally:pool.shutdown(wait=False,cancel_futures=True)
    print('Elérhető források:',len(data),'/',len(pages),flush=True)
    if not data:return ([],None) if with_bonus else []
    try:
        candidates=generate(data)
    except (ValueError,TypeError,IndexError,KeyError):
        # Egy megváltozott táblázat ne állítsa le a többi témát.
        candidates=[]
        for page,raw in data.items():
            try:candidates.extend(generate({page:raw}))
            except (ValueError,TypeError,IndexError,KeyError):continue
    bonus=[]
    for t in special(data):
        if t['style'] in ('városnév','emoji','tükör'):bonus.append(t)
        else:candidates.append(t)
    main=choose(candidates,n,used)
    if not with_bonus:return main
    # A ráadás egyetlen külön kártya, nem számít bele a menetekbe vagy a pontokba.
    remaining=[t for t in bonus if t['id'] not in used and t['id'] not in {q['id'] for q in main}]
    if remaining:
        mode=random.choice(sorted({t['style'] for t in remaining}))
        remaining=[t for t in remaining if t['style']==mode]
    extra=choose(remaining,1,set())
    return main,extra[0] if extra else None


lock=threading.Lock()
players={}
seen=set()
G=dict(phase='lobby',qs=[],i=0,end=0,run='',error='')
now=time.monotonic
def reset():
    G.update(phase='lobby',qs=[],i=0,end=0,run='',error='',bonus=None)
    for p in players.values():p.update(score=0,ans=None,gain=0)

def load(run,n,used):
    try:qs,bonus=fetch(n,used,True)
    except Exception as err:
        print('Kérdésgenerálás:',type(err).__name__,flush=True)
        qs=[]
    with lock:
        if G['run']!=run or G['phase']!='load':return
        if len(qs)<n:
            reset()
            G['error']=f'Most {len(qs)} új kérdés készülhetett. Próbáld újra, vagy engedélyezd a korábbi témák ismétlését.'
        else:G.update(phase='ready',qs=qs,bonus=bonus,end=now()+3.4)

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
    elif phase in ('ready','show') and (t>=G['end'] or (phase=='show' and all(p.get('skip') for p in players.values()))):
        if phase=='show':G['i']+=1
        if G['i']==len(G['qs']):
            G.update(phase='end',end=0)
            return
        for p in players.values():p.update(ans=None,gain=0,skip=False)
        G.update(phase='q',end=t+20)
        seen.add(G['qs'][G['i']]['id'])
    elif phase=='q' and (t>=G['end'] or all(p['ans']!=None for p in players.values())):
        good=[p for p in players.values() if p['ans']==G['qs'][G['i']]['a']]
        for p in good:p['gain']=1
        if good:min(good,key=lambda p:p['at'])['gain']=1.5
        for p in good:p['score']+=p['gain']
        for p in players.values():
            p['skip']=p['ans'] is not None and t-p['at']>=0.35
        G.update(phase='show',end=t+1.85)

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
    if action=='next' and p and G['phase']=='show' and d.get('run')==G['run'] and d.get('i')==G['i']:
        p['skip']=True
        tick(t)
    phase=G['phase']
    s=dict(phase=phase,host=host,run=G['run'],i=G['i'],total=len(G['qs']),left=max(0,G['end']-t),error=G['error'],
           top=sorted([[x['name'],x['score'],x['gain']] for x in players.values()],key=lambda row:-row[1]))
    if p:s.update(pid=pid,name=p['name'],ans=p['ans'],gain=p['gain'])
    if phase in ('q','show'):
        q=G['qs'][G['i']]
        s.update(q=q['q'],cat=q['cat'],o=q['o'],answered=sum(x['ans']!=None for x in players.values()))
        if phase=='show' or (p and p['ans'] is not None):
            s.update(q)
            if p and phase=='q':
                s['gain']=0 if p['ans']!=q['a'] else (1 if any(x['ans']==q['a'] and x['at']<p['at'] for x in players.values()) else 1.5)
            if p and phase=='show':s['skip']=bool(p.get('skip'))
    if phase=='end':
        s['ids']=[x['id'] for x in G['qs']]
        if G.get('bonus'):
            s['bonus']=G['bonus']
            s['ids'].append(G['bonus']['id'])
            seen.add(G['bonus']['id'])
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
body{overscroll-behavior:none}
main{width:min(94%,560px);margin:auto;height:100vh;height:100dvh;padding:max(5px,env(safe-area-inset-top)) 0 max(6px,env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:6px;overflow-wrap:anywhere}
header{flex:none;padding:0;gap:4px;letter-spacing:.5px}
header .row{gap:4px}header .small,.small{min-height:32px;padding:5px 8px;font-size:12px}
#view{min-height:0;overflow:auto;scrollbar-width:thin;padding:4px 3px 6px;flex:0 1 auto;margin:auto 0}
#view>*:first-child{margin-top:0}
#scores{min-width:0}#foot:empty,#scores:empty{display:none}
#foot{display:flex;align-items:center;justify-content:space-between;gap:6px}
#foot .small{flex-shrink:0}
#scores .strip{display:flex;gap:6px;overflow-x:auto;scrollbar-width:thin;align-items:center;padding:1px 0}
.chip{display:flex;align-items:center;gap:6px;flex:none;border:1px solid #ffffff29;background:#231b46;border-radius:12px;padding:7px 10px;font-size:13px}
.chip b{color:#ffdc76}.me{border-color:#a88bee;background:#42316c}
#board{position:fixed;inset:0;z-index:8;background:#100829dc;display:grid;place-items:center;padding:14px}
#board[hidden]{display:none}
#board .box{width:min(100%,460px);max-height:88vh;overflow:auto;background:#291e50}
#board .row{position:sticky;top:0;background:#291e50;padding-bottom:5px}
.box{padding:12px;margin:6px 0;border-radius:18px}
h1,h2,p{margin:5px 0}h2{font-size:clamp(17px,4.7vw,23px)}
.hint,small{font-size:13px}button,input{padding:10px 12px;min-height:44px}
.mark{padding:6px;border-width:2px;margin:4px auto 10px;transform:rotate(-2deg)}
.mark b{font-size:clamp(30px,8vw,48px)}
.karcsi{margin:3px auto 8px;max-width:245px;padding-bottom:6px}
.karcsi:before{height:15px;margin-bottom:3px}
.karcsi .goat{width:clamp(78px,17vh,142px)}
.bubble{margin:4px 0 0;padding:6px;font-size:15px}
details{font-size:13px}summary{cursor:pointer}details img{max-width:100%}
.clock{width:44px;height:44px;padding:3px}.clock b{font-size:20px}
.track{margin:7px 0;height:5px}.answers{gap:11px 9px;margin:10px 0 13px}
.opt{min-height:clamp(68px,12vh,102px);padding:9px;justify-content:center;gap:4px;font-size:clamp(15px,4.5vw,19px);line-height:1.2}
.opt b{padding:2px 6px;font-size:12px}.opt.pick{outline:2px solid #ffe478}
.view-result{padding:8px 10px;text-align:left;flex:1;min-width:0}
.view-result h2{color:#79ffbe;font-size:clamp(18px,5vw,24px)}
.view-result a{font-size:12px}
.feedback{margin:8px 0;background:#201844;border:1px solid #9a7deb66;border-radius:18px;overflow:hidden}
.feedback .karcsi{width:41%;max-width:180px;border-radius:15px;margin:0;box-shadow:none}
.feedback .goat{width:clamp(76px,15vh,114px)}.feedback .bubble{font-size:13px}
#wait{font-size:14px;margin:6px 0}#answered{font-size:13px;color:#dacfff}
#next{padding:9px;margin-top:3px;min-height:40px}
.podium{margin-top:10px}.ped{font-size:14px;padding:6px 3px;min-height:68px!important}
.ped:first-child{min-height:88px!important}.ped:nth-child(2){min-height:78px!important}
h1{font-size:clamp(21px,5vw,32px)}
body[data-page=lobby] .karcsi .goat,body[data-page=ready] .karcsi .goat{animation:arrival .95s cubic-bezier(.27,.75,.32,1) both,bob 2s .95s infinite}
@keyframes arrival{0%{transform:translate(-80%,95%) rotate(-40deg)}36%{transform:translate(8%,-10%) rotate(16deg)}55%{transform:scale(1.15,.82) translateY(10%)}78%{transform:translateY(-8%) rotate(-9deg)}100%{transform:none}}
.karcsi.welcome .goat{animation:salute .84s both!important}
@keyframes salute{0%,100%{transform:none}25%{transform:rotate(-16deg) translateY(-9px)}55%{transform:rotate(12deg) scale(1.1)}80%{transform:rotate(-5deg)}}
.karcsi.welcome .eyes{animation:blink .7s both}
body[data-page=lobby] .karcsi{cursor:pointer}
body[data-page=q] #sound,body[data-page=show] #sound{display:none}
@media(max-height:680px){
 main{gap:4px}#view .karcsi .goat{width:80px}.karcsi:before{height:11px}.bubble{font-size:14px}
 .mark b{font-size:27px}.box{padding:9px}.hint{font-size:12px}.line{padding:6px}
 h2{font-size:17px}.tag{font-size:11px}.chip{padding:5px 8px}.opt{padding:7px;min-height:65px}
 body[data-page=lobby] .box .tag{display:none}body[data-page=end] .karcsi{display:none}
}
@media(max-width:350px){
 header{font-size:11px}header .small{padding:4px 6px;font-size:11px}
 .opt{font-size:14px}.feedback .bubble{font-size:12px}.feedback{gap:2px}
}
@media(max-height:500px){
 main{gap:3px;max-width:760px;padding:3px 0}
 .mark,.hint,body[data-page=lobby] .box h2,body[data-page=ready] .karcsi,body[data-page=load] .karcsi{display:none}
 .clock{width:32px;height:32px}.clock b{font-size:15px}#view .box{margin:0 0 4px;padding:5px 8px}
 .track{height:3px;margin:3px 0}h2{margin:2px 0;font-size:16px}
 .answers{gap:8px;margin:5px 0 8px}.opt{flex-direction:row;align-items:center;justify-content:flex-start;min-height:44px;padding:6px;font-size:14px}
 #view .feedback .karcsi .goat{width:52px}.feedback{margin:4px 0}.feedback .karcsi:before{display:none}
 .feedback .bubble{margin:0;padding:2px}.view-result{padding:3px}
 #next{min-height:32px;padding:4px;font-size:14px}
 #answered,#wait{margin:2px 0;font-size:12px}
 .ped,.ped:first-child,.ped:nth-child(2){min-height:0!important}
}
@media(max-height:500px) and (orientation:landscape){
 main{width:95%}#view{padding-top:0}body[data-page=lobby] #view{display:grid;grid-template-columns:35% 1fr;gap:8px;align-items:center}
 body[data-page=lobby] .karcsi{grid-row:span 2;width:100%;margin:0}
 body[data-page=lobby] .box{margin:0;padding:6px}
 body[data-page=lobby] .box p{margin:4px 0}
 .drape{width:5px}
 #foot{position:relative}#scores{margin-right:186px;min-height:32px}
 #scores:not(:empty)+#foot{margin-top:-35px;align-self:flex-end}
 .chip{font-size:12px}.tag{font-size:10px}
}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
#scores .strip{overflow:visible;cursor:pointer}
.chip{min-width:0;flex:1 1 0;justify-content:space-between;font-size:12px;padding:6px 8px;gap:4px}
.chip span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chip b{white-space:nowrap}
#board .line span{min-width:0}
@media(max-height:500px) and (orientation:landscape){#scores{margin-right:196px}}
@media(max-width:350px){.view-result h2{font-size:16px}.view-result{font-size:14px;padding:6px 5px}}
#bonusPanel:not([hidden]){display:grid;place-items:center;position:fixed;inset:0;z-index:10;background:#100829e8;padding:12px}
#bonusPanel .box{max-width:470px;width:100%;max-height:92dvh;background:#291e50;overflow:auto}
.bonusOptions{display:grid;gap:8px;grid-template-columns:repeat(2,minmax(0,1fr));margin:14px 0}
.bonusOptions div{padding:10px;background:#42316c;border-radius:12px;overflow-wrap:anywhere;text-align:left;font-weight:bold}
#bonusPanel h2{margin:12px 0;white-space:pre-line}
#secret{margin-bottom:13px}
#view .feedback small{font-size:12px}
@media(max-height:540px){#bonusPanel .box{max-height:88vh}.bonusOptions{margin:6px 0}.bonusOptions div{padding:5px}}
</style>
<div class="stage"><div class="drape"></div><div class="drape r"></div></div><canvas id="fx"></canvas><div id="net"></div>
<main><header>★ KVÍZPARTI <div class="row"><button class="small" id="sound">♪ Finálépróba</button><button class="small" id="mute">Némítás</button></div></header><div id="view"></div><div id="scores"></div><div id="foot"></div></main><section id="bonusPanel" role="dialog" aria-label="Közös ráadás" hidden><div class="box"><div id="bonusContent"></div><button class="small" onclick="document.getElementById('bonusPanel').hidden=true">Vissza a dobogóhoz</button></div></section><div id="board" hidden><div class="box"><div class="row"><b class="gold">Pontállás</b><button class="small" onclick="toggleBoard()">Bezárás ×</button></div><div id="all"></div></div></div>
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
let celebrated=null,ctx,muted=false,voice=new Audio('data:audio/mpeg;base64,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qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqkxBTUUzLjEwMKqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqr/+3jEMgPAAAGkAAAAIAAANIAAAASqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqo='),clip=null,source=null,loading=false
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
function finale(){
 if(muted)return
 unlock();stopVoice()
 let rate=1
 if(clip&&ctx&&ctx.state=='running'){
 source=ctx.createBufferSource();source.buffer=clip;source.playbackRate.value=rate
 source.connect(ctx.destination);source.start();return
 }
 voice.currentTime=0;voice.playbackRate=rate
 let play=voice.play()
 if(play)play.catch(e=>{if(e.name==='AbortError')return;$('sound').textContent='Hang újra';beep(540,.25)})
}
$('sound').onclick=()=>{muted=false;$('mute').textContent='Némítás';finale()}
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'Hang be':'Némítás';if(muted){hello.pause();stopVoice();if(ctx)ctx.suspend()}else unlock()}
function beep(hz,len=.1){
 if(!ctx||muted)return
 let t=ctx.currentTime,g=ctx.createGain(),o=ctx.createOscillator()
 o.type='triangle';o.frequency.value=hz
 g.gain.setValueAtTime(.085,t);g.gain.exponentialRampToValueAtTime(.001,t+len)
 o.connect(g);g.connect(ctx.destination);o.start(t);o.stop(t+len)
}
function party(){

 const c=$('fx'),p=c.getContext('2d'),w=c.width=innerWidth,h=c.height=innerHeight
 let sparks=[],start=performance.now(),next=0
 function frame(t){
 p.clearRect(0,0,w,h);if(state.phase!='end'||t-start>5500)return
 if(t-start>=next&&next<4050){
 next+=450;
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
const hello=new Audio('data:audio/mpeg;base64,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')
let greeted=false
function welcome(){
 if(greeted||muted)return
 greeted=true;unlock()
 const card=document.querySelector('.karcsi')
 if(card){card.classList.add('welcome');setTimeout(()=>card.classList.remove('welcome'),860)}
 hello.play().catch(()=>{greeted=false})
}
document.addEventListener('click',e=>{
 if(state.phase=='lobby'&&e.target.closest('.karcsi,#name,#count'))welcome()
})
function toggleBoard(){$('board').hidden=!$('board').hidden}
function showBonus(){
 let b=state.bonus
 if(state.phase!='end'||!b)return
 $('bonusPanel').hidden=false
 $('bonusContent').innerHTML=`<div class="tag">${E(b.cat)} • Ráadás</div><small>Időkorlát és pontozás nélkül</small><h2>${E(b.q)}</h2>
 <div class="bonusOptions">${b.o.map((t,i)=>'<div>'+('ABCD'[i])+'. '+E(t)+'</div>').join('')}</div>
 <div id="secret"><button onclick="revealBonus()">Mutasd a megfejtést!</button></div>`
}
function revealBonus(){
 let b=state.bonus
 if(b&&state.phase=='end')$('secret').innerHTML=`<h2 style="color:#6bffb4">✓ ${E(b.o[b.a])}</h2><small>${E(b.note||'')}</small> <a href="${E(b.url)}" target="_blank" rel="noopener noreferrer">Forrás</a>`
}
function advance(){ask('next',{run:state.run,i:state.i})}
function draw(s){
 state=s;deadline=performance.now()+s.left*1000
 if(s.id||s.ids){used=Array.from(new Set(used.concat(s.ids||[s.id]))).slice(-2500);save('used',JSON.stringify(used))}
 pid=s.pid||'';save('pid',pid)
 let k=[s.phase,s.run,s.i,s.host,pid,s.ans,s.skip,s.error].join('|'),v=$('view'),live=s.phase=='q',reveal=s.phase=='show'
 if(k!=key){
 document.body.dataset.page=s.phase
 $('board').hidden=true;$('bonusPanel').hidden=true
 v.scrollTop=0
 if(live||reveal||s.phase=='end')hello.pause()
 if(s.phase=='lobby'&&!pid)greeted=false
 if(s.phase!='end'){celebrated=null;stopVoice()}
 key=k;window.scrollTo(0,0);last=0;pending=false
 $('foot').innerHTML=pid?'<button class="small" onclick="toggleBoard()">Pontállás</button><button class="small" onclick="ask(\'leave\')">Kilépés</button>':''
 if(s.phase=='lobby'){
 v.innerHTML=goat('',pid?'Meee-het a játék?':'Szia! Koppints rám!')+logo+(pid?
 `<div class="box"><div class="tag">${s.host?'Te vagy a házigazda':'Játékra kész'}</div><h2>Szia, ${E(s.name)}!</h2>
 ${s.host?`<p><label for="count">Hány kérdés legyen?</label></p><div class="row"><input id="count" style="width:28%" type="number" min="1" max="100" value="10"><button onclick="start()">Játék indítása ▶</button></div><p class="hint">1–100 friss kérdés • 20 mp kérdésenként</p>`:'A házigazda indítja a játékot.'}
 <p class="gold">${E(s.error)}</p>${s.error?'<button class="small" onclick="start(true)">Újragenerálás ismétlés engedélyezésével</button>':''}</div>
 <details><summary>Meghívás QR-kóddal</summary><img width="154" alt="Kvízparti" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJQAAACUAQAAAABdRz15AAABIklEQVR4nO2WsW0EMQwEhw/nyw6u/7Kug2UF6+AMB/Z/8OaFViJoAS6GIgWqws81j18S/GsvtarqGqaqq6rXfkoQ3ZGV3MBcjTnhbKqXfh/X1pCK+22WF9rJiedvsb/4QnMeuELonV+FAn2dBuTV+yBJEmLZSpJ46SeMjUCytfYjMZGFUPZ+EoqDJYt9voAlE0l38CFQEhxbN9QjMSYmCku+BzDd6jTueTv2GZ+JhYMSL/N9AIfrIMIzdQNfsBPiYN/QL1LkJI6v4mz5fJUVR2u/B0xTnAVH3XN/uXo6Utj23/XeBESWuKFflKBk3Pjd2Gd8QgqRA9Iy3+/5NqMhZd0yLydkmknj9byMSdUcEXN6PX+niia44HiX5eeq///kSvsEyTboaWK1638AAAAASUVORK5CYII="><br>kvizparti.onrender.com</details>`:
 `<div class="box"><div class="tag">Kecske Karcsi bemutatja</div><h2>Hogy hívnak?</h2>
 <form onsubmit="event.preventDefault();join()"><p><input required id="name" autocomplete="nickname" maxlength="16" placeholder="Játékosnév" aria-label="Játékosnév"></p>
 <button>Beszállok a játékba ▶</button></form></div>`)+
 '<p class="hint">20 másodperc • 1 pont a jó válaszért<br>+0,5 pont a leggyorsabb helyes válaszért</p>'
 }else if(s.phase=='load'||s.phase=='ready'){
 v.innerHTML=goat('','Meee-het? Indul a móka!')+logo+(s.phase=='load'?'<h2>Karcsi most állítja össze a kérdéseket…</h2><p>Slágerlisták, hírek, fejtörők…</p>':'<h2>Vigyázz, kész…</h2><b class="gold" style="font-size:98px" id="ready"></b>')
 }else if(live||reveal){
 let ok=s.ans===s.a,feedback=reveal||s.ans!=null
 let info= !pid?'Megoldás':ok?(s.gain===1.5?'Leggyorsabb! +1,5 pont':'Helyes! +1 pont'):s.ans==null?'Lejárt az idő!':'Hibás válasz • 0 pont'
 v.innerHTML=`<div class="box"><div class="row"><div class="tag">${E(s.cat)}</div><b>${s.i+1} / ${s.total}</b>${live?'<div class="clock" id="clock"><b id="num"></b></div>':'<b class="gold">Megoldás</b>'}</div>
 ${live?'<div class="track"><i id="bar"></i></div>':''}<h2>${E(s.q)}</h2></div>`
 if(!feedback){
 v.innerHTML+=`<div class="answers">${s.o.map((o,i)=>`<button style="--c:${['#ca2558','#205fd3','#08756b','#9140c7'][i]};--s:${['#81103b','#153688','#004d49','#4f1d83'][i]};animation-delay:${i*.02}s" class="opt" onclick="vote(${i})" ${!pid?'disabled':''}><b>${['▲ A','◆ B','● C','■ D'][i]}</b><span>${E(o)}</span></button>`).join('')}</div>
 ${!pid?'<small>A következő játékba tudsz beszállni.</small>':''}<div id="answered"></div>`
 }else{
 v.innerHTML+=`<div class="feedback row" role="status">${goat(!pid?'':ok?'win':'sad',!pid?'':ok?'Meee-sés! Talált!':s.ans==null?'Idő van!':'Meee-llé ment…')}<div class="view-result"><b class="gold">${info}</b>
 ${!ok&&s.ans!=null?'<p>Tipped: <s>'+E(s.o[s.ans])+'</s></p>':''}
 <h2>✓ ${E(s.o[s.a])}</h2>${s.note?'<small>'+E(s.note)+'</small><br>':''}<a href="${E(s.url)}" target="_blank" rel="noopener noreferrer">${E(s.src)}</a></div></div>
 ${live?'<div id="wait" class="gold">Várakozás a többi játé-KOS-ra.</div><div id="answered"></div>':pid&&!s.skip?'<button id="next" onclick="advance()">'+(s.i+1==s.total?'Eredményhirdetés':'Következő kérdés')+' ▶</button>':'<small>Mindjárt folytatjuk…</small>'}`
 }
 }else if(s.phase=='end'){
 let winners=s.top.filter(x=>x[1]==s.top[0][1])
 if(celebrated!==s.run){celebrated=s.run;finale()}v.innerHTML=goat('win','Meee-kkora parti volt!')+'<div class="tag">★ '+(winners.length>1?'Holtverseny':'A bajnok')+' ★</div><h1 style="overflow-wrap:anywhere" class="gold">'+winners.map(x=>E(x[0].toLocaleUpperCase('hu'))).join(' • ')+'</h1><div class="podium">'+s.top.slice(0,3).map(([name,n],i)=>`<div class="ped" style="min-height:${140-22*s.top.findIndex(x=>x[1]==n)}px"><h2>${s.top.findIndex(x=>x[1]==n)+1}.</h2><b>${E(name)}</b><br>${pts(n)} pont</div>`).join('')+'</div><p>'+(s.host?'<button onclick="ask(\'reset\')">Új játék</button>':'Várjuk a házigazdát…')+'</p>'
 if(s.bonus)v.innerHTML+='<button class="small" id="bonusButton" onclick="showBonus()">★ Közös ráadás • pont nélkül</button>'
 party()
 }
 }
 if($('answered'))$('answered').textContent=s.answered+' / '+s.top.length+' válasz érkezett'
 let limit=innerWidth<380||innerHeight<501?2:3
 let shown=s.top.slice(0,limit)
 let me=s.top.find(x=>x[0]==s.name)
 if(me&&!shown.includes(me))shown[limit-1]=me
 let chips=shown.map(([name,n])=>`<span class="chip ${name===s.name?'me':''}"><span>${E(name)}</span><b>${pts(n)} pont</b></span>`).join('')
 let strip=s.top.length?`<div class="strip" onclick="toggleBoard()">${chips}</div>`:''
 if($('scores').dataset.last!==strip){
 $('scores').dataset.last=strip;$('scores').innerHTML=strip
 }
 if($('foot').firstElementChild&&pid)$('foot').firstElementChild.textContent='Pontállás ('+s.top.length+')'
 $('all').innerHTML=s.top.map(([name,n,g])=>`<div class="line"><b>${s.top.findIndex(x=>x[1]==n)+1}.</b><span>${E(name)}${name===s.name?' (te)':''}</span>${reveal&&g?'<small>+'+pts(g)+'</small>':''}<strong>${pts(n)} pont</strong></div>`).join('')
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
 if(state.ans==null&&n!=last&&n<=5&&n>0)beep(900)
 last=n
}
setInterval(timer,60)
function join(){stopVoice();welcome();if(!muted)unlock();ask('join',{name:$('name').value})}
function start(again=false){stopVoice();welcome();if(!muted)unlock();let c=$('count');if(c.value&&c.reportValidity()){if(again){used=[];save('used','[]')}ask('start',{n:+c.value,used,again})}}
function vote(k){if(pending||state.ans!=null)return;pending=true;document.querySelectorAll('.opt')[k].classList.add('pick');if(!muted)unlock();ask('answer',{run:state.run,i:state.i,k})}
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
 }catch(e){pending=false;document.querySelectorAll('.opt').forEach(el=>el.classList.remove('pick'));$('net').textContent='Kapcsolódás újra…';console.error(e)}
 finally{clearTimeout(timeout);if(id==serial)busy=false}
}
ask();setInterval(()=>ask(),330)
</script></html>'''
if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
