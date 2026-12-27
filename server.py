import json, os, random, threading, time, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT, TIME, PAUSE = int(os.environ.get("PORT", 8000)), 20, 6

def pairs(s): return [tuple(x.strip().split(":")) for x in s.split(";") if x.strip()]

COUNTRIES = pairs("""Magyarország:Budapest;Ausztria:Bécs;Szlovákia:Pozsony;Szlovénia:Ljubljana;Horvátország:Zágráb;Szerbia:Belgrád;Románia:Bukarest;Ukrajna:Kijev;Csehország:Prága;Lengyelország:Varsó;Németország:Berlin;Franciaország:Párizs;Olaszország:Róma;Spanyolország:Madrid;Portugália:Lisszabon;Egyesült Királyság:London;Írország:Dublin;Izland:Reykjavík;Norvégia:Oslo;Svédország:Stockholm;Finnország:Helsinki;Dánia:Koppenhága;Észtország:Tallinn;Lettország:Riga;Litvánia:Vilnius;Fehéroroszország:Minszk;Moldova:Chișinău;Bulgária:Szófia;Görögország:Athén;Albánia:Tirana;Észak-Macedónia:Szkopje;Montenegró:Podgorica;Bosznia-Hercegovina:Szarajevó;Belgium:Brüsszel;Hollandia:Amszterdam;Luxemburg:Luxembourg;Svájc:Bern;Málta:Valletta;Ciprus:Nicosia;Oroszország:Moszkva;Törökország:Ankara;Grúzia:Tbiliszi;Örményország:Jereván;Azerbajdzsán:Baku;Irán:Teherán;Irak:Bagdad;Szíria:Damaszkusz;Libanon:Bejrút;Jordánia:Ammán;Szaúd-Arábia:Rijád;Katar:Doha;Omán:Maszkat;Jemen:Szanaa;Afganisztán:Kabul;Pakisztán:Iszlámábád;India:Újdelhi;Nepál:Katmandu;Banglades:Dakka;Thaiföld:Bangkok;Vietnám:Hanoi;Laosz:Vientián;Kambodzsa:Phnom Penh;Malajzia:Kuala Lumpur;Fülöp-szigetek:Manila;Kína:Peking;Mongólia:Ulánbátor;Japán:Tokió;Dél-Korea:Szöul;Észak-Korea:Phenjan;Üzbegisztán:Taskent;Kazahsztán:Asztana;Kirgizisztán:Biskek;Tádzsikisztán:Dusanbe;Türkmenisztán:Aşgabat;Egyiptom:Kairó;Líbia:Tripoli;Tunézia:Tunisz;Algéria:Algír;Marokkó:Rabat;Szudán:Kartúm;Etiópia:Addisz-Abeba;Kenya:Nairobi;Uganda:Kampala;Ruanda:Kigali;Ghána:Accra;Nigéria:Abuja;Szenegál:Dakar;Mali:Bamako;Niger:Niamey;Angola:Luanda;Zambia:Lusaka;Zimbabwe:Harare;Mozambik:Maputo;Namíbia:Windhoek;Botswana:Gaborone;Madagaszkár:Antananarivo;Kanada:Ottawa;Mexikó:Mexikóváros;Kuba:Havanna;Jamaica:Kingston;Guatemala:Guatemalaváros;Panama:Panamaváros;Costa Rica:San José;Nicaragua:Managua;Honduras:Tegucigalpa;Kolumbia:Bogotá;Venezuela:Caracas;Ecuador:Quito;Peru:Lima;Chile:Santiago;Argentína:Buenos Aires;Uruguay:Montevideo;Paraguay:Asunción;Brazília:Brazíliaváros;Ausztrália:Canberra;Új-Zéland:Wellington""")

