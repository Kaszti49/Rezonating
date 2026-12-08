# Stacker v2: automata alkatrésztár, műszaki leírás

**Állapot:** 2. változat, Blender-modell és ellenőrzések kész (2026-12-08). Ez koncepciómodell: **semmi nincs megrendelve**, a linkek és árak a 2026-12-08-i kutatásból származnak (`BOM-research.md`).
**Mi ez:** egy zárt, kb. 2 × 0,9 × 2 m-es szekrény, amelyben egy robot 384 átlátszó elejű fiókot hoz ki egyetlen ablakhoz, majd visszateszi őket. A Kardex-féle automata raktárak ötletéből indul, de műhely-méretű, kapható alkatrészekből.

A dokumentum három részből áll:
1. **Hogyan működik** (3. fejezet): mi mozgat mit, és egy teljes ciklus lépésről lépésre.
2. **Rajzok** (4. fejezet): kék tervrajz-stílusú nézetek, a mozgó csoportok színkódolva.
3. **Alkatrészlista** (5. fejezet): minden alkatrész pontos névvel, darabszámmal és linkkel, ahol van.

A 8. fejezet sorolja fel azokat a számokat és állításokat, amelyeket rendelés előtt ellenőrizni kell.

---

## 1. Röviden

- **Szekrény:** 2000 (hossz, X) × 900 (szélesség, Y) × 2000 (magasság, Z) mm, 40-es, 8-as hornyú alumínium profilvázon.
- **Tárolás:** két egymással szemben álló fal, falanként 12 oszlop × 16 sor = 192 fiók, összesen **384 fiók**. A fiókok hajlított alumínium polcléceken ülnek.
- **Kiadás:** egyetlen ablak a +X végfalon, a küszöb 970 mm magasan. A fiók itt a külső panellel egy síkban jelenik meg, a fogólemeze 14 mm-rel kiáll.
- **A gép négy mozgása:**
  - **X:** egy függőleges oszlop fut végig a szekrényen.
  - **Z:** az oszlopon egy kocsi fel-le mozog.
  - **θ (forgás):** a kocsin egy forgókoszorún ül a fej, ±90°-ot fordul.
  - **Y (benyúlás):** a fejen egy kétfokozatú teleszkópos ujj nyúl be a fiók alá.
- **Fogás:** az ujjon három kis billenő csap van. Ezek a fiók elején lévő fogólemez mögötti résbe akadnak, és "kézről kézre" húzzák át a fiókot a fejre.
- **Egy teljes ciklus** (fiók ki az ablakhoz, majd vissza): **38,8 s** a modellben, ebből 18,6 s, amíg a fiók megjelenik az ablakban.

## 2. Fő méretek és ellenőrzött számok

A számok a `build/layout.json` fájlból és a `python layout.py` kimenetéből valók.

| Adat | Érték |
| --- | --- |
| Külső méret | 2000 × 900 × 2000 mm |
| Fiókok | 2 fal × 12 oszlop × 16 sor = 384 |
| Fiók a modellben (mélység × szélesség × magasság) | 200 × 128 × 72 mm, elöl 60 mm széles, 4 mm vastag fogólemez 10 mm-es réssel |
| Oszloposztás / sorosztás | 135 mm / 90 mm |
| Polcok magassága | 340 … 1690 mm (16 sor) |
| Folyosó (fiókelőtől fiókelőig) | 356 mm |
| Fej forgási köre fiókkal | sugár 139,6 mm; mindkét oldalon **38,4 mm** hézag a fiókoktól (követelmény ≥ 20 mm) |
| X út (oszlop) | −877 … +612,7 mm (a fej középpontja −687,4 … +802,4 mm) |
| Z út (fej teteje) | 338 … 1692 mm |
| θ tartomány | −90° … +90° |
| Ujj lökete | −58 … +77 mm a falnál; ennyi fér el a szemközti fal előtt |
| Ablak | küszöb 970 mm, nyílás 158 × 102 mm, a +X végen |
| Ellensúly | 3,5 kg acéllemez, 15 × 190 mm |
| Z nyomaték | 96 N, 0,91 Nm a motoron 500 1/min-nél, biztonsági tényező **1,42** (feltételezett 1,3 Nm-es motorgörbével, lásd 8. fejezet) |
| Polcléc lehajlása 3 tele fiókkal | 0,26 mm (követelmény ≤ 0,5 mm) |

**Modellellenőrzések (mind PASS):**
- **Rögzítés:** 1958/1958 alkatrész van egy megnevezett tartóhoz csavarozva, a tűrésen belül. Nincs a levegőben lógó alkatrész.
- **Átfedés:** 0 egymásba lógó alkatrészpár.
- **Ütközés:** a teljes ciklus minden 2. képkockáján egyetlen ütköző pár sem volt.
- **Fizika (Bullet):** a fiók a teljes ciklus alatt legfeljebb 1,45 mm-re tér el a tervezett pályától (határ: 5 mm). Ebből 1,3 mm a csap valódi játéka a 10 mm-es résben.

---

## 3. Hogyan működik

### 3.1 Koordináták és mozgó csoportok

- **X:** a szekrény hossza, az ablak a +X végen van.
- **Y:** a két fal iránya; −Y a bal (átlátszó előlapos) oldal, +Y a jobb oldal, ennek a tetején van az elektronika.
- **Z:** függőleges.

A gép egymásra épülő mozgó csoportokból áll. Mindegyik a következőt viszi:

```
Váz (áll)
└─ X: oszlop ─────────── két szíj húzza, alul és felül egy-egy HGR15 sínen fut
   ├─ ellensúly ──────── kötélen lóg, a kocsival ellentétesen mozog
   └─ Z: kocsi ───────── fogasszíj húzza, két HGR15 sínen fut az oszlopon
      └─ θ: fej ──────── a forgókoszorú külső, fogazott gyűrűjén forog
         └─ Y1: 1. fokozat ── fogasléc hajtja
            └─ Y2: ujj ────── duplázó szíj viszi, kétszer olyan gyorsan
               └─ 3 billenő csap (N20 hajtóművel)
```

A rajzokon minden csoportnak saját színe van (4. fejezet): X türkiz, Z sárga, θ korall, Y1 lila, Y2 világoslila, csapok piros, ellensúly narancs, ablakredőny zöld, a mozgatott fiók világoskék.

![A gép mozgó részei](img/D_gep_izometria.png)

### 3.2 X tengely: az oszlop vízszintes mozgása

**Elv:** egy motor, egy közös tengely, két szíj. Így az oszlop teteje és alja mindig együtt mozog, nem tud "megcsavarodni".

```mermaid
flowchart LR
  M["X motor<br/>NEMA23 zárt hurkú, 3 Nm"] --> MB["HTD5M szíj<br/>20 fog : 20 fog"]
  MB --> SH["Közös tengely Ø20<br/>2 db UCP204 csapágyházban"]
  SH --> PB["Alsó S5M tárcsa 20 fog"]
  SH --> PT["Felső S5M tárcsa 20 fog"]
  PB --> BB["Alsó S5M 15 mm szíj"] --> COL["Oszlop<br/>talplemez és fedőlemez"]
  PT --> BT["Felső S5M 15 mm szíj"] --> COL
```

- A motor és a tengely a −X végen áll, a vázon, tehát **nem mozog** az oszloppal.
- A Ø20-as tengely kb. 1,9 m hosszú, függőleges, és két UCP204 csapágyházban forog.
- A tengely alsó és felső végén egy-egy S5M 20 fogú tárcsa ül. A szíjak a +X végen egy-egy feszítőgörgőn fordulnak vissza.
- Az oszlop talplemezét és fedőlemezét egy-egy szíjrögzítő fogja a szíjhoz.
- **Áttétel:** 20 fog × 5 mm = **100 mm elmozdulás motorfordulatonként**.
- Az oszlop alul és felül két-két HGH15CA kocsival fut a 4080-as profilokra csavart HGR15 síneken.
- **Ebben a ciklusban** a leghosszabb X-út 947 mm (a fiókoszloptól az ablakig), 3,2 s alatt. A csúcssebesség kb. 0,55 m/s (kb. 333 1/min a motoron), a csúcsgyorsulás kb. 0,53 m/s².

![X hajtás](img/G_x_hajtas.png)

### 3.3 Z tengely: a kocsi függőleges mozgása, ellensúllyal és fékkel

- A Z motor (NEMA23, zárt hurkú, **beépített elektromágneses fékkel**) az oszlop talplemezén ül, tehát az oszloppal együtt X-ben mozog.
- Egy HTD3M 9 mm-es fogasszíjat hajt az oszlop +X oldalán:
  - alul a motor 20 fogú tárcsája, felül egy 20 fogú feszítőgörgő;
  - a kocsi hídlemeze a szíjrögzítővel a szíjhoz van fogva.
- **Áttétel:** 20 fog × 3 mm = **60 mm motorfordulatonként**, közvetlen hajtás.
- **Ellensúly:**
  - 3,5 kg, 15 mm vastag acéllemez, az oszlop −X oldalán UHMW csúszópapucsokon fut;
  - két Ø3 mm-es acélsodrony köti a kocsi tetején lévő M6-os szemescsavarokhoz;
  - a sodronyok az oszlop tetején két Ø71 mm-es kötélcsigán fordulnak át.
  - Amikor a kocsi felmegy, az ellensúly lemegy, ezért a motornak nagyjából csak a különbséget kell emelnie.
- **Áramszünetkor** a fék áram nélkül zár (rugóval fékező típus), és megtartja a kocsit. Az ellensúly közben kisebbre veszi a terhelést.

![Ellensúly és kötélcsigák](img/H_ellensuly.png)

### 3.4 θ: a fej forgása

- A forgókoszorú (011.10.150, belső Ø100, külső Ø214, 30 mm magas, **külső fogazat m2, 105 fog**):
  - belső gyűrűje a kocsi fejtartójára van csavarozva;
  - a külső, fogazott gyűrűjére a fej alaplapja ül.
- A θ motor (NEMA17, zárt hurkú) a kocsin áll. A 14 fogú, m2-es kiskereke a koszorú fogazatába kapaszkodik.
- **Áttétel:** 105 / 14 = **7,5 : 1**. 90° fordulat a fejen 675° (1,875 fordulat) a motoron.
- A fej ±90°-ot fordul. A fiók a falnál a fal felé néz (0°), az ablaknál az ablak felé (+90° vagy −90°, attól függően, melyik falról jött).

### 3.5 Y: a kétfokozatú teleszkópos ujj

A gond: a folyosó szűk (356 mm), a fiók mégis 200 mm mély. Egy egyszerű lineáris egység hosszabb a löketénél, és nem férne el. Ezért a fej két fokozatból áll, és a második fokozat kétszer olyan gyorsan megy, mint az első:

```mermaid
flowchart LR
  YM["Y motor<br/>NEMA17 lapos, 20 mm"] --> YP["Kiskerék m1, 15 fog"] --> RK["Fogasléc m1<br/>az 1. fokozaton"]
  RK --> S1["1. fokozat: s/2"]
  S1 --> DB["GT2 duplázó szíj<br/>2 db F623 görgőn"]
  DB --> S2["2. fokozat, ujj: s"]
```

- **1. fokozat:** egy alumínium rúd egy MGN12H kocsin, alatta m1-es fogasléc. A fej alaplapján álló lapos motor 15 fogú kiskereke tolja.
- **2. fokozat (ujj):** 8 mm-es alumíniumlemez egy második MGN12H kocsin.
- **Duplázó szíj:** a GT2 szíj egyik vége a fejhez, a másik az ujjhoz van rögzítve, és az 1. fokozat két végén lévő F623 csapágyakon fordul át.
  - Ha az 1. fokozat a fejhez képest *s/2*-t mozdul, az ujj a fejhez képest *s*-t.
  - Ugyanezt az elvet használják a targoncák és az emelővillás raktárgépek teleszkópos villái.
- **Az ujj sosem emeli a fiókot.** A fiók a polcléc szélén, majd a fej hajlított vezetőélein csúszik. Az ujj 2 mm-rel a fiók alatt fut.

![A fej fiók nélkül: Y fokozatok és csapok](img/F_fej_fiok_nelkul.png)

### 3.6 A három csap: "kézről kézre" húzás

**Miért három csap?**
- A fiókot összesen kb. 290 mm-rel kell elmozdítani: a falból a fej közepére.
- Az ujj lökete viszont csak −58 … +77 mm, mert a szemközti fal útban van.
- Két csappal 175 mm-es löket kellene, és az ujj nekimenne a szemközti falnak.
- **Három csappal** (az ujjon −109, 0 és +109 mm-nél) a gép úgy húzza a fiókot, mint aki kézről kézre húz egy kötelet.

**A csapok:**
- Mindegyik egy 4 × 5 × 18 mm-es acél billenőlap egy tengelyen, egy N20-as mikro hajtóművel.
- Lehajtva a lap az ujj zsebében fekszik, így az ujj szabadon becsúszhat a fiók alá.
- Felhajtva a lap a fiók fogólemeze mögötti 10 mm-es résbe áll.

**A fiók behúzása (a +Y falnál, löketértékek mm-ben):**

| # | Mi történik | Ujj lökete | Fogó csap |
| --- | --- | --- | --- |
| 1 | Az ujj benyúl a fiók alá a falnál | 0 → +77 | – |
| 2 | A +109-es csap felbillen a résbe, és fog | +77 | P (+109) |
| 3 | Húzás: a fiók 135 mm-t jön a fej felé | +77 → −58 | P |
| 4 | P elenged, az ujj visszacsúszik a fiók alatt, a középső csap felbillen | −58 → +51 | C (0) |
| 5 | Húzás még 109 mm | +51 → −58 | C |
| 6 | C elenged, az ujj visszacsúszik, a −109-es csap felbillen | −58 → +51 | M (−109) |
| 7 | A fiók a fej közepére áll | +51 → +3 | M |

A visszatételnél ugyanez fordított sorrendben történik: M → C → P tolja vissza a fiókot a polcra.

![A fej fiókkal](img/E_fej_fiokkal.png)

### 3.7 Az ablak

- **Redőny:** 3 mm-es ACM lemez (168 × 130 mm), két 3D-nyomtatott PETG vezetőben csúszik.
- **Mozgatás:** egy NEMA11-es motor T6×1-es trapézorsóval emeli 125 mm-rel. Az anya a redőnyhöz van fogva.
- **Küszöb:** 6 mm-es lemez süllyesztett csavarokkal, hogy a fiók átcsússzon rajta. Az alsó ablakkeret-profil 11 mm-rel lejjebb került, hogy az Y fokozat elférjen fölötte.
- **Kiadás:**
  - a fej 90°-ot fordul, a redőny felmegy;
  - az ujj 94,6 mm-rel kitolja a fiókot, amíg az eleje a külső panellel egy síkba nem kerül;
  - a fogólemez 14 mm-rel kiáll, ezzel lehet kihúzni a fiókot.
- **Figyelem, nyitott kérdés:** a T6×1-es orsó fordulatonként csak 1 mm-t emel. A 125 mm 125 fordulat, ami 600 1/min-nél kb. 12,5 s. Az animációban ez 0,9 s, ami ezzel az orsóval nem valós. Lásd 7. fejezet.

### 3.8 Egy teljes ciklus lépésről lépésre

Időzítés az `anim.py` szerint, a +Y fal 5. oszlop / 12. sor fiókjával (`R_C05_R12`). Minden mozgás simított (smootherstep) profillal indul és áll meg: a sebesség és a gyorsulás is nulláról indul és nullára fut ki.

