# Lab 3 mõõtmised ja metoodika

All on mõlema VPN-kaamera mõõtmised ja Lab 2 võrdlus. Juhtimislatentsuse
kaks seeriat, liikumise katkestuskatsed ja 48 tunni seire on veel ootel.

## Juhtimislatentsus

[Kohalik seeria](../data/latency_local.csv): 30 päris nupuvajutust.
[VPN-seeria](../data/latency_vpn.csv): 30 päris nupuvajutust mobiilse andmesidega.

| Veerg | Tähendus ja ühik |
|---|---|
| trial | Seerias unikaalne katse ID |
| button_ts | Vajutuse aeg ühisel mõõteajaskaalal millisekundites |
| robot_motion_ts | Füüsilise liikumise algus samal ajaskaalal millisekundites |
| latency_ms | robot_motion_ts − button_ts; millisekundites |
| connection | VPN-seeria tegelik ühendus ja tingimused |
| notes | Seeria ID, kuupäev, meetod, tõend/failiviide, kaamerate arv ja seadistus ning tõrked |

Brauseri ja roboti sõltumatuid kellasid ei lahutata ilma kontrollitud
sünkroonimise/veapiirita. Eelistada ühist salvestust või muud põhjendatud
ühist ajabaasi; valida meetod ja määramatus enne mõõtmist: TODO.
Liikumise algus ei ole HTTP-vastus ega käsu vastuvõtt.

Võrrelda sama uut ohutult kontrollitud jada ja samu tingimusi; märkida
0/1/2 aktiivset kaamerat ja klientide arv. Kummagi seeria keskmine,
maksimum ning võrreldavus Lab 2 juhtimislatentsusega: TODO.
Ebaõnnestunud katse säilitatakse põhjusega; puuduvat viidet ei märgita nulliks.

### Meetod 05.12.2026