# vegyjel:név, rendszám szerinti sorrendben
ELEMENTS = pairs("""H:hidrogén;He:hélium;Li:lítium;Be:berillium;B:bór;C:szén;N:nitrogén;O:oxigén;F:fluor;Ne:neon;Na:nátrium;Mg:magnézium;Al:alumínium;Si:szilícium;P:foszfor;S:kén;Cl:klór;Ar:argon;K:kálium;Ca:kalcium;Sc:szkandium;Ti:titán;V:vanádium;Cr:króm;Mn:mangán;Fe:vas;Co:kobalt;Ni:nikkel;Cu:réz;Zn:cink;Ga:gallium;Ge:germánium;As:arzén;Se:szelén;Br:bróm;Kr:kripton;Rb:rubídium;Sr:stroncium;Y:ittrium;Zr:cirkónium;Nb:nióbium;Mo:molibdén;Tc:technécium;Ru:ruténium;Rh:ródium;Pd:palládium;Ag:ezüst;Cd:kadmium;In:indium;Sn:ón;Sb:antimon;Te:tellúr;I:jód;Xe:xenon;Cs:cézium;Ba:bárium""")

WORKS = pairs("""Az ember tragédiája:Madách Imre;Bánk bán:Katona József;János vitéz:Petőfi Sándor;Toldi:Arany János;Egri csillagok:Gárdonyi Géza;A Pál utcai fiúk:Molnár Ferenc;Az arany ember:Jókai Mór;Szent Péter esernyője:Mikszáth Kálmán;Légy jó mindhalálig:Móricz Zsigmond;Édes Anna:Kosztolányi Dezső;Abigél:Szabó Magda;Tüskevár:Fekete István;Iskola a határon:Ottlik Géza;Sorstalanság:Kertész Imre;Csongor és Tünde:Vörösmarty Mihály;Utas és holdvilág:Szerb Antal;Tóték:Örkény István;Rómeó és Júlia:William Shakespeare;Háború és béke:Lev Tolsztoj;Bűn és bűnhődés:Fjodor Dosztojevszkij;Don Quijote:Miguel de Cervantes;Isteni színjáték:Dante Alighieri;Faust:Johann Wolfgang von Goethe;A nyomorultak:Victor Hugo;Büszkeség és balítélet:Jane Austen;Twist Olivér:Charles Dickens;Az öreg halász és a tenger:Ernest Hemingway;A kis herceg:Antoine de Saint-Exupéry;1984:George Orwell;Odüsszeia:Homérosz;Bovaryné:Gustave Flaubert;A per:Franz Kafka""")
MUSIC = pairs("""A varázsfuvola:Mozart;A négy évszak:Vivaldi;A hattyúk tava:Csajkovszkij;A kékszakállú herceg vára:Bartók Béla;Háry János:Kodály Zoltán;Hunyadi László:Erkel Ferenc;Aida:Verdi;Carmen:Bizet;Bolero:Ravel;Örömóda:Beethoven;Kék Duna keringő:Johann Strauss;Bohémélet:Puccini;A nibelung gyűrűje:Wagner;Csárdáskirálynő:Kálmán Imre;A víg özvegy:Lehár Ferenc""")
ART = pairs("""Mona Lisa:Leonardo da Vinci;Csillagos éj:Vincent van Gogh;Guernica:Pablo Picasso;A sikoly:Edvard Munch;Éjjeli őrjárat:Rembrandt;Leány gyöngy fülbevalóval:Johannes Vermeer;Vénusz születése:Botticelli;Az emlékezet állandósága:Salvador Dalí;Magányos cédrus:Csontváry Kosztka Tivadar;Majális:Szinyei Merse Pál;A csók:Gustav Klimt;A Szabadság vezeti a népet:Eugène Delacroix""")
YEARS = pairs("""a honfoglalás kezdete:895;az Aranybulla kiadása:1222;a muhi csata:1241;a nándorfehérvári diadal:1456;a mohácsi csata:1526;Buda török elfoglalása:1541;Eger ostroma:1552;Buda visszafoglalása:1686;a szatmári béke:1711;a pesti forradalom:1848;a kiegyezés:1867;Budapest egyesítése:1873;a trianoni békeszerződés:1920;a magyar forradalom a szovjetek ellen:1956;Magyarország EU-csatlakozása:2004;a Nyugatrómai Birodalom bukása:476;Nagy Károly császárrá koronázása:800;a hastingsi csata:1066;Konstantinápoly oszmán elfoglalása:1453;Amerika felfedezése Kolumbusz által:1492;Luther 95 tételének közzététele:1517;az amerikai Függetlenségi nyilatkozat:1776;a francia forradalom kitörése:1789;a waterlooi csata:1815;az első világháború kitörése:1914;a második világháború kitörése:1939;az első holdra szállás:1969;a berlini fal leomlása:1989""")