| Lépés | Idő (s) | Mi mozog |
| --- | --- | --- |
| 1. Odaállás a fiókhoz | 0,6 + 2,6 | X és Z egyszerre: a fej vezetőéle egy szintbe kerül a polcléccel |
| 2. Benyúlás és fogás | 1,3 | Y ki a falig, P csap fel |
| 3. Behúzás három fogással | 7,4 | Y oda-vissza, P → C → M csapcsere (3.6) |
| 4. Középre állítás | 0,8 | Y |
| 5. Út az ablakhoz | 3,2 | X, Z és θ (90°) egyszerre |
| 6. Ablak nyit, fiók ki | 2,7 | redőny fel (0,9 s), Y kitol (1,8 s) |
| **A fiók az ablakban** | **18,6 s-nál** | a modell 1,6 s-ig tartja; valós gépnél addig, amíg a kezelő végez |
| 7. Fiók vissza, ablak zár | 2,7 | Y vissza, redőny le |
| 8. Vissza a falhoz | 3,2 | X, Z, θ vissza 0°-ra |
| 9. Visszatolás három fogással | 8,2 | M → C → P, a fiók a hátsó ütközőig megy |
| 10. Ujj be, alaphelyzet | 4,5 | P csap le, Y 0-ra, X és Z vissza a kiinduló helyre, 0,6 s várakozás |
| **Összesen** | **38,8 s** | 1165 képkocka 30 fps-sel |

### 3.9 Biztonság és áramkimaradás

- **Vészleállító** (IDEC XW1E, Ø40 gomba) a szekrényen. Egy biztonsági relé bontja a 48 V-os motortápot egy mágneskapcsolón keresztül.
- **A Z fék áram nélkül zár**, így áramszünetkor vagy vészleállításkor a kocsi nem esik le.
- **Kezelővédelem az ablaknál:** 14 mm felbontású, 4-es típusú fényfüggönyt javasol a kutatás. **Ez még nincs kiválasztva**, és a modellben sincs benne.
- **A fiók számolható:** minden fióknak saját fix helye van (oszlop × sor), a hátsó ütköző és a polcléc szabja meg. A kutatás egy átlátszó tárgyakra való fényérzékelőt (Omron E3Z-B61) javasol, hogy a gép lássa, van-e fiók a fejen.

---

## 4. Rajzok

A tervrajzok a `scripts/blueprint.py` (Blender, ortografikus kamera, Freestyle vonalak) és a `scripts/annotate.py` (feliratok) eredményei:
- **A, B, C:** ortografikus, méretarányos nézetek;
- **D–H:** axonometrikus részletek, méretezés nélkül.

A fotórealisztikus képek és a videó a `renders/final/` mappában vannak (lásd lent).

### A · Felülnézet
![Felülnézet](img/A_felulnezet.png)

### B · Oldalnézet
![Oldalnézet](img/B_oldalnezet.png)

### C · Végnézet
![Végnézet](img/C_vegnezet.png)

### D · A gép mozgó részei
![Gép](img/D_gep_izometria.png)

### E · A fej fiókkal
![Fej fiókkal](img/E_fej_fiokkal.png)

### F · A fej fiók nélkül
![Fej fiók nélkül](img/F_fej_fiok_nelkul.png)

### G · X hajtás
![X hajtás](img/G_x_hajtas.png)

### H · Ellensúly
![Ellensúly](img/H_ellensuly.png)

### Fotórealisztikus képek és videó

| Fájl | Mit mutat |
| --- | --- |
| `../renders/final/01_overview.png` | A teljes szekrény |
| `../renders/final/02_grab_at_wall.png` | Fogás a falnál |
| `../renders/final/03_turning.png` | A fej fordul a fiókkal |
| `../renders/final/04_presented_outside.png` | A fiók az ablakban, kívülről |
| `../renders/final/05_head_detail.png` | A fej közelről |
| `../renders/final/stacker_cycle.mp4` | A teljes 39 s-os ciklus |

---

## 5. Alkatrészlista

**Jelölések:**
- **[C]:** a termékoldalon vagy az adatlapon ellenőrizve;
- **[E]:** becslés;
- **[?]:** rendelés előtt ellenőrizni kell.

A darabszámok a modellből vannak megszámolva (`stacker.blend`). A "Modellnév" oszlop a Blender-objektum neve, így minden sor visszakereshető a modellben. Ahol a modell eltér a korábbi kutatástól, azt a Megjegyzés oszlop jelzi.

### 5.1 Váz (40-es, 8-as horony, európai szabvány)

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Oszlopprofil 4040, 1870 mm | Misumi China gazdaságos európai 40-es, 8-as horony: **LCF8-4040-1870** [C, család] | 17 (14 falbak + 2 ablakbak + 1 X-hajtás bak) | https://www.misumi.com.cn/vona2/detail/110310152909/ | Alternatíva: Nanjing Hengfeng HF-8-4040B, https://www.hf-alu.com/product/156.html |
| Hosszanti keretprofil 4040, 1994 mm | LCF8-4040-1994 | 4 (alsó 2, felső 2) | mint fent | |
| Kereszt keretprofil 4040, 814 mm | LCF8-4040-814 | 14 (alsó 7, felső 7) | mint fent | |
| Ablakkeret 4040, 158 mm | LCF8-4040-158 | 3 | mint fent | |
| X sínhordozó 4080, 1994 mm | **LCF8-4080-1994** | 2 | Misumi China (a kutatás szerint ¥54,04/m [C]) | Ezekre kerülnek a HGR15 X sínek |
| Oszlop 40160, 1714 mm | **LCF8-40160-1714** [C, a méret létezik a családban] | 1 | Misumi China | Ár nem ismert [?] |
| Sarokelem 4040-hez | Misumi China gazdaságos európai 8-as horony sarokelem | 54 | Misumi China konfigurátor, a profilok mellett | A modellben `Bracket_4040_HBLFSN8`. Ez a Misumi Japan "8 series" kódja, aminek 10 mm a hornya, **nem jó**: a konfigurátorban kell kiválasztani a 8 mm-es horonyhoz illőt [?] |
| Végzáró sapka | Misumi China végzáró 4040 | ~40 [E] | https://www.misumi.com.cn/vona2/detail/110310156689/ | A modellben nincs külön |
| T-anya, M5/M6 | 8-as horonyhoz való, becsúsztatható T-anya | ~400 [E] | Misumi China / AliExpress "4040 slot 8" | A modellben csak a jellemző csavarok vannak |
| Szintező láb | M12 szintezőláb (modell: `Foot_M12_ADPSN`) | 6 | Misumi szintezőlábak: https://my.misumi-ec.com/vona2/detail/110310654659/ | **Eltérés:** a kutatás M8-as lábat javasolt közvetlenül a profil Ø6,8-as magfuratába. Az M12-höz talplemez kell [?] |

