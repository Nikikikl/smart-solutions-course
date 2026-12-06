# Lab 3 kaugjuhtimise ohutuskokkuleppe mustand

See laiendab [Lab 2 ohutuskokkulepet](../../lab2/docs/safety.md).
Kinnitusi ega katsetulemusi ei eeldata. Iga liige kinnitab ise pärast lugemist.

## Otsejuhtimise eeltingimused

- VPN-i otsejuhtimist kasutab ainult isiklikult volitatud inimene pärast
  ruumis oleva vastutaja selgesõnalist nõusolekut. Volitatud isikud: Nikita, Denys, Raimo ja Maksim. Kaugjuhtimine on lubatud ainult ruumis oleva vastutaja selgesõnalisel nõusolekul.
- Ruumis on inimene, kes näeb kogu tööala ning ulatub roboti aluse füüsilise
  hädastopini. Tema kontrollib tööala ja lubab roboti lokaalselt;
  kaugelt enable-funktsiooni ei lisata.
- Tühjas ruumis on robot voolust välja lülitatud, mitte ainult disabled.
- Laua üldvaatekaamera peab töötama ning näitama kogu tööala ja robotit.
  Tööriistakaamera üksi ei piisa. Pildi puudumisel kaugkäske ei anta.
- Füüsiline hädastopp on ainus usaldatud stop. Veebinupp, tarkvaraline Stop
  ega VPN-i katkestamine ei ole selle ekvivalent.
- MG400 käske saadab korraga ainult üks juhtimisprotsess.
- Uue jada esimene katse tehakse lokaalselt 20% kiirusel, tööriist vähemalt
  20 mm pinnast kõrgemal ja ilma proovitükita. Kehtivad Lab 1 piirid:
  käed väljaspool 440 mm tööala, enne liikumist öeldakse „liigub“.
- 24 V pumbakasti DO-juhtmeid ühendatakse ainult keelatud roboti ja
  vooluta kastiga; Atomi vaikimisi Wi-Fi parool vahetatakse.

## Postkontor ja VPN

Avalik HTTPS-postkontor võtab vastu ainult autentitud whitelist'i
kõrgtaseme töid. Vigane, tundmatu või aegunud töö ei liiguta robotit;
kogu sisend valideeritakse. Avalikku teenusesse ei lisata koordinaate,
trajektoore, DO-käske, otseseid MG400 käske ega kaameraproxy't.

Lab 2 nõue tervikliku lokaalselt vastuvõetud töö lõpetamisele interneti
kadumisel ei määra VPN-i otsejuhtimise katkestuskäitumist: otsejuhtimisel
võib järgmine käsk alles teel olla. Need tuleb eraldi kontrollida.
Lab 3 privaatne tunnel on omaette juurdepääsutee. Dropleti avalikul
postkontoriprotsessil ei tohi olla võimalust saata tunnelisse juhtimiskäske;
isolatsioon ja tulemüür: TODO enne tunneli kasutamist.

Station'i kaameraserver on praegu eraldi loopback-teenus ilma autentimiseta.
Kaitstud LAN/VPN-ligipääsu otsus on TODO; avalikku kaameraportide
edasisuunamist ega postkontori videovahendust ei kasutata.

## VPN-i kadumine liikumisel

Enne esimest päris kaugliikumist tuleb ohutu käitumine kavandada, teostada
ning kontrollida kohaliku vastutaja ja füüsilise hädastopiga. Ühenduse
taastumine ei anna automaatselt luba liikumist jätkata.

- Kaotuse tuvastamise mehhanism ja ajapiir: robot liigub kaugelt ainult
  hoitava nupuga. Leht uuendab `/hub/jog_hold` käsku iga 100 ms järel.
  Jaama MG400 draiver pidurdab käe, kui uuendus ei jõua 0,35 s jooksul
  (`JOG_TTL`). See töötab jaamas ega sõltu telefonist ega tunnelist.
  Sama tähtaja ületamisel märgib jaam olekuks `UNCERTAIN` põhjusega
  `connection_lost`; valvur kontrollib seda iga 0,25 s järel. Hiljem
  saabunud uuendus ei käivita liikumist uuesti. Ühe sammu käsk teeb
  piiratud sammu ja jääb seisma. Südamelöögi aegumine (10 s) ja
  lauakaamera kadu viivad samuti olekusse `UNCERTAIN`.