Iga vajutus on üks lühike hoitav X-liigutus jaama Hubi lehel.
`button_ts` on hetk, mil uue hoidmise esimene `/hub/jog_hold` jõuab
jaama. `robot_motion_ts` tuleb Lab 2 [motion_watch](../../lab2/src/motion_watch.py)
logist: esimene liikumine tagasisidepordis 30004, lävi 0,05°, umbes
8 ms sammuga. Mõlemad ajad on MacBooki kellast. Jaam kirjutab rea
ise, kui käivitada see argumendiga `--latency-out`. Telefoni ja jaama
vaheline osa ei ole selles arvus. VPN-seeria ajal mõõdetakse MacBookist
telefoni pingi RTT ning selle pool märgitakse veergu `connection`.
Kohalikus seerias on telefon ASUS-e Wi-Fi-s, VPN on väljas ja jaama
`--vpn-peer` on telefoni LAN-aadress. Käivitus: [jaama juhend](wireguard/README.md#päris-mg400-jaama-kaudu).

Ametlikus 30 + 30 seerias fikseeri telefoni vajutus ja roboti esimene
liikumine samas videos või muul ühisel ajaskaalal. Arvuta keskmine ja
maksimum sellest ajavahest ning salvesta ajabaasi täpsus. Jaama
`--latency-out` logi aitab liikumise algust ristkontrollida. Poole RTT
liitmine on hinnang ja seda ei arvestata vajutusest liikumiseni tehtud
mõõtmisena.

## Mõlemad kaamerad VPN-i kaudu

[Kaamerate CSV](../data/camera_vpn_metrics.csv) eristab üldvaadet ja
tööriistakaamerat. Iga kaamera/tingimuse rida seotakse notes-väljas
kuupäeva, seeria/katse ID, meetodi, mõõteakna alguse/lõpu ja tõendifailiga.

| Veerg | Tähendus ja ühik |
|---|---|
| camera | Laua üldvaade või XIAO tööriistakaamera; täpne allikas |
| resolution | Tegelik capture- ja kuvamisresolutsioon pikslites |
| latency_ms | Füüsilise sündmuse ja kuvatud kaadri vahe, ms |
| fps | Mõõteaknas tegelikult väljastatud kaadrid sekundis |
| bandwidth_mbps | Mõõdetud edastuskiirus Mbit/s; märkida mõõtepiir |
| connection | Mobiilne andmeside VPN-iga ning võrgu tingimused |
| notes | Mõõteaken, toorloendurid, seaded, kliendid, aktiivsed vood ja tõendiviited |

Kasutada sama sündmuse/kuvatud kaadri meetodit nagu
[Lab 2 kaameraplaanis](../../lab2/docs/cameras.md).
FPS = kaadrite arvu muut / mõõteakna sekundid;
ribalaius = baitide arvu muut × 8 / sekundid / 1 000 000.
JPEG payload'i loendur ei hõlma kogu VPN-i protokollikulu; kui mõõdetakse
võrguliideselt, märgitakse see eraldi. Säilitada toorloendurid ja JPEG-seaded.

### Lab 2 võrdlusandmed

[Lähte-CSV](../../lab2/docs/camera_metrics.csv) sisaldab 14.–15.11.2026
kohalikus võrgus ühe kliendiga mõõdetud tulemusi.

| Kaamera ja resolutsioon | Viiteid | Keskmine / suurim viide (ms) | FPS | Mbit/s |
|---|---:|---:|---:|---:|
| Verbatim USB, 1280 × 720 | 12 | 306,1 / 371 | 9,95 | 8,75 |
| XIAO USB, 800 × 600 | 8/10 | 615,1 / 1667 | 7,93 | 0,80 |

Verbatimi viite sündmus oli monitori muutus. XIAO katses kasutati roboti
liikumist ja kahes katses jäi muutus tuvastamata. Uues katses saab mõõta
viidet nähtava märgiga, robotit liigutamata. Tulemuste kõrval tuleb
näidata sündmust, alglahutust ja korraga vaadatud voogude arvu.

### Jaama kohalik kaamerakontroll 05.12.2026

Kell 15:14 EET andsid MacBooki USB-ga ühendatud Verbatim 49580 UHD 4K
Webcam ja XIAO mõlemad järjestikuseid kaadreid. OpenCV/AVFoundation valis
Verbatimi indeksiga 0 ning XIAO kasutas Lab 2 USB-jadaliidest. Jaama
kohalik rakenduskontroll dekodeeris vaadete MJPEG-kaadrid. Tegelik
väljundlahutus oli 1280 × 720 ja 800 × 600. Mõlemal allikal oli siht
10 FPS. Väljastamise FPS-i, ribalaiust ja pildi viidet mõõdetakse
telefoniga eraldi aknas. Selles kohalikus katses robotit ei liigutatud.

### Päriskaamerad Androidis 05.12.2026

Android avas mobiilse andmesidega WireGuardi kaudu Lab 1 operaatorilehe
ja mõlemad päriskaamerad. Kasutaja kinnitas, et liikuva paberilehe kujutis
muutus mõlemas vaates. XIAO vaate uuenemine on nähtav ka 30,6 s kohalikus
videos (SHA-256 `ce7893b27e3cb99a29b9a3c0865aa158d85654b42045c7877766fce009a7b4d0`).
Video näitab telefoni ekraani ja paberit kaamerapildis. Füüsiline paber
jäi salvestise kaadrist välja. XIAO-l esines algul pause. MG400 ei liikunud.

Jaama USB-lugemislogis jõudsid mõned XIAO JPEG-päised 0,527–1,155 sekundiga
kohale. Varasem 0,5 s ooteaeg jäi nende jaoks lühikeseks. Logis tuvastati ka
tühje USB-ridu. Suurendasime lugemise ooteaega 1,2 sekundini ja lasime
tühjade ridade järel JPEG-päist edasi oodata.
Pikema USB pausi korral avab olemasolev kaameraleht voo taastumisel uuesti.
Jaama logis avas Android pärast XIAO pause uue voopäringu ning pärast jaama
taaskäivitust mõlemad vood uuesti. USB pauside riistvaraline põhjus vajab
eraldi kontrolli. Kaamerat ei programmeeritud ümber.

| Mõõteaken | Verbatim FPS / Mbit/s | XIAO FPS / Mbit/s | Tähelepanek |
|---|---:|---:|---|
| VPN-01, 30,137 s | 9,590 / 5,478 | 0,796 / 0,127 | XIAO voog seiskus, kuigi kohalik pildihõive taastus. |
| VPN-02, 30,154 s | 9,650 / 4,567 | 3,814 / 0,684 | XIAO voog avanes automaatselt uuesti USB pauside järel. |
| VPN-03, 30,131 s | 9,591 / 4,291 | 4,912 / 0,845 | Mõlemad vood edastasid kaadreid kogu akna jooksul. |

Loendurite alg- ja lõppseisud on [kaamerate CSV-s](../data/camera_vpn_metrics.csv).
FPS ja Mbit/s kirjeldavad jaama poolt Androidi voopäringutele väljastatud
JPEG-kaadreid ja -baite. Brauseris kuvatud kasutusaja keskmist
`Served FPS` ei kasutatud mõõteakna tulemusena. VPN-03 aknas edastas jaam
Verbatimilt 289 kaadrit ja XIAO-lt 148 kaadrit. Lab 2 võrdlusega võrreldes
jäi Verbatimi FPS lähedaseks (9,95 → 9,59), kuid JPEG-voo andmemaht vähenes.
XIAO töötas seekord 5 FPS sihiga ja kahe samaaegse voo korral.
JPEG-sisu ja kliente arvestatakse enne erinevuse omistamist VPN-ile.

### Pildi viide Hubis 05.12.2026

MacBooki sisseehitatud FaceTime HD salvestas korraga füüsilise paberi ja
Androidi ekraani. Mõlemad videod on 1280 × 720, 1324 kaadrit, umbes
30 kaadrit sekundis. Viide on sama paberimuutuse esimese nähtava kaadri
ja Androidi ekraanil tuvastatud muutuse PTS-ide vahe. Kaadrisamm on
tavaliselt 33 ms. Paberi serva, vaatenurga ja peegelduste tõttu on
tulemused ligikaudsed. MG400 oli paigal.

| Kaamera | Proovid (ms) | Keskmine (ms) | Mediaan (ms) | Suurim (ms) |
|---|---:|---:|---:|---:|
| Verbatim | 367, 333, 500 | 400 | 367 | 500 |
| XIAO | 2732, 400, 566 | 1233 | 566 | 2732 |

XIAO esimese katse ajal jäi pilt pärast paberi eemaldamist kauem
muutumatuks. Tulemus jäi arvestusse. Selle pausi põhjus pole kinnitatud.
[CSV](../data/camera_vpn_metrics.csv) sisaldab kaadrinumbreid ja ajatemplipaare.
Varasemate FPS-i ja ribalaiuse akende andmed jäid samaks. Lab 2
kohalikud võrdlusviited olid keskmiselt 306 ms (Verbatim) ja 615 ms
(XIAO). Erinevad sündmused ja väike proovide arv piiravad võrdlust.

Originaalvideod jäid jaama privaatsesse tõendikausta. SHA-256:

- `table.mov`: `ef96d51f19bbb736df61a94d90a701bbf731e7cff784dc4faf6fc4478c3a0288`
- `tool.mov`: `aebc177b95742bf38abb46e5c47d0c6025e738206dbbb31b9ab3e0d00bf90d28`

## Tunneli 48 tunni logi

Kohustuslik seire käivitatakse kodust [Lab 3 lõpus](../README.md#g-48-tunni-lõppseire),
pärast seadistuse ja füüsiliste katsete lõpetamist. Droplet kogub
[tunnel_48h.csv](../data/tunnel_48h.csv) andmed.
Droplet saadab ühe pingi läbi tunneli iga 10 sekundi järel, järjest 48 tundi.
Tegeliku seire siht, liides, timeout ja marsruudi kinnitamine: TODO.

| Veerg | Tähendus ja ühik |
|---|---|
| timestamp | Plaanitud kontrolli aeg ISO 8601 UTC-s; seeria algus/lõpp notes-väljas |
| reachable | 1 = vastas, 0 = ei vastanud kokkulepitud timeout'i jooksul |
| rtt_ms | Eduka kontrolli RTT millisekundites; ebaõnnestumisel tühi |
| notes | Tegelik käivitusaeg/viivitus, siht, meetod ja tõrge; ei sisalda saladusi |

Enne kogumist määrata seeria täpne algus ja lõpp ning kasutada poolavatud
48 h akent: kavandatud kontrollide arv on 17 280 (48 × 3600 / 10).
See on ajakava arvutus, mitte olemasolevate ridade arv.

Analüüsiplaan:

- Sorteerida ajad, kontrollida duplikaate ja oodatud 10 s sammu.
- Eristada vastamata kontroll ja puuduv logirida; puuduv rida on teadmata
  olek, mitte tõendatud tunnelirike. Raporteerida logi katvus.
- Iga teadaolev tulemus esindab järgmist 10 s intervalli kuni akna lõpuni.
  Järjestikused vastamata intervallid moodustavad ühe vaadeldud katkestuse.
- Raporteerida katkestuste arv, hinnanguline teadmata/maas aeg sekundites,
  suurim järjestikune katkestus sekundites ning piirid akna serval.
- Vaadeldud kättesaadavus = edukate intervallide kestus /
  teadaolevate intervallide kestus × 100%. Puuduliku logi korral lisada kogu
  akna alumine/ülemine piir, lugedes teadmata aja vastavalt maas/üleval ajaks.
- 10 s samm annab ainult proovivõtust tuleneva hinnangu: lühem katkestus võib
  jääda märkamata. Põhjused lisada ainult logitõendi olemasolul.

Kõik tegelikud kokkuvõtted ja katkestuste põhjused: TODO.

[WireGuardi 48 tunni logija ja võrguühenduseta analüüs](../tools/tunnel_monitor.py)
on Step 3A-s olemas. Logija kontrollib tarkvaras, kas liides on WireGuardi
liides ja kas marsruut sihtmärgini läbib seda. Kinnitamata marsruudiga
kontrolli tulemus jääb teadmata. Kõik 23 [Python-testi](../tests/test_tunnel_monitor.py)
läksid läbi sünteetiliste andmete ja asendatud käsuvastustega.

Logijat pole päris dropletil käivitatud. 48 tunni VPN-logi puudub ja
`tunnel_48h.csv` sisaldab ainult päist. Tunneli tegelik kättesaadavus on TODO.

Kui katseaken, seiresiht ja ligipääs on kinnitatud, kasuta
[seire käivitamise juhendit](wireguard/README.md#48-tunni-seire-pärast-loa-saamist).
Säilita päris logi ja selle olekufail ühes privaatses kaustas. Lab 2
latentsuse ja kaamera toorandmed kirjeldavad varasemat seadistust.
Lab 3 võrdlusse lähevad sama meetodiga kogutud ja viidatud tulemused.
BENCH-i ADC näidiskoodid ning Stationi näidiskaamera pildid jäävad
sünteetiliseks ja ametlikesse mõõtesarjadesse ei kuulu.

## VPN-i kadumine liikumise ajal

Kolme füüsilise katse väljad ning eeltingimused on
[ohutuskokkuleppes](safety.md#vpn-i-kadumine-liikumisel).
Katse: telefon mobiilse andmesidega ja VPN-iga hoiab X-liigutust,
teine inimene lülitab telefonis VPN-i välja. Oodatud: käsi seisab
0,35 s pärast viimast uuendust, jaama olek on `UNCERTAIN`
(`connection_lost`). VPN-i taastamisel ei liigu robot enne `recover`
ja `real` käske. Tõend: lauakaamera video ja jaama terminali väljund.
Enne kaugliikumist tuleb ohutu käitumine teostada ja lokaalselt kinnitada.
Katsete tulemused ja taastamine: TODO.