### 5.2 Tárolás: fiókok és falak

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Fiók | **F3 fiókos alkatrésztároló** ("抽屉式零件盒 F3"), átlátszó fiók, 205 × 135 × 78 mm (Haisdike / LJH) | 384 | https://haori.tw/product/296-%E6%8A%BD%E5%B1%9C%E6%94%B6%E7%B4%8D%E7%9B%92F3 · https://www.jd.com/chanpin/1446468.html | NT$107/db [C]. A modell csak a fiókot használja, 200 × 128 × 72 mm-re közelítve. **Két mintát kell venni és lemérni** [?] |
| Fogólemez a fiók elejére | Saját, 3D-nyomtatott: 60 × 16 mm, 4 mm vastag, 10 mm-es réssel | 384 | – | Ebbe a résbe akadnak a csapok |
| Alternatív fiók | Sakae Z-1NTM, 200 × 126 × 90 mm | – | https://www.askul.co.jp/p/E651087/ | Kb. 8-szor drágább |
| Polcléc | Saját hajlított 1,5 mm-es alumínium (5052), 402 mm hosszú, 3 fiók szélességű | 132 | Lézervágó + hajlító szolgáltatás (pl. JLCCNC) | Kb. US$400–600 összesen [E] |
| Falbak (függőleges tartó) | Saját 3 mm-es alumínium hajlított profil, 23 × 205 × 1870 mm | 10 | – | |
| Polctartó szögvas | Saját alumínium szögelem, 15 × 196 × 12 mm | 264 | – | |
| Hátsó ütköző | 3D-nyomtatott PETG, 40 × 8,5 × 15 mm | 384 | – | Minden fióknak egy |

### 5.3 X hajtás

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| X motor | **StepperOnline 23HS45-4204D-E1000**, NEMA23 zárt hurkú, 3,0 Nm, 1000 PPR enkóder | 1 | https://www.stepperonline.co.uk/nema-23-closed-loop-stepper-motor-3-0nm-424-83oz-in-encoder-1000ppr-4000cpr-23hs45-4204d-e1000.html | £28,46 [C] |
| X meghajtó | **StepperOnline CL57T-V41**, 0–8 A, 24–48 V | 1 | https://www.stepperonline.co.uk/closed-loop-stepper-driver-v4-1-0-8-0a-24-48vdc-for-nema-17-23-24-stepper-motor-cl57t-v41.html | £28,75 [C] |
| Hajtótengely | Ø20 h7 acéltengely, 1882 mm | 1 | Misumi / helyi forgácsoló | |
| Csapágyház | **UCP204** állócsapágyház, 20 mm furat | 2 | Misumi: https://my.misumi-ec.com/vona2/detail/221000345232/ | **Eltérés:** a kutatás UCFL204 (karimás) házat javasolt; a modell UCP204-et használ adapterlemezen |
| Motorszíj | HTD5M, 15 mm széles, zárt szíj (tengelytáv 110 mm) | 1 | Misumi HTD 5M | Hossz a végleges tengelytávból [?] |
| Motor- és tengelytárcsa | HTD5M 20 fog, 15 mm-es szíjhoz; furat 8 mm (motor) és 20 mm (tengely) | 2 | Misumi HTD 5M tárcsák | |
| X szíj | **S5M, 15 mm széles**, PU acélbetéttel, nyitott | 2 × kb. 3,7 m [E] | Misumi China S5M | A kutatás javaslata: minden S5M legyen Misumiból, mert ahhoz van szíjrögzítő lap (TBCS-S5M150 / TBCK-S5M150) [C] |
| X tárcsa | **Misumi C-HTPA20S5M150** típus, S5M 20 fog, osztókör Ø31,83 | 2 | Misumi China | Furat 20 mm a tengelyhez [?] |
| X feszítőgörgő | S5M görgő 15 mm-es szíjhoz | 2 | Misumi China | Kód nem megerősített [?] |
| X sín | **HIWIN HGR15R**, 1880 mm | 2 | https://www.damencnc.com/en/hiwin-profile-rails-hgr15r-price-m-incl-green-caps/a377 (referenciaár) · Ázsiai forrás: https://www.robotdigg.com/product/1122/ | €88/m [C]. **Eredetit kell venni**, nem másolatot |
| X kocsi | **HIWIN HGH15CA** | 4 | TraceParts: https://www.traceparts.com/en/product/hiwin-technologies-corp-hgh15ca?Product=90-03042020-037166 · katalógus: https://www.lm76.com/HG-Series-Catalog_opt.pdf | €35/db [C] |
| Saját lemezek | motortartó L 8 mm, 2 adapterlemez, 2 feszítőgörgő-tartó, 2 szíjrögzítő | 7 | – | Alumínium, lézervágott vagy marott |