- Oodatud roboti, pumba, klapi ja UV olek: käsi seisab. Jaam saadab
  `/stop`, sulgeb MG400 TCP-ühenduse ja läheb tagasi simulatsiooni.
  Real-režiimis ei luba jaam kaugelt pumba, kiiruse, lubamise ega
  järjestuse käske. Klapp ja UV ei ole jaamaga ühendatud.
- Rakendus ja lokaalse kontrolli tõendid enne kaugliikumist:
  [jaam](../private_station.py), [Real-lüüs](../station_hub.py),
  [test](../tests_station/test_station_hub.py) (`StationRealTests`).
  Esimene katse tehakse lokaalselt: brauseri vahekaardi sulgemine
  hoitava nupu ajal. Tulemus: TODO.
- Kaugelt puuduv Stop ning kohaliku vastutaja tegevus: ruumis olija
  vajutab hädastoppi. Jaama terminalis lõpetab `block FENCE` töö.
- Taastamise kontroll ja uue kohaliku loa kord: ruumis olija kontrollib
  tööala ja sisestab jaama terminalis `recover FENCE`. Real vajab uut
  `real FENCE` käsku. Ühenduse taastumine ise ei luba liikumist.

| Katse | Kuupäev ja kohalik vastutaja | Katkestamise hetk/meetod | Oodatud käitumine | Tegelik käitumine ja tõend | Taastamine |
|---|---|---|---|---|---|
| 1 | TODO | TODO | TODO | TODO | TODO |
| 2 | TODO | TODO | TODO | TODO | TODO |
| 3 | TODO | TODO | TODO | TODO | TODO |

Need on tühjad katseväljad, mitte tehtud katsed.

## Jaama simulatsioon ja füüsilise juhtimise värav

[Privaatne jaam](../private_station.py) ühendab brauseri mock-töö ja
Atomilt tuleva postkontoritöö taasesituse ühe lüüsi ja
`OwnershipModel`-iga. Kohalik taasesitus kasutab olemasolevat
`StationAdapter`-it. Postkontor ei kutsu jaama HTTP-liidese kaudu.
Ühe tee reserveering või aktiivne töö tõrjub teise tee. Brauseri
käsk vajab ühekordset piletit ja mõlemad teed vajavad tööga seotud
kohalikku luba. Protsessilukk kaitseb üht kokkulepitud andmebaasiteed.

VPN-i Lab 1 operaatorileht kasutab sama lüüsi teksti kuivkäigu ajaks.
Reserveering välistab samal ajal kohaliku Atomi sõnumi taasesituse.
Lauakaamera kaotus plaani koostamise ajal jätab lüüsi olekusse
`UNCERTAIN`. VPN-i lehel puuduvad MG400, Atomi taasesituse ja väljundite
füüsilised käsurajad. Ükshaaval kinnitatud töö ja kohaliku taastamise
kord jäävad päris juhtimise eeltingimusteks.

Südamelöögi aegumine või lauakaamera puuduv või üle ühe sekundi vana
kaader viib töö olekusse `UNCERTAIN` ja tühistab saatmata taasesituse.
Brauseri lauavoo veateade katkestab selle seansi töö. Püsiva pildi
värskuse kinnitamine telefoni ekraanil jääb vastuvõtukatsesse.
Tööriistakaamera pilt ei anna juhtimisluba. Pärast vea tuvastamist või
rakenduse taaskäivitamist vajab uus töö kohalikku taastamist ja uut
tööluba. Praegused ajapiirid kehtivad simulatsioonile.

Päris töö eeldab ühist MG400 lüüsi kõigi juhtimisradade jaoks,
kontrollitud seisu ja tagasisidet, sõltumatut katkestuskaitset ning
ohutu seisaku tagasisidet ja kohapealset taastamist enne uut luba.
Lab 2 [motion_watch](../../lab2/src/motion_watch.py) leiab esimest
liikumist mõõteandmetes. See ei kinnita seiskumist, tühja järjekorda
ega väljundite ohutust. Kuni eraldi katsed on tehtud,
käitab Lab 3 leht ainult näidistööd. Juhtimisloa aegumine ei taga,
et kontrollerile varem saadetud liikumine seiskub.
[Operaatoriluku kavand](../../lab4/docs/operator_lock.md).