def build():
    bank = {}
    def add(cat, q, good, pool, bad=()):
        others = list({x for x in pool if x != good and x not in bad})
        opts = random.sample(others, 3) + [good]
        random.shuffle(opts)
        bank.setdefault(cat, []).append({"cat": cat, "q": q, "o": opts, "a": opts.index(good)})
    for c, cap in COUNTRIES:
        add("Földrajz", f"Mi {c} fővárosa?", cap, [y for _, y in COUNTRIES])
        add("Földrajz", f"Melyik ország fővárosa {cap}?", c, [x for x, _ in COUNTRIES])
    syms, names = zip(*ELEMENTS)
    for n, (s, name) in enumerate(ELEMENTS, 1):
        add("Kémia", f"Melyik elem vegyjele: {s}?", name, names)
        add("Kémia", f"Mi a vegyjele ennek az elemnek: {name}?", s, syms)
        add("Kémia", f"Melyik elem rendszáma {n}?", name, names)
    for cat, data, q1, q2 in [("Irodalom", WORKS, "Ki írta: {}?", "Melyiket írta {}?"),
                              ("Zene", MUSIC, "Ki a zeneszerzője: {}?", "Melyiket szerezte {}?"),
                              ("Művészet", ART, "Ki festette: {}?", "Melyiket festette {}?")]:
        for work, who in data:
            add(cat, q1.format(work), who, [w for _, w in data])
            add(cat, q2.format(who), work, [w for w, _ in data], [w for w, a in data if a == who])
    for ev, y in YEARS:
        add("Történelem", f"Melyik évben történt {ev}?", y, [z for _, z in YEARS])
        others = [e for e, z in YEARS if z != y]
        add("Történelem", f"Melyik esemény kötődik ehhez az évhez: {y}?", ev, others)
    for _ in range(300):
        a, b, c = random.randint(3, 19), random.randint(3, 19), random.randint(2, 50)
        r = a * b + c
        add("Matek", f"Mennyi {a} × {b} + {c}?", str(r), [str(r + d) for d in (-10, -2, -1, 1, 2, 10)])
    def roman(n):
        out = ""
        for v, s in zip((100, 90, 50, 40, 10, 9, 5, 4, 1), "C XC L XL X IX V IV I".split()):
            while n >= v: out, n = out + s, n - v
        return out
    for n in random.sample(range(4, 400), 200):
        add("Római számok", f"Melyik szám ez: {roman(n)}?", str(n), [str(n + d) for d in (-10, -2, -1, 1, 2, 10)])
    return bank

BANK = build()

def pick(n):
    """Témakörönként körbe haladva választ, így a játék vegyes."""
    pools = [random.sample(v, len(v)) for v in BANK.values()]
    random.shuffle(pools)
    out, seen, i = [], set(), 0
    while len(out) < n and any(pools):
        p = pools[i % len(pools)]; i += 1
        if p:
            q = p.pop()
            if q["q"] not in seen: seen.add(q["q"]); out.append(q)
    return out

lock = threading.Lock()
G = {"phase": "lobby", "players": {}, "qs": [], "i": 0, "t": 0}