### 5.4 Z hajtás és ellensúly

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Z motor fékkel | **StepperOnline 23E1KBK20-20**, NEMA23 zárt hurkú, 2,0 Nm, 24 V-os fék (2,0 Nm) | 1 | https://www.stepperonline.co.uk/p-series-nema-23-closed-loop-stepper-motor-2nm-283-28oz-in-with-electromagnetic-brake-23e1kbk20-20.html | £72,81 [C] |
| Z meghajtó | **StepperOnline CL57T-V41** | 1 | lásd X | |
| Z szíj | **HTD3M, 9 mm széles**, nyitott | kb. 3,4 m [E] | Misumi HTD 3M szíjak: https://th.misumi-ec.com/en/vona2/detail/110310527579 | |
| Z tárcsa | HTD3M 20 fog, 8 mm furat | 1 | Misumi HTD 3M tárcsák: https://my.misumi-ec.com/vona2/detail/110310532799/ | |
| Z feszítőgörgő | HTD3M 20 fogú görgő | 1 | Misumi HTD 3M görgők: https://my.misumi-ec.com/vona2/detail/110310532979/ | |
| Z sín | **HIWIN HGR15R**, 1591 mm | 2 | lásd X | |
| Z kocsi | **HIWIN HGH15CA** | 4 | lásd X | |
| Ellensúly | Saját 15 mm-es acéllemez, 190 mm széles, kb. 156 mm magas, 3,5 kg, UHMW csúszópapucsokkal | 1 | – | **Eltérés:** a kutatás 5–7 kg-ot és 2:1-es áttételt javasolt; a modell 3,5 kg-mal, áttétel nélkül hajt (SF 1,42, lásd 8. fejezet) |
| Kötélcsiga | Saját Ø71 mm-es csiga csapágyazva, tartólemezen | 2 | – | |
| Acélsodrony | Ø3 mm horganyzott acélsodrony 7×7, krimpelt szemekkel | 2 × kb. 1,6 m [E] | Szabványos áru | |
| Szemescsavar | M6 szemescsavar a kocsin | 2 | Szabványos | |
| Saját lemezek | kocsi oldallemez 10 mm (2), hídlemez 8 mm, oszlop talp- és fedőlemez 10 mm, Z motortartó és görgőtartó L 6 mm, csigatartó lemezek (2) | 9 | – | |

### 5.5 θ: forgás

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Forgókoszorú | **011.10.150** külső fogazatú négypontos golyós koszorú, ID100 × OD214 × H30, m2, 105 fog | 1 | https://www.aliexpress.us/item/3256804190953378.html | Kb. US$60–120 [E]. A furatképet (osztókör, darabszám, menet) **az eladótól kell kérni** [?] |
| θ kiskerék | Homlokfogaskerék m2, 14 fog, 20 mm széles | 1 | Generikus | Furat a motortengelyhez [?] |
| θ motor | **StepperOnline 17E1K-07** osztály, NEMA17 zárt hurkú, 0,72 Nm (készletben: 1-CL42T-P07-V41) | 1 | StepperOnline | Pontos adatok nincsenek kiolvasva [?] |
| θ meghajtó | **StepperOnline CL42T-V41** | 1 | https://www.stepperonline.co.uk/closed-loop-stepper-driver-v4-1-0-3-0a-24-48vdc-for-nema-11-14-17-stepper-motor-cl42t-v41.html | £28,75 [C] |
| Saját alkatrészek | fejtartó 10 mm, fej alaplap 8 mm, 2 merevítő 8 mm, hajlított vezetőél 3 mm | 5 | – | |

### 5.6 Y: teleszkópos ujj és csapok

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Y motor | NEMA17 lapos, 42 × 42 × 20 mm (**StepperOnline 17HS08-1004S** típus, kb. 13–16 Ncm) | 1 | https://www.omc-stepperonline.com/nema-17-bipolar-1-8deg-16ncm-22-6oz-in-1a-3-7v-42x42x20mm-4-wires.html | **Eltérés:** a kutatás zárt hurkú 17E1K-07-et javasolt, de az nem fér el a fejen. Ez a motor nyílt hurkú, a polcon lévő CL42T-vel nem működik (lásd 7. fejezet) |
| Y kiskerék | Homlokfogaskerék m1, 15 fog | 1 | Generikus | |
| Fogasléc | m1 fogasléc, 230 mm | 1 | Generikus | |
| Y sín | **HIWIN MGNR12**, 230 mm | 2 | HIWIN / eBay | A kutatás szerint itt a másolat is megfelel |
| Y kocsi | **HIWIN MGN12H** | 2 | | US$29–34/db eredeti [C] |
| Duplázó szíj | GT2, 6 mm széles, nyitott | kb. 0,5 m | Generikus | |
| Duplázó görgő | **F623ZZ** peremes golyóscsapágy, 3 × 10 × 4 mm | 2 | Generikus | |
| Csapmotor | **N20 mikro hajtómotor**, 12 V, enkóderrel (pl. Waveshare DCGM-N20-12V-EN-200RPM) | 3 | https://waveshare.com/wiki/DCGM-N20-12V-EN-200RPM | **Eltérés:** a kutatás egy Feetech FT5330M szervóval emelt horgot tervezett. A modell három csapot használ (lásd 3.6). Egy H-híd vezérlő is kell hozzá (pl. DRV8833) [?] |
| Billenő csap | Saját 4 × 5 × 18 mm-es acéllap Ø3 tengelyen | 3 | – | |
| Saját alkatrészek | 1. fokozat rúd 6 mm, ujj 8 mm, szíjrögzítők | 4 | – | |