### Päris MG400 jaama kaudu (05.12.2026)

Real-režiim on ainult siis, kui jaam käivitati argumendiga
`--real-mg400-z-floor`. Jaama protsess on ainus MG400 käskude allikas:
Hubi `RealRobot` hoiab ise TCP-ühendust aadressiga `192.168.1.6`.
Jaam keeldub Real-režiimist, kui MacBookis kuulab mg400-base server
(`127.0.0.1:8000`) või eraldi Hub (`127.0.0.1:8020`). DobotStudio ja
teised arvutid robotiga samal ajal ei ühendu. Seda kontrollib ruumis olija.

Real lülitub sisse ainult jaama terminalis käsuga `real FENCE`.
Tingimused: olek on `FREE` ja lauakaamera pilt on värske. Jaam
ühendab roboti ja lubab selle 20% kiirusega. Kui Motionit 60 s jooksul
sisse ei lülitata, luba aegub ja ühendus suletakse. Z-põhi tuleb käsurealt
ja on praeguse tööriista mõõdetud madalaim punkt. Kaugelt on
lubatud ainult Motion, südamelöök, Stop, sammu- ja hoitav liigutus
ning Disable. Lubamine, vea kustutamine, kiirus, pump, järjestused,
režiimi vahetus ja ühendamine on kaugelt keelatud. Iga töö lõpp,
viga, Stop või Motioni väljalülitamine sulgeb roboti ühenduse ja
viib Hubi tagasi simulatsiooni.

## MG400 füüsiline kaitsemehhanism

Õppejõu kirjeldatud kaldseinaga aluse kaitsemehhanismi rakendumisel
ei proovita robotit kaugelt uuesti käivitada. Ruumis olev inimene kontrollib
põhjust ja taastab roboti asendi aluses; enne jätkamist uus ohutuskontroll
ning kohalik luba. Märk, mille järgi leht või kaamera rakendumist näitab:
TODO — kinnitada kohapeal, mitte oletada tarkvaralist tuvastust.

## UV ja süstlaharu

- UV LED-i ei aktiveerita kaugelt, ka mitte VPN-i kaudu. Kohalik testnupp
  eeldab ruumis olevat inimest, 405 nm kaitseprille, nähtavat lambi suunda
  ja läbipaistmatut musta kaitsekatet, mille alt valgus välja ei paista.
- Lamp suunatakse laua poole; LED-i ei vaadata ning kätt/nahka katte alla ei
  panda. 405 nm näiv tuhmus ei tõenda ohutust.
- LED kustub alati Atomi taimeriga, ka brauseri sulgemise ja võrgu kadumisel.
  Ülempiir ning kohaliku aktiveerimise tõke: TODO enne kasutamist.
- Klapp juhib ainult süstlaharu. Vooluta on pump lahutatud ja süstal
  atmosfääriga ühendatud; see olek tuleb päriselt mõõta.
- Enne süstla eemaldamist vabastatakse rõhk ja kinnitatakse see kohapeal.
  Järgitakse Andmehõive ja 3D printimise kehtivaid füüsilisi ohutusnõudeid.

## Võtmed ja ligipääs

- WireGuardi/SSH privaatvõtmed, paroolid ja tokenid ei lähe reposse,
  Codexi väljundisse ega vestlusse; privaatvõti jääb selle loonud seadmesse.
- Kadunud telefoni peer'i ligipääs tühistatakse dropletil samal päeval.
- Avalik HTTPS-autentimine ja VPN-i minimaalsed marsruudid/lubatud
  alamvõrgud on eraldi piirid; iga tulemüürireegli eesmärk dokumenteeritakse.
- Jagatavad seadistusdokumendid ei sisalda saladusi.

## Meeskonna kinnitused

| Nimi | Kuupäev | Kinnitus |
|---|---|---|
| Nikita | 06.12.2026 | Kinnitatud läbilugemine |
| Denys | TODO | TODO — kinnitab isiklikult pärast läbilugemist |
| Raimo | TODO | TODO — kinnitab isiklikult pärast läbilugemist |
| Maksim | 6.12.2026 | TODO — kinnitab isiklikult pärast läbilugemist |