def tick():
    now, P = time.time(), G["players"].values()
    if G["phase"] == "q" and (now - G["t"] >= TIME or (P and all(p["ans"] is not None for p in P))):
        good = G["qs"][G["i"]]["a"]
        for p in P:
            p["gain"] = 500 + int(500 * max(0, TIME - p["at"]) / TIME) if p["ans"] == good else 0
            p["score"] += p["gain"]
        G.update(phase="reveal", t=now)
    elif G["phase"] == "reveal" and now - G["t"] >= PAUSE:
        if G["i"] + 1 >= len(G["qs"]): G["phase"] = "end"
        else: next_q(G["i"] + 1)

def next_q(i):
    for p in G["players"].values(): p.update(ans=None, at=0, gain=0)
    G.update(phase="q", i=i, t=time.time())

def state(pid):
    s = {"phase": G["phase"], "total": len(G["qs"]), "i": G["i"],
         "top": sorted(([p["name"], p["score"]] for p in G["players"].values()), key=lambda x: -x[1])}
    if G["phase"] in ("q", "reveal"):
        q = G["qs"][G["i"]]
        s.update(cat=q["cat"], q=q["q"], o=q["o"], left=max(0, int(TIME - (time.time() - G["t"]) + .99)),
                 answered=sum(p["ans"] is not None for p in G["players"].values()))
        if G["phase"] == "reveal": s["a"] = q["a"]
    p = G["players"].get(pid)
    if p: s["me"] = {"ans": p["ans"], "gain": p["gain"], "score": p["score"], "name": p["name"]}
    return s