### 5.7 Ablak

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Redőnymotor | NEMA11 külső orsós léptetőmotor, T6×1 (legközelebbi StepperOnline termék: **11E13S0424FD-150RS**, 1,27 mm-es menetemelkedés) | 1 | https://www.omc-stepperonline.com/nema-11-external-32mm-stack-0-42a-lead-1-27mm-0-05-length-150mm-11e13s0424fd-150rs | **Túl lassú**, lásd 3.7 és 7. fejezet |
| Redőny | 3 mm-es ACM lemez, 168 × 130 mm | 1 | lásd 5.9 | |
| Redőnyvezető | 3D-nyomtatott PETG, 285 mm | 2 | – | **Eltérés:** a kutatás MGN12 síneket javasolt |
| Küszöb | 6 mm-es lemez, 153 × 152 mm, 4 süllyesztett M5 csavarral | 1 | – | |
| Távtartó | M6 × 28 mm | 4 | Szabványos | |

### 5.8 Vezérlés, táp, vészleállítás

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Mozgásvezérlő | **BIGTREETECH Octopus Pro V1.1** | 1 | https://www.biqu.equipment/products/bigtreetech-octopus-pro-v1-0-chip-f446 | **Nyitott döntés:** a modellben ez van, a kutatás egy PiBot FluidNC ESP32-S3 V5.88 Ultra lapot javasolt (US$69,99 [C]): https://www.pibot.com/cnc-laser-electronics/pibot-fluidnc-grblhal-esp32-s3-6-1-axis-cnc-controller-v5-88-ultra |
| Fő számítógép | **Raspberry Pi 5** | 1 | https://www.raspberrypi.com/products/raspberry-pi-5/ | Az Octopus Pro mellé, gazdagépnek (Klipper-szerű felállás) [E] |
| Motortáp | **Mean Well LRS-350-48**, 48 V, 7,3 A | 1 | https://www.meanwells.com/products/mean-well-lrs-350-series-power-supply-lrs-350-48 | US$29–44 [C] |
| Logikai, fék- és érzékelőtáp | **Mean Well LRS-150-24**, 24 V, 6,5 A | 1 | Mean Well | Méretek nincsenek ellenőrizve [?] |
| Meghajtók | CL57T-V41 (X, Z), CL42T-V41 (θ, Y) | 2 + 2 | lásd fent | |
| Vészleállító | **IDEC XW1E-BV402MFR**, Ø40 piros gomba, 2 NC | 1 | Forgalmazók: US$36,63 – €50,31 [C] | Tokozva a szekrényen |
| Biztonsági relé | **Omron G9SE-201**, 24 V DC | 1 | Omron | US$200–280 [C]. A modellben "PNOZ" (Pilz) feliratú doboz van; ugyanaz a funkció, a kutatás az Omront javasolta |
| Mágneskapcsoló, biztosítók, sorkapcsok | Chint vagy Delixi, WAGO sorkapcsok | 1 készlet | – | Kb. US$60 [E] |
| Energialánc X | 15 × 30 mm, R28, tálcában | kb. 1,1 m [E] | Generikus | **Eltérés:** a kutatás 25 × 50 R55-öt javasolt (uxcell: https://www.amazon.com/uxcell-Plastic-Cable-Carrier-Chain/dp/B01LXNJ7NI) |
| Energialánc Z | 15 × 30 mm, R28, lelógó U | kb. 1,2 m [E] | Generikus | |

**A modellben nem szereplő, de szükséges alkatrészek (a kutatásból):**

| Tétel | Pontos termék | Db | Link / ár |
| --- | --- | --- | --- |
| Referenciaérzékelő (X, Z, θ, Y, redőny) | **Omron EE-SX672** villás optokapu, NPN | 6 | US$13–41 [C] |
| Fiók a fejen | **Omron E3Z-B61** + E39-R1S fényvisszaverő | 1 | kb. US$60–90 [E] |
| Tárgy az ablakban | **Benewake TF-Luna** ToF | 1 | kb. US$20–25 [E] |
| Fényfüggöny az ablakhoz | 4-es típus, 14 mm felbontás, kb. 150 mm védett magasság (Akusense BKL/BML vagy sztcjd SLC) | 1 | **Nincs kiválasztva** [?], US$150–300 [E] |
| Kábel a forgó fejhez | Szervizhurok vagy 6 eres csúszógyűrű | 1 | **Nyitott tétel** |
| Csapmotor-vezérlő | 2 csatornás H-híd (pl. DRV8833), 2 db a 3 motorhoz | 2 | [?] |

### 5.9 Burkolat és világítás

| Tétel | Pontos termék / cikkszám | Db | Link | Megjegyzés |
| --- | --- | --- | --- | --- |
| Hátlap (+Y), végfalak, tető | **Alucosuper** PE alumínium kompozit lemez (ACM), 3 mm, fehér/fehér | 1 hátlap 1994 × 1950, 2 végfal 894 × 1950, 1 tető 2000 × 900 | made-in-china.com listázás | US$8–12/m² [E] |
| Előlap (−Y), átlátszó | **Takiron PC1600** polikarbonát, 4 mm, 1994 × 1950 | 1 | https://www.tkci-plate.jp/en/product/pc1600/ | Ár nincs kiolvasva [?], kb. US$40–60/m² [E] |
| Panelrögzítő tömítés | 8-as horonyba való PVC tömítő/panelcsík 3–4 mm-es lemezhez | kb. 40 m [E] | Generikus | |
| LED szalag | **BTF-Lighting FCOB 24 V, 4000 K, 480 LED/m**, CRI 90+ | 2 × 1,84 m | BTF-Lighting | US$15–25 / 5 m [E] |
| LED profil | Alumínium LED-profil 17 × 8 mm, opál burával, 1837 mm | 2 | Generikus | |

### 5.10 Kötőelemek

A modellben csak a jellemző kötőelemek vannak benne mintaként: M3, M4, M5, M6 és M8 gomb- és belső kulcsnyílású csavarok, valamint süllyesztett fejű csavarok. **A teljes csavarlista még nem készült el**, és rendelés előtt el kell készíteni. A modell rögzítésellenőrzése azt igazolja, hogy minden alkatrésznek van tartója és rögzítési helye. Azt nem igazolja, hogy minden csavar meg van rajzolva.

### 5.11 Költség

A kutatás becslése a teljes gépre kb. **US$5800** (tartomány US$4500–7500). Ebben nincs benne:
- a szállítás Európába;
- az áfa és a vám;
- a saját megmunkált alkatrészek;
- a szerelés.

A becslés a modell előtti alkatrész-javaslatokra készült. A 7. fejezet eltérései (vezérlő, csapok, kisebb energialánc) módosítják, ezt **nem számoltam újra**.

---

## 6. Hogyan ellenőrizhető

A Blender-modell: `stacker.blend`.
- Nyisd meg, nyomj **Z**-t és válaszd a **Rendered** módot. A lejátszással (szóköz) végigmegy a ciklus.
- Kamera nincs elmentve, így az F12 nem működik.

A számok és ellenőrzések a `scripts/` mappából futtathatók (Blender 5.1, mindig `--factory-startup`):

```
python layout.py                      méretek és szilárdsági számok
blender -b ../stacker.blend --python audit.py -- --overlap    rögzítés és átfedés
blender -b ../stacker.blend --python sweep.py -- --step 2      ütközés a ciklus alatt
blender -b ../stacker.blend --python physics.py               fizikai fiók-próba
blender -b ../stacker.blend --python blueprint.py             tervrajzok (kb. 1 óra)
python annotate.py                    feliratok a tervrajzokra
```

## 7. Nyitott kérdések és eltérések a kutatástól

1. **Kábel a forgó fejhez:** a modellben nincs. A fej ±90°-ot fordul, ehhez rövid szervizhurok vagy 6 eres csúszógyűrű kell.
2. **Vezérlő:** a modellben BTT Octopus Pro és Raspberry Pi 5, a kutatásban PiBot FluidNC (ESP32-S3). Dönteni kell.
3. **Y motor:** a lapos 17HS08 nyílt hurkú, a polcon viszont CL42T zárt hurkú meghajtó van neki. Két lehetőség:
   - az Octopus beépített meghajtója hajtja, és a CL42T kimarad;
   - vagy kell egy 20–25 mm-es zárt hurkú motor (ilyet nem kerestem).
4. **Redőny sebessége:** T6×1-es orsóval 125 mm kb. 12,5 s, az animációban 0,9 s. Javaslat:
   - többbekezdésű, gyors orsó (pl. Tr8×8, 8 mm fordulatonként, kb. 2 s 500 1/min-nél);
   - vagy GT2 szíj, ahogy a kutatás javasolta.
5. **Z ellensúly és áttétel:** a kutatás 5–7 kg-ot és 2:1-es áttételt javasolt. A modell 3,5 kg-mal és közvetlen hajtással 1,42-es biztonsági tényezőt ad, de ez egy **feltételezett** motorgörbén alapul (1,3 Nm 500 1/min-nél). A valós görbét a StepperOnline adatlapjából ki kell olvasni.
6. **Fiók:** a modell az F3 fiók közelítése (200 × 128 × 72 mm) egy saját fogólemezzel. Két mintát kell venni és lemérni: méretek, perem, kihúzhatóság, aljának síksága.
7. **Szintező láb:** M12 a modellben, M8 a kutatásban. A magfuratba csak M8 megy közvetlenül.
8. **Érzékelők és fényfüggöny:** nincsenek a modellben, a fényfüggöny típusa nincs kiválasztva.
9. **Kinézet:** az átlátszó fiókok a fotórealisztikus képeken fekete tükörnek látszanak. Ez anyagbeállítás, a mechanikát nem érinti.

## 8. Rendelés előtt ellenőrizendő számok és állítások

- [ ] F3 fiók méretei és a fogólemez felragasztásának módja (2 minta).
- [ ] 23E1KBK20-20 nyomatékgörbe 500 1/min-nél, 48 V-on (a Z biztonsági tényező erre épül).
- [ ] 23HS45-4204D-E1000 nyomatékgörbe kb. 330 1/min-nél.
- [ ] A 011.10.150 koszorú furatképe az eladótól.
- [ ] Misumi China sarokelemek és T-anyák kódja a 8 mm-es horonyhoz.
- [ ] S5M tárcsa 20 mm-es furattal: létezik-e így, vagy furatot kell bővíteni.
- [ ] Mean Well LRS-150-24 méretei.
- [ ] Vezérlő-döntés (Octopus Pro + Pi 5, vagy PiBot).
- [ ] Redőnyhajtás csere gyorsabbra.
- [ ] A szöveget egy anyanyelvi olvasó fussa át.