PAGE = '<!doctype html><html lang="hu"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kvíz</title>\n<style>\nbody{margin:0;background:#1d2b53;color:#fff;font:20px/1.4 "Trebuchet MS",sans-serif;text-align:center}\nmain{max-width:900px;margin:auto;padding:16px}h1{font-size:1.5em}\nbutton,input,select{font:inherit;padding:14px;border:0;border-radius:8px;margin:6px 0}\n.o{display:block;width:100%;color:#111;background:#ffd23f;min-height:64px}\n.o:nth-of-type(2){background:#5ee0c1}.o:nth-of-type(3){background:#ff9bb0}.o:nth-of-type(4){background:#a9c8ff}\n.dim{opacity:.3}.sel{outline:5px solid #fff}.time{font-size:3em;font-weight:bold}\n#qr svg{width:min(70vw,340px);height:auto;background:#fff;border-radius:12px}\nbody{min-height:100vh;background:radial-gradient(circle at 50% 0,#4b2a8a,#140b33 70%) fixed}\n.logo{font:900 clamp(2.6em,12vw,5em)/1 Impact,"Arial Black",sans-serif;color:#ffd23f;text-shadow:0 5px 0 #d6336c,0 0 30px #ff9bb0;margin:16px 0;transform:rotate(-3deg)}\n.lamps{height:14px;background:radial-gradient(circle,#fff6b0 5px,transparent 6px) 0 0/28px 14px;animation:l 1s steps(2) infinite}\n@keyframes l{to{background-position:28px 0}}\nmain button:not(.o){background:#d6336c;color:#fff;font-weight:bold;box-shadow:0 5px 0 #8a1c46;cursor:pointer}\n.win{font-size:clamp(2.5em,11vw,5em);font-weight:900;text-transform:uppercase;color:#ffd23f;text-shadow:0 0 25px #ff9bb0;overflow-wrap:anywhere;margin:10px 0}\ncanvas{position:fixed;inset:0;width:100%;height:100%;pointer-events:none}\n@media(prefers-reduced-motion:reduce){.lamps{animation:none}}\n</style><canvas id="fx"></canvas><main id="m">Betöltés…</main><script>\nlet HOST=false,m=document.getElementById(\'m\');\nlet pid=\'\';try{pid=localStorage.pid||\'\'}catch(e){}\nlet last=\'\';\nconst esc=s=>String(s).replace(/[&<>"]/g,c=>\'&#\'+c.charCodeAt(0)+\';\');\nconst api=async u=>(await fetch(u)).json();\nasync function join(){sound();const n=document.getElementById(\'n\').value.trim();if(!n)return;\n pid=(await api(\'/join?name=\'+encodeURIComponent(n))).pid;try{localStorage.pid=pid}catch(e){}last=\'\'}\nlet ac;\nfunction sound(){try{ac=ac||new AudioContext();ac.resume()}catch(e){}}\nfunction noise(at,len,vol,freq,type){const b=ac.createBuffer(1,ac.sampleRate*len,ac.sampleRate),d=b.getChannelData(0);\n for(let i=0;i<d.length;i++)d[i]=(Math.random()*2-1)*Math.pow(1-i/d.length,3);\n const n=ac.createBufferSource(),f=ac.createBiquadFilter(),g=ac.createGain();n.buffer=b;f.type=type;f.frequency.value=freq;g.gain.value=vol;\n n.connect(f).connect(g).connect(ac.destination);n.start(ac.currentTime+at)}\nfunction applause(){if(!ac)return;[523,659,784,1047].forEach((h,i)=>{const o=ac.createOscillator(),g=ac.createGain(),t=ac.currentTime+i*.15;\n  o.type=\'triangle\';o.frequency.value=h;g.gain.setValueAtTime(.25,t);g.gain.exponentialRampToValueAtTime(.001,t+.6);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+.6)});\n for(let i=0;i<700;i++)noise(.6+Math.random()*6,.05,.08+Math.random()*.15,900+Math.random()*2000,\'bandpass\')}\nfunction party(){const c=document.getElementById(\'fx\'),x=c.getContext(\'2d\');c.width=innerWidth;c.height=innerHeight;applause();\n let p=[],f=0;(function draw(){x.clearRect(0,0,c.width,c.height);\n  if(last.startsWith(\'end\')&&f<600){if(f%35==0){const X=Math.random()*c.width,Y=Math.random()*c.height*.6,h=Math.random()*360;\n    for(let i=0;i<70;i++){const a=Math.random()*7,v=Math.random()*5;p.push({x:X,y:Y,u:Math.cos(a)*v,v:Math.sin(a)*v,l:70,h})}\n    if(ac){noise(0,1,.7,500,\'lowpass\');noise(.1,.8,.2,3000,\'highpass\')}}}\n  p=p.filter(q=>q.l-->0);for(const q of p){q.x+=q.u;q.y+=q.v;q.v+=.05;x.fillStyle=`hsla(${q.h},100%,65%,${q.l/70})`;x.fillRect(q.x,q.y,4,4)}\n  if(++f<600||p.length)requestAnimationFrame(draw)})()}\nfunction start(){sound();api(\'/start?pid=\'+pid+\'&n=\'+document.getElementById(\'cnt\').value)}\nfunction answer(k){api(\'/answer?pid=\'+pid+\'&k=\'+k)}\nconst board=s=>s.top.map((p,i)=>`<div>${i+1}. ${esc(p[0])}: ${p[1]} pont</div>`).join(\'\');\nfunction view(s){\n if(s.phase==\'lobby\'){\n  const h=HOST?`<p>Kérdések száma: <select id="cnt">${[5,10,15,20,30,50,100].map(n=>`<option ${n==10?\'selected\':\'\'}>${n}</option>`).join(\'\')}</select> <button onclick="start()">Játék indítása</button></p>`:\'\';\n  return `<div class="lamps"></div><div class="logo">KVÍZPARTI</div><div class="lamps"></div>`+(s.me?`<h1>Bent vagy, ${esc(s.me.name)}!</h1>`:\'<input id="n" maxlength="16" placeholder="A neved"> <button onclick="join()">Csatlakozom</button>\')+h+\'<div id="pl"></div>\'}\n if(!s.me)return \'<h1>A játék már fut.</h1><p>A következő körben csatlakozhatsz.</p>\';\n if(s.phase==\'end\')return `<h1>🏆 A győztes 🏆</h1><div class="win">${s.top.filter(p=>p[1]==s.top[0][1]).map(p=>esc(p[0])).join(\' és \')}</div>${board(s)}`+(HOST?\'<p><button onclick="api(\\\'/reset?pid=\\\'+pid)">Új játék</button></p>\':\'\');\n const rev=s.phase==\'reveal\';\n return `<p>${s.i+1}/${s.total}, ${s.cat}</p><h1>${esc(s.q)}</h1><div class="time" id="tm"></div>`+\n  s.o.map((o,k)=>`<button class="o ${rev&&k!=s.a?\'dim\':\'\'} ${s.me&&s.me.ans===k?\'sel\':\'\'}" ${rev||s.me.ans!==null?\'disabled\':\'\'} onclick="answer(${k})">${esc(o)}</button>`).join(\'\')+\n  (rev?(`<h1>${s.me.gain?\'Helyes! +\'+s.me.gain:\'Most nem talált.\'}</h1><p>Összesen: ${s.me.score}</p>`+(HOST?board(s):\'\')):\'\')}\nasync function loop(){\n try{const s=await api(\'/state?pid=\'+pid);\n  HOST=s.host;const key=[HOST,s.phase,s.i,s.me?s.me.name+s.me.ans:\'\'].join();\n  if(key!=last){const was=last;m.innerHTML=view(s);last=key;if(s.phase==\'end\'&&!was.startsWith(\'end\'))party()}\n  const t=document.getElementById(\'tm\'),pl=document.getElementById(\'pl\');\n  if(t)t.textContent=s.phase==\'q\'?s.left:\'\';\n  if(pl)pl.textContent=\'Játékosok (\'+s.top.length+\'): \'+s.top.map(p=>p[0]).join(\', \');\n }catch(e){last=\'\';m.textContent=\'Nincs kapcsolat a géppel…\'}\n setTimeout(loop,500)}\nloop();\n</script></html>'

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, kind="application/json"):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)
    def do_HEAD(self): self.send("", "text/html")
    def do_GET(self):
        u = urlparse(self.path)
        a = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/play"): return self.send(PAGE, "text/html")
        with lock:
            P, now, pid = G["players"], time.time(), a.get("pid")
            if pid in P: P[pid]["seen"] = now
            # aki 60 másodperce nem jelentkezik, kiesik (a házigazda szerepe továbbszáll)
            for k in [k for k, p in P.items() if now - p["seen"] > 60]: del P[k]
            if not P: G.update(phase="lobby", qs=[], i=0)
            tick()
            host = next(iter(P), None)
            if u.path == "/join" and G["phase"] == "lobby":
                pid = uuid.uuid4().hex
                P[pid] = {"name": a.get("name", "")[:16] or "Játékos", "score": 0, "ans": None, "at": 0, "gain": 0, "seen": now}
                return self.send(json.dumps({"pid": pid}))
            p = P.get(pid)
            if u.path == "/start" and p and pid == host and G["phase"] == "lobby":
                G["qs"] = pick(min(100, max(1, int(a.get("n", 10))))); next_q(0)
            elif u.path == "/answer" and p and G["phase"] == "q" and p["ans"] is None and a.get("k") in ("0", "1", "2", "3"):
                p.update(ans=int(a["k"]), at=now - G["t"])
            elif u.path == "/reset" and p and pid == host:
                G.update(phase="lobby", qs=[], i=0)
                for x in P.values(): x.update(score=0, ans=None)
            s = state(pid)
            s["host"] = bool(p) and pid == host
            self.send(json.dumps(s))

if __name__ == "__main__":
    print("Fut a(z)", PORT, "porton")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
