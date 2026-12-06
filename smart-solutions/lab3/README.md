# Nutikad Lahendused: Labor 3 — Ruuter ja VPN

**Töömaht:** 30 tundi | **Hindamine:** 20 punkti | **Meeskond:** 3 tudengit

**Välja antud:** 28.10.26 | **Tellimise kuupäev:** 06.11.2026 | **Esimene kaitsmine:** 19.11.2026, veebis

[Ametlik ülesanne](assignment-EST.md) · [Praegune seis](#praegune-seis-05122026) ·
[Tõendid](#tõendid-ja-tulemused) · [Arhitektuur](#süsteemi-arhitektuur) ·
[Tööplaan](#tööplaan) · [Kiirstart](#kiirstart-ilma-riistvarata) ·
[Kaitsmine](#kaitsmise-juhend) · [Kontrollnimekiri](#kontrollnimekiri) ·
[Arenduspäevik](#arenduspäevik).

## Ülevaade

Laboris 3 ühendame roboti, jaama, Atomi ja kaameramooduli ühte
laborivõrku. Seejärel kavandame telefonile privaatse tee jaamani,
mõõdame ühenduse mõju juhtimisele ja kaamerapildile ning kontrollime,
kuidas süsteem käitub ühenduse katkemisel. Atomi lehele on kavas lisada
klapi ja UV LED-i seaded ning kohalikud testinupud.

| Osa | Roll Lab 3-s |
| --- | --- |
| Labori ruuter | Ühendab seadmed kohalikku võrku, jagab aadresse ja valib tee teistesse võrkudesse. Tulemüür piirab ühendusi. |
| Droplet | Internetis kättesaadav virtuaalserver, kuhu Lab 2-s paigaldati HTTPS-postkontor. Lab 3 plaanis vahendab droplet eraldi WireGuardi ühendusi. |
| WireGuard ja telefon | WireGuard loob krüpteeritud tunneli seadmete vahel. Telefon liitub oma võtmega ja kasutab katsel mobiilset andmesidet, et proovida jaama lehte väljastpoolt laborivõrku. |
| Jaam ja MG400 | Jaamaks on MacBook, kus jookseb jaama tarkvara ja kuvatakse kaamerapilti. MG400 on robot, mis täidab jaamast saadetud liikumiskäske. |
| AtomS3R | Ekraaniga mikrokontroller, mis küsib postkontorilt lubatud töid. Klapi ja UV juhtimine on kavandatud Atomi olemasolevale lehele. |
| Kaamerad | USB-lauakaamera peab näitama kogu tööala. XIAO tööriistakaamera on mõeldud otsiku lähivaateks. Mõlemat pilti kuvab plaani järgi jaam. |

Avalik HTTPS-postkontor on tööde tellimiseks. Privaatne VPN on
kavandatud volitatud ligipääsuks labori jaamale ja kaameravaatele.

## Praegune seis (05.12.2026)

- **Tarkvara.** Olemas on WireGuardi logija ja võrguühenduseta analüüs,
  klapi ja UV olekumudel ning alarmisündmuste puhver. Testid kasutavad
  sünteetilisi andmeid, asendatud käsuvastuseid ja loogilisi väljundeid.
- **Varasemad päriskatsed.** Lab 1-s joonistas MG400 tähti. Lab 2-s
  joonistas MG400 15.11 avaliku postkontori kaudu tähe A. Samal päeval
  kuvas jaam mõlema kaamera pilti ja Atom lõpetas mõlemad
  `display_image` tööd olekuga `done / local_display`.
  [Jaama sündmuslogi](../lab1/data/letter_events.csv) ·
  [Lab 2 seis](../lab2/README.md#praegune-seis-15112026) ·
  [Üldvaade](../lab2/docs/evidence/camera-table-2026-11-15.jpg) ·
  [Tööriistavaade](../lab2/docs/evidence/camera-tool-2026-11-15.jpg).
- **Ettevalmistus.** Aadressiplaani, marsruutide ja WireGuardi tööfailid,
  inventuurimall, ohutuskokkuleppe mustand ning mõõtemetoodika on olemas.
  Neljas mõõte-CSV-s on ainult päised. [Tööplaan](#tööplaan).
- **Lab 3 võrk.** ASUS on seadistatud ja tunnel dropletini taastub pärast
  ruuteri taaskäivitust. Jaamaks valitud MacBook sai võrgus
  `NarvaLab_5G` reserveeritud DHCP-aadressi
  `192.168.1.20/24`. ASUS ja avalik HTTPS olid kättesaadavad.
  [Jaama valik ja reservatsiooniplaan](docs/network_plan.md#macbook-jaamana-05122026).
  [Ruuteri seadistus](docs/network_plan.md#asus-e-seadistus-04122026) ·
  [WireGuardi kontrollid](docs/wireguard/README.md#asus-e-ja-dropleti-ühenduse-kontroll-04122026).
- **Järgmised katsed.** Dropleti ICMP-tee MacBookini on kinnitatud.
  Androidis avanesid mobiilse andmeside ja VPN-iga privaatne HTTPS-leht
  ja mõlemad näidisvood. VPN-ita jaama leht ei avanenud. Olemasolev Lab 1
  operaatorileht ja Lab 2 kaameraallikad on ühendatud [privaatse HTTPS-iga](docs/wireguard/README.md#privaatse-stationi-https).
  Mõlemad päriskaamerad annavad MacBookis kaadreid. Telefoni vaade ja
  mõõtmised on [kaamerakatses](docs/measurements.md#mõlemad-kaamerad-vpn-i-kaudu).
  Kinnita füüsilise juhtimise ohutus enne liikumist. Kohustuslik 48 tunni
  seire käivitatakse kodust Lab 3 lõpus. [Tööplaan](#tööplaan).

## Offline-ettevalmistus (29.11.2026)

| Osa | Valmis võrguühenduseta | Järgmine kinnitus |
|---|---|---|
| Võrk | ASUS RT-BE58U aadressikandidaadid ja DHCP reserveeringud, muudetav skeem ja SVG, kolm WG profiili ning eralduse ja tagasipöörde plaan. | Kattuvuste kontroll ning ASUS-e sissetulev marsruut ja tagasitee. [Aadressiplaan](docs/network_plan.md) · [WireGuard](docs/wireguard/README.md) |
| Jaam | Lab 2 kaameraleht, kaks näidisvoogu ja juhtimise paneel. Loopback vaikimisi, eraldi mTLS katserežiim. Brauseri näidistöö ja `StationAdapter` taasesitus läbivad sama SQLite'i lukku. | Telefoni, lähteaadressi ja liidese kontroll päris VPN-is. Päris kaamerad, ühine robotiühendus ja sõltumatu katkestuskaitse. [Jaam](private_station.py) · [Ohutus](docs/safety.md#jaama-simulatsioon-ja-füüsilise-juhtimise-värav) |
| Atom | Ühise püsivara eraldi Lab 3 BENCH, RAM-i seaded ja klapi näidisimpulss. UV simulatsioon ja alarmi vabastus toimivad ainult nupult. Sünteetiline DA3 JSONL. | Tehase flash'i varundus, eraldi Atomil stendikatse, kooskõlastatud käsuleping ja füüsiline ohutusahel. [Atomi leht](docs/atom_page.md) |

29.11 läbisid 23 seiretesti, 4 jaama testi ja 109 püsivara hostitesti.
Koostusid `atoms3r_lab3_bench`, `atoms3r_normal`, `atoms3r` ja
`atoms3r_health` esimeses offline-etapis. Jätkukontrollis läbisid
8 jaama testi ja 165 seotud Lab 2 testi. Loopbackil läbis mTLS
kliendisertifikaadi kontrolli. 390 px brauserivaates avanesid mõlemad
vood samalt aadressilt ja operaatori nupud mahtusid ekraanile.
DA3 täisimport, alarmi kõvera import ja kordusimport õnnestusid
sünteetilise C++ salvestisega. Päris katsetulemuste väljad on ootel.

### Kodune ettevalmistus seadmetega

1. Inventeeri ASUS, toide, adapter ja kaabel. Varunda seaded ning kontrolli
   LAN/WAN ja WireGuardi kandidaatvõrkude kattuvusi. Proovi esmalt ASUS-e
   LAN-i ning jaama DHCP reserveeringut ilma robotita. [Aadressiplaan](docs/network_plan.md).
2. Proovi volitatud eraldatud võrgus WireGuardi importi, sissetulevat
   marsruuti ja tagasiteed. Kinnita telefonis lähteaadress, sertifikaadid,
   mõlemad kaamerad, VPN-ita ligipääsukeeld ja reboot'i järel taastumine.
   Dropleti muudatus vajab eraldi luba. [Privaatne HTTPS](docs/wireguard/README.md#privaatse-stationi-https).
3. Tuvasta uus AtomS3R, tee tehase flash'i varukoopia ning kontrolli
   partition-tabelit. Alles seejärel otsusta BENCH-i laadimine. Hoia
   füüsilised täiturid lahti. [Atomi kontrolljärjestus](docs/atom_page.md#uus-atoms3r-kodusel-katsel).

### Labori kinnitused

1. Kinnita mõõtepaigutus, roboti algandmed, mõlema kaamera vaated ja
   kohaliku vastutaja ning meeskonna ohutuskokkulepe.
2. Kinnita ühise MG400 lüüsi omanik ja päris tagasiside. Ühenda Lab 1,
   Lab 2 ja CAD-i juhtimisteed sama lüüsi taha ning tõkesta kõrvalteed.
   Kontrolli enne kaugliikumist füüsilist hädastoppi, lauakaamera ja
   heartbeat'i kadu ning ohutut taastumist. Tee VPN-ita ligipääsu- ja
   marsruudikatse seisva robotiga. [Lab 4 lüüsi plaan](../lab4/docs/operator_lock.md).
3. Kinnita Andmehõivega elektrilised piirid, vooluta klapp ja sõltumatu
   UV väljalülitus. UV aktiveerimine toimub ainult kohapeal.
4. Kogu kinnitatud katses 30 + 30 vajutust, kaameramõõdikud ja kolme
   katkestuskatse tulemused. [Ohutus](docs/safety.md) ·
   [Mõõtemetoodika](docs/measurements.md).

Pärast seadistuse ja füüsiliste katsete lõpetamist tee [48 tunni lõppseire](#g-48-tunni-lõppseire) kodust.

## Tõendid ja tulemused

| Tõend | Tulemus ja selle ulatus | Kust vaadata |
| --- | --- | --- |
| WireGuardi logija ja analüüs | Kõik 23 Python-testi õnnestusid sünteetiliste ridade ja asendatud käsuvastustega. Testid katavad liidese ja marsruudi kontrolli, logi jätkamist ning puuduvaid andmeid. Lab 3 päris tunneliseire on ootel. | [Logija ja analüsaator](tools/tunnel_monitor.py) · [Testid](tests/test_tunnel_monitor.py) · [Metoodika](docs/measurements.md#tunneli-48-tunni-logi) |
| Klapi ja UV C++17 olekumudel | 19 hostitesti kontrollivad muu hulgas klapi ühe impulsi piirangut, UV kohalikku luba ja loogilise väljundi väljalülitumist. GPIO, relee, elektrilised tasemed ja tegelik väljalülitus ootavad kinnitust. | [Mudel](../lab2/firmware/src/core/actuator_model.cpp) · [Testid](../lab2/firmware/test/test_actuator_model/test_main.cpp) · [Integratsiooni seis](docs/atom_page.md#tarkvaramudel-ja-integratsiooni-seis) |
| Alarmisündmuste edastus | 13 hostitesti kontrollivad, et lühike häire jääb meelde, häirel on taimeri ees eelis ning vana seansi sündmus ei lõpeta uut toimingut. Päris katkestusrutiini (ISR) sidumine on ootel. | [Sündmuste puhver](../lab2/firmware/include/actuator_events.h) · [Testid](../lab2/firmware/test/test_actuator_events/test_main.cpp) |
| Varasem püsivara regressioon, 07.11.2026 | Päevikus on kirjas 104 läbitud native-testi ja kolm edukat PlatformIO koostet. Koostetulemus näitab, et projekt kompileerus. | [Arenduspäevik](#arenduspäevik) · [Platvormi seadistus](../lab2/firmware/platformio.ini) |
| Varasem Lab 2 päriskatse, 06.11.2026 | Ühe Atomi LCD näitas kaht pilti. Kohalik HTTP-testserver sai mõlemale tööle oleku `done / local_display`. | [LCD-katsete raport](../lab2/docs/display_image_evidence.md) |
| Füüsiliste mõõtmiste mallid | Latentsuse, kaamerate ja VPN-i mõõteridu veel pole. 17 280 on 48 tunni jooksul kavandatud 10-sekundiliste intervallide arv. | [Kohalik latentsus](data/latency_local.csv) · [VPN-latentsus](data/latency_vpn.csv) · [Kaamerad](data/camera_vpn_metrics.csv) · [Tunneli logi](data/tunnel_48h.csv) |

## Allikad ja tõendite piirid

[Ametliku ülesande täpne koopia](assignment-EST.md) vastab 25.10.2026
[õppejõu algallikale](https://github.com/KKallas/Narva-subjects/blob/main/EST/2026-27/Smart%20Solutions/Smart%20Solutions%20%5BLab%203%5D%20EST.md):
Git blob SHA `2d991551f8edd69751cf8a6940b77a6231e60d51`.
[Ametlik kokkuvõte](https://github.com/KKallas/Narva-subjects/blob/main/EST/2026-27/Smart%20Solutions/Smart%20Solutions%20%5BLabor%203%20kokkuv%C3%B5te%5D%20EST.md)
on abiallikas. Täielik ametlik ülesanne on varasemate plaanide suhtes ülimuslik.
Originaalkoopia ainepassi suhteline viide on säilitatud muutmata ja ei ole
selle repo kohalik faililink; siin navigeerimiseks kasuta allolevaid tööfailide
ning kontrollitud algallikate linke.

## Süsteemi arhitektuur

### Avalik HTTPS-postkontor

Brauser jätab HTTPS-i kaudu järjekorda lubatud töö. Atom küsib töid
korrapäraselt väljamineva HTTPS-päringuga. Robotitöö kavandatud rada läheb
Atomist kohaliku jaama kaudu MG400-ni. Avaliku teenuse roll piirdub
tööjärjekorra ja tulemustega. Lab 2 skeem näitab ka USB- ja kaameraühendusi.
[Skeem](../lab2/docs/system.svg) · [Muudetav draw.io fail](../lab2/docs/system.drawio).

```text
Kasutaja --HTTPS--> avalik postkontor <--väljaminev polling-- Atom
                                                             |
                                                        kohalik kanal
                                                             v
                                                           jaam --> MG400
```

### Privaatne WireGuardi tee (plaan)

Telefon ja ruuter algatavad kumbki dropleti poole oma WireGuardi ühenduse.
Telefon avab plaani järgi MacBooki privaatse HTTPS-lehe. MG400 on
kavandatud ASUS-e LAN-porti ja AtomS3R ASUS-e Wi-Fi võrku. MacBook
kasutab olemasolevaid kaameraallikaid.

```text
Telefon --WireGuard--> droplet <--WireGuard-- ASUS
                                              |
                                              +-- LAN: MG400
                                              +-- Wi-Fi: AtomS3R
                                              +-- Wi-Fi: MacBook (jaam)
                                                           +-- USB lauakaamera
                                                           +-- XIAO (kohalik HTTP või USB)
```

Tegelik aadressiplaan ja lubatud teed on TODO. Kui ruuter WireGuardi ei
toeta, lubab õppejõud varuvariandina tunneli jaamas lõpetada. Igal tunneli
osalejal ehk peer'il on oma võtmepaar. `AllowedIPs` seob sihtvõrgud
peer'iga ja piirab temalt vastu võetavaid lähteaadresse. Ligipääsu
piiravad lisaks tulemüür ja teenuse autentimine.
Avaliku postkontori väljund on piiratud loopback'iga. Jaama marsruudi
lisamisel tuleb kinnitada, et eraldus püsib. [WireGuardi plaan](docs/wireguard/README.md#ligipääs-ja-tulemüür).

**KAARDISTA ISE — eesmärk nii, nagu ta tegelikult välja tuli.**

TODO — täita pärast meeskonna tegelikke otsuseid ja katseid.

## Kontrollnimekiri

Järgmised 17 punkti on ametlikust ülesandest sõna-sõnalt ja samas järjekorras.
Dokumentatsiooni sünkroonimine ei täida neid kriteeriume.

- [x] Aadressiplaan paberil ja draw.io-s: iga seade, aadress, alamvõrk, kes aadressi andis.
- [ ] Ruuter seadistatud: robot, jaam, Atom ja kaameramoodul on tema võrgus ja saavad iga kord sama aadressi. Ruuteri vaikimisi parool on vahetatud.
- [ ] Labori 1 ja 2 asjad töötavad uues võrgus edasi: jaam liigutab robotit, Atom käib postkontoris ja sõnum paneb roboti tööle, kaamerad on jaama lehel.
- [ ] Ruutimistabel loetud jaamas ja ruuteris, iga rea kohta üks lause. Kolm teekonda ennustatud ja siis mõõdetud.
- [x] NAT nähtud: mis aadressi pealt droplet sind näeb, ja miks see ei ole su jaama aadress.
- [x] Tunnel üleval ruuteri ja dropleti vahel. Tuleb pärast ruuteri taaskäivitust ise tagasi.
- [ ] Telefon on tunnelis: jaama leht avaneb telefonist, mille WiFi on välja lülitatud, ja nupud liigutavad robotit.
- [ ] Ilma tunnelita ei pääse jaamani ega robotini väljast keegi. Kontrollitud väljast.
- [x] Üks marsruut meelega katki tehtud: ennustus, mis lakkab töötamast, ja mis päriselt lakkas.
- [ ] Latentsus mõõdetud: 30 vajutust labori võrgus ja 30 läbi tunneli.
- [x] Mõlemad kaamerad läbi tunneli: viide, kaadrisagedus, ribalaius.
- [ ] Ühenduse katkemine keset liigutust otsustatud, tehtud ja kolm korda läbi proovitud.
- [ ] Tunneli logi 48 tundi dropleti poolt, katkestused üles loetud.
- [ ] Labori 2 ohutuskokkulepe otsejuhtimise jaoks täiendatud ja kõigil meeskonnaliikmetel loetud.
- [ ] Klapi ja UV LED-i seaded ja testinupud Atomi lehel, `docs/atom_page.md` uuendatud.
- [x] Tellimus 06.11 failis `docs/bom.md`.
- [ ] Repo ja arenduspäevik täidetud, tag `smart-solutions-lab3`.

**Seis 06.12.2026.** Punkt 6 on täidetud: tunnel taastus kasutaja vaatluse
järgi hiljemalt 138 sekundiga. Punkt 11 on täidetud: mõlema VPN-kaamera
viide, kaadrisagedus ja ribalaius on [mõõdetud ja võrreldud](docs/measurements.md#mõlemad-kaamerad-vpn-i-kaudu).
MacBook ja Atom said ASUS-elt reserveeritud aadressid. Atom tegi edukalt
HTTPS-pollingut. Punkt 5 on täidetud: Caddy nägi avalikku lähteaadressi
ja ASUS-e conntrack kinnitas LAN–WAN lähte-NAT-i eri ühenduses.
[Ühenduskirje ja NAT-i seletus](docs/routing.md#asus-e-conntrack-06122026).
Telefonis avanes Hub mobiilse
andmeside ja VPN-iga. VPN-ita jäi jaama leht suletuks. MG400 käsuraja
ja katsed kinnitame [laboris](#allesjäänud-kohustuslikud-katsed).
Punkt 9 on täidetud: [katkine marsruut ja taastamine](docs/routing.md#katse-ja-taastamine-06122026)
vastasid ennustusele. Punkt 13 jääb [lõppseireks](#g-48-tunni-lõppseire).
Punkt 1 on täidetud, sest aadressiplaan on paberil ja draw.io-s.
MG400 ühendus ASUS-e LAN-i ootab stendi kokkupanekut (punkt 2).
[Paberjoonis](docs/network_plan.md#paberil-aadressiplaan-06122026)
· [ASUS-e seadetõendid](docs/network_plan.md#asus-e-seadistuse-tõendid-06122026).

**KAARDISTA ISE — kuupäevad ja sinu enda sammud.**

04.12.2026 tulemused on [arenduspäevikus](#arenduspäevik).

## Tööplaan

Punktinumbrid viitavad [ametliku kontrollnimekirja](#kontrollnimekiri)
järjekorrale. Kasuta etappe töö korraldamiseks ja tõendite leidmiseks.
Punktid 1, 5, 6, 9, 11 ja 16 on täidetud. Ülejäänud tööde järjestus on [allpool](#allesjäänud-kohustuslikud-katsed).

### A. Inventuur ja aadressiplaan

- **Eeldus ja alus (punktid 1, 16).** Vaja on õppejõu ruuterit,
  admin-ligipääsu, labori võrgupesa ja seadmete loendit. Alusta olemasoleva
  aadressi- ja inventuurimalli põhjal.
- **Järgmine töö.** Kinnita MG400 ühendus ASUS-e LAN-i pärast
  stendi kokkupanekut. Roboti staatilise aadressi säilitamise otsus
  on kirjas [aadressiplaanis](docs/network_plan.md#mg400-asus-e-lan-is).
- **Tõend ja failid.** Aadressiplaanis on paberjoonise foto ning
  muudetav draw.io skeem. Punkt 16 on täidetud, sest võrgu jaoks
  pole vaja osi juurde tellida.
  [Aadressiplaan](docs/network_plan.md) · [BOM ja tellimisotsus](docs/bom.md#tellimisotsus).

### B. Ruuter, marsruudid ja NAT

- **Eeldus ja alus (punktid 2–5).** Vajalikud on kinnitatud aadressiplaan
  ja ruuteri ligipääs. Jaama ning ruuteri tabelite jaoks on väljad olemas.
- **Järgmine töö.** MacBooki Wi-Fi ühendus, DHCP-aadress ja vaikelüüs
  on kinnitatud. Seadista ülejäänud püsivad
  aadressid kinnitatud plaani järgi. Kontrolli Lab 1 ja 2 töövooge uues
  võrgus ohutuskokkuleppe järgi. Ennusta jaama teed robotini, dropletini
  ja internetti ning võrdle ennustusi vaatlustega.
- **Tõend ja failid.** Salvesta saladusteta ruuteriseadistus, mõlema
  ruutimistabeli seletused ja kolm ennustust koos mõõtetulemusega.
  NAT-i tõendid on Caddy vaatlus ja ASUS-e conntrack-kirje.
  [Aadressiplaan](docs/network_plan.md) ·
  [Ruutimine ja NAT](docs/routing.md).

### C. WireGuard ja võrgu eraldus

- **Eeldus ja alus (punktid 6–9).** Vaja on kinnitatud tunneli
  lõpp-punkte ja volitatud ligipääsu. WireGuardi plaanis on peer'ide
  rollid ning lubatud teede kontrolli väljad.
- **Järgmine töö.** Kinnita jaama marsruut ja tagasitee, jaama
  ligipääsupiir ning postkontori eralduse püsimine. Kontrolli ligipääsu
  väljast ilma tunnelita. Tahtliku marsruudikatse tulemus ja taastamine
  on kirjas [katsetõendites](docs/routing.md#katse-ja-taastamine-06122026).
  Telefoni liikumiskatse eeldused on etapis D.
- **Tõend ja failid.** Lisa võtmeteta tunneli skeem ja seadistuse ülevaade,
  taastumisaeg, välise ligipääsu kontroll ning marsruudikatse tulemus.
  Ligipääse ja taastamist saab kavandada võrguühenduseta. Katseteks on
  vaja ruuterit, dropletit ning telefoni mobiilset andmesidet.
  [WireGuardi plaan](docs/wireguard/README.md#tulevased-kontrollid) ·
  [Marsruudikatse](docs/routing.md#tahtlikult-katkine-marsruut).

### D. Jaama leht ja kaamerapildi ohutus

- **Eeldus ja alus (punktid 3, 7, 11, 14).** Lab 2-s on jaama leht ja
  kaameratestid näidisvoogudega. Vaja on kaitstud jaamavaadet, kogu
  tööala näitavat kaamerat ja meeskonna ohutuskokkulepet.
- **Järgmine töö.** Käivita Denysi Lab 1 operaatorileht kaitstud
  [VPN-režiimis](docs/wireguard/README.md#privaatse-stationi-https).
  Kontrolli kohapeal mõlema päriskaamera pilti ja vaatevälja Lab 2
  allikatega. Enne kaugliikumist rakenda ja kontrolli
  katkestuskäitumist kohapeal. Süsteem peab ühenduse kadumisel jõudma kokkulepitud
  ohutusse olekusse. Kaugjuhtimine eeldab isiklikku volitust
  ja kohaliku vastutaja luba. Liikumiskatsel peab vastutaja nägema kogu
  tööala ning ulatuma füüsilise hädastopini. Iga liige kinnitab
  kokkuleppe ise.
- **Tõend ja failid.** Lisa jaamavaate ja ligipääsu tõendid, mõlema kaamera
  vaate kinnitused ning meeskonna nõusolekud. Mõõdud kogutakse etapis E.
  Plaani saab lugeda võrguühenduseta, vaate ja juhtimise kontroll toimub
  laboris. [Kaameraplaan](../lab2/docs/cameras.md#labori-kontrolliplaan) ·
  [WireGuardi kontrollid](docs/wireguard/README.md#tulevased-kontrollid) ·
  [Ohutuskokkulepe](docs/safety.md#otsejuhtimise-eeltingimused).

### E. Latentsus, kaamerad ja katkestuskatsed

- **Eeldus ja alus (punktid 10–12).** Olemas on mõõtemetoodika ja
  CSV-päised. Mõõtmiseks on vaja toimivat tunnelit,
  võrreldavaid katsetingimusi ning kohapeal kinnitatud ohutut
  katkestuskäitumist.
- **Järgmine töö.** Mõõda 30 vajutust kohalikus võrgus ja 30 läbi tunneli
  ning võrdle kummagi seeria keskmist ja maksimumi. Mõõda mõlema kaamera
  viidet, kaadrisagedust ja ribalaiust. Pärast kohalikku ohutuskontrolli
  dokumenteeri kolm katkestuskatset koos taastumisega.
- **Tõend ja failid.** Salvesta tingimused, ajabaas ja toortõendid koos
  mõõteridadega. Katkestuskatsete käitumine ja taastamine lähevad
  ohutuskokkuleppesse. Mõõteridade kogumine vajab laborit.
  [Metoodika](docs/measurements.md) · [Kohalik latentsus](data/latency_local.csv) ·
  [VPN-latentsus](data/latency_vpn.csv) · [Kaamerad](data/camera_vpn_metrics.csv) ·
  [Katkestuskatsed](docs/safety.md#vpn-i-kadumine-liikumisel).

### F. Atomi klapi- ja UV-liides

- **Eeldus ja alus (punktid 14–15).** Olemas on C++ olekumudel,
  sündmuste puhver ja Atomi lehe plaan. Andmehõivega tuleb kokku leppida
  käsud, vahemikud ja elektriline liides. Tööriista katsed eeldavad
  kontrollitud sobivust ja nelja flantsinihet.
- **Järgmine töö.** NORMAL-is on DA3 klapitaimer ning UV ja alarmi liides.
  Väljundid ootavad elektriliste parameetrite kinnitamist.
  Kooskõlasta Andmehõivega ja kontrolli
  laboris GPIO, relee, ISR ja LED-draiver. Kinnita süstlaharu ohutu vooluta olek,
  UV sõltumatu blokeering ja automaatne kustumine ka ühenduse kadumisel.
  UV aktiveerimine on kohalik, 405 nm kaitseprillidega ja läbipaistmatu
  katte all.
- **Tõend ja failid.** Dokumenteeri Atomi lehel kinnitatud käsuleping ja
  katsete tulemused ning lisa viited püsivarale ja mõõtetõenditele.
  Mudeli hostitestid sobivad võrguühenduseta. Elektrilised,
  pneumaatilised ja UV kontrollid vajavad kohapealset riistvara.
  [Atomi lehe plaan](docs/atom_page.md) · [UV ja süstlaharu](docs/safety.md#uv-ja-süstlaharu) ·
  [Seotud kursused](#vajalikud-sisendid-varasematest-laboritest).

### G. 48 tunni lõppseire

- **Eeldus (punkt 13).** Õppejõu Kaspar Kallase 04.12.2026 suulise
  täpsustuse järgi toimub kohustuslik seire Lab 3 lõpus, pärast
  seadistuse lõpetamist ja füüsilisi katseid. Käivita seire kodust
  kaugühenduse kaudu. Mõõtmised teeb droplet.
- **Järjekord.** Kinnita jaama VPN-i marsruut ja tagasitee.
  Lõpeta ligipääsu-, ohutus- ja füüsilised katsed, sealhulgas Atomi
  klapi ja UV katsed. Vali eraldi pidevalt kättesaadav seiresiht,
  kinnita selle ICMP-vastus läbi VPN-i ning käivita
  olemasolev logija. Droplet saadab iga 10 sekundi järel ühe pingi
  läbi tunneli 48 tunni jooksul.
- **Tõend ja failid.** Säilita 48 tunni CSV, arvuta katkestuste arv,
  kestused, kättesaadavus ja andmekatvus. Seiret pole käivitatud.
  [Käivitusjuhend](docs/wireguard/README.md#48-tunni-seire-pärast-loa-saamist) ·
  [Metoodika](docs/measurements.md#tunneli-48-tunni-logi) ·
  [Tunneli logi](data/tunnel_48h.csv).

Punkti 17 jaoks kogu tööfailid ja päris töö kuupäevaga päevikukanded.
Esitamise tag kuulub lõplikule esitamisele.

## Allesjäänud kohustuslikud katsed

1. **Võrk ja kohalik töövoog (2–4).** Kinnita laboris MG400 staatiline
   aadress ja MacBooki tee robotini. Uuenda skeemil ühenduse olekut.
   Kinnita koos
   õppejõuga USB-kaamera käsitlus aadressinõudes. Näita kohalikku jaama
   pärisliikumist ja ühte kontrollitud Lab 2 postkontori tööd uues võrgus.
   Jaama ja ASUS-e tabelid ning kaks avalikku jälitust on [valmis](docs/routing.md).
2. **Ohutus ja telefoni ligipääs (7–8, 14).** Kõik liikmed loevad ja
   kinnitavad [ohutuskokkuleppe](docs/safety.md#meeskonna-kinnitused).
   Enne Real-i kinnita tööriista ohutu Z ja lauakaamera vaade ning määra
   inimene hädastopi juurde. Proovi telefoni kaudu ohutut liikumist ja
   kontrolli, et robot oleks väljast VPN-ita kättesaamatu.
3. **Liikumise mõõtmine ja katkestused (10, 12).** Kasuta sama ohutut
   liigutust 30 kohalikus ja 30 VPN-i katses ning arvuta kummagi seeria
   keskmine ja maksimum. Tee kolm eraldi VPN-i katkestust liikumise ajal,
   kinnita seiskumine ja uue kohaliku loa vajadus ning säilita tõend.
   [Mõõtmine](docs/measurements.md#juhtimislatentsus) ·
   [Katkestuskatse](docs/measurements.md#vpn-i-kadumine-liikumise-ajal).
4. **Klapp ja UV (15).** Kinnita ühine Andmehõive elektri- ja ohutusliides
   ning alles siis laadi loaga NORMAL-i versioon. Kontrolli Atomi lehe
   kohalikku kinnitust, päris klapi üht impulssi ja vooluta olekut. Kinnita
   UV kestuse füüsiline ülempiir, sõltumatu blokeering ja LED-i kustumine
   pärast võrgu või brauseri katkestust. [Atomi leht](docs/atom_page.md).
5. **Lõppseire (13).** Pärast laborikatseid kinnita püsiv ICMP-siht ja
   käivita kodust dropletil 48 tunni seire (üks proov iga 10 sekundi järel).
   Salvesta CSV, katkestused, kättesaadavus ja pikim katkestus.
   [Seirejuhend](docs/wireguard/README.md#48-tunni-seire-pärast-loa-saamist).

Lõplik esitamise tag (17) kinnitatakse pärast kohustuslike punktide täitmist.

## Kiirstart ilma riistvarata

Ava macOS-is või Linuxis terminal repo juurkaustas. Järgmised käsud
kasutavad Python 3 standardteeki. Testid kasutavad ajutisi faile ja
asendatud võrguvastuseid. Analüsaator avab CSV ainult lugemiseks.

```sh
cd smart-solutions/lab3
python3 -B -m unittest discover -s tests -v
python3 -B tools/tunnel_monitor.py analyze \
  --log data/tunnel_48h.csv --start 2026-01-01T00:00:00Z
```

Esimene käsk pärast kausta vahetamist käivitab 23 testi. Vaata näiteks,
kuidas test käsitleb kadunud marsruuti teadmata olekuna ja kuidas logija
väldib pärast taaskäivitust kordusmõõtmist. Teises käsus on algusaeg
näidis. Päisereaga mall annab `expected_checks: 17280`,
`recorded_checks: 0`, `missing_intervals: 17280` ja
`known_availability_percent: null`. Kättesaadavuse arvutamiseks
puuduvad vaatlused. [Testid](tests/test_tunnel_monitor.py) ·
[Analüüsi metoodika](docs/measurements.md#tunneli-48-tunni-logi).

Klapi ja UV osa saad näidata mudeli ja testide järgi.
PlatformIO hostitestide käsk ning projekti eeldused on Lab 2 juhendis.
[Hostitestide juhend](../lab2/firmware/README.md#ehitus-ja-hostitestid) ·
[Mudel](../lab2/firmware/src/core/actuator_model.cpp).

#### Windows PowerShell

Käivita Lab 3 kaustast. Pythoni testidele vajalikud Flaski ja kaamera
teegid paigaldatakse olemasolevatest Lab 1/2 sõltuvusfailidest.

```powershell
py -m venv ..\..\.venv
..\..\.venv\Scripts\python.exe -m pip install -r ..\lab1\src\requirements.txt -r ..\lab2\server\requirements-dev.txt platformio==6.2.0
$env:PYTHONPATH = "..\lab2;..\lab1\src"
..\..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
..\..\.venv\Scripts\python.exe -B -m unittest discover -s tests_station -v
Remove-Item Env:PYTHONPATH
```

Lab 2 püsivara native-testid vajavad lisaks PlatformIO-le Windowsis
PATH-is olevat GCC/G++ tööriistaahelat (näiteks MSYS2 UCRT64 või WinLibs POSIX/UCRT).
Kontrolli `Get-Command gcc,g++` abil ja käivita Lab 2 firmware kaustast:

```powershell
..\..\..\.venv\Scripts\python.exe -m platformio test -e native
```

Native-testid on hosti tarkvaratestid; need ei laadi püsivara Atomile ega
tõenda GPIO, klapi või UV riistvara käitumist.

### Privaatse jaama näidis

Käivita Lab 3 kaustast Pythoniga, milles on Lab 2 Flaski sõltuvused.
Loo privaatne ajutine andmebaas. Terminal küsib eraldi operaatori ja
vaatleja parooli. Leht avaneb ainult selle arvuti loopbackil.

```sh
PYTHONPATH=../lab2:../lab1/src python -B -m unittest discover -s tests_station -v
lab3_demo=$(mktemp -d)
PYTHONPATH=../lab2 python -B private_station.py --db "$lab3_demo/mock.sqlite3"
```

Ava `http://127.0.0.1:5003/` ja logi sisse kui `operator`. Terminalis
kasuta `recover FENCE` näidisseisu avamiseks. Võta brauseris juhtimine,
vaata terminalis `status` ning anna `permit JOB`. Käivita A-näidistöö
viie sekundi jooksul. Katkestuse katses sulge aktiivne brauseriseanss
ja vaata pärast 10 sekundi möödumist olekut `UNCERTAIN`. Uus töö
eeldab kohalikku taastamist ja luba. `viewer` näeb pilte ja olekut.
Postkontori rajaks kasuta jaama terminali käsku `postkontor JSON`, kus
JSON on Lab 2 StationAdapteri lubatud sõnum. Ava töö `permit JOB` abil
ja anna viie sekundi jooksul `dispatch JOB`. Näidistöö reserveeringu
ajal tõrjub lüüs teise raja. Leht kasutab Lab 2 kaameravaadet ja mõlemad
vood tulevad jaamaga samalt aadressilt. [Jaama testid](tests_station/test_private_station.py)
· [Adapteri sõnumid](../lab2/src/models.py) · [Privaatse VPN-i režiim](docs/wireguard/README.md#privaatse-stationi-https).

## Kaitsmise juhend

19.11.2026 kaitsmiseks valmista ette seitsmeminutiline ülevaade, mida
saab esitada ka ilma tunneli ja MG400-ta. Õppejõu 15-minutilise kaitsmise
kirjeldus sisaldab ka päriskatseid. Ava enne esitlust README,
ruutimisplaan ja terminal. [Ametlik kaitsmine](assignment-EST.md#kaitsmine).

| Aeg | Mida näidata ja öelda |
| --- | --- |
| 0:00–1:00 | Näita [arhitektuuri](#süsteemi-arhitektuur). Selgita, kuidas Atom küsib avalikust järjekorrast töid ja kuidas telefon kasutaks eraldi privaatset teed jaama lehele. |
| 1:00–2:00 | Ava [aadressiplaan](docs/network_plan.md) ja [teekonnad](docs/routing.md#teekondade-ennustus-ja-mõõtmine). Osuta LAN/WAN piirile ning selgita ühe kavandatud teekonna ennustust ja tulevast tõendit. |
| 2:00–3:00 | Ava [WireGuardi plaan](docs/wireguard/README.md). Näita telefoni, ruuteri ja dropleti rolle. Põhjenda minimaalseid lubatud teid ning postkontori eraldamist tunnelist. |
| 3:00–4:30 | Käivita [kiirstardi](#kiirstart-ilma-riistvarata) testid ja analüüs. Näita 23 testi kokkuvõtet, 17 280 oodatud intervalli, nulli logirida ja määramata kättesaadavust. |
| 4:30–5:30 | Ava [Atomi lehe plaan](docs/atom_page.md#tarkvaramudel-ja-integratsiooni-seis). Selgita ühe impulsi piirangut, UV kohalikku luba, alarmilukku ja puhvri rolli. Osuta [tarkvaratõenditele](#tõendid-ja-tulemused). |
| 5:30–6:30 | Ava [mõõtemetoodika](docs/measurements.md) ja [ohutuseeldused](docs/safety.md#otsejuhtimise-eeltingimused). Nimeta päris võrgu-, kaamera-, liikumis- ja väljundikatsed, mille tõendid on veel puudu. |
| 6:30–7:00 | Näita [kontrollnimekirja](#kontrollnimekiri) ja [päevikut](#arenduspäevik). Järjesta järgmised katsed [tööplaani](#tööplaan) järgi, alustades inventuurist ja kohalikest kontrollidest. |

## Vajalikud sisendid varasematest laboritest

### Smart Solutions Lab 2

Kontrollitud lähteallikad: [README](../lab2/README.md),
[kaamerad](../lab2/docs/cameras.md) ja [ohutuskokkulepe](../lab2/docs/safety.md).

- Tarkvaraalus sisaldab Flask/SQLite postkontorit, lubatud `letter` ja
  `pick_place` töid, Atomi pollingut, station-adapterit ning USB/XIAO
  kaameraserverit. `pick_place` executor on mock.
- Lab 2 avaliku ahela kolm Wi-Fi katkestust lasid kohapeal vastuvõetud
  tähtedel lõpuni joosta. Lab 3 eraldi otsejuhtimise katkestuskatse on
  ootel. [Lab 2 katkestuse video](../lab2/docs/evidence/connection-loss-letter-c-2026-11-15.mp4).
- Postkontori 30 + 30 katse keskmised olid 4,6 s ja 6,7 s vastavalt
  1 s ja 10 s polling'ule. Kohalik kahe kaameraga katse andis
  keskmiseks 247 ms ja maksimumiks 257 ms. Kaamera ja juhtimise katsed
  kasutasid Lab 2 meetodeid. [1 s CSV](../lab2/docs/latency_poll_fast.csv) ·
  [10 s CSV](../lab2/docs/latency_poll_slow.csv) ·
  [Kohalik juhtimine](../lab2/docs/control_latency_cameras.csv) ·
  [Kaameramõõdikud](../lab2/docs/camera_metrics.csv).
- 15.11 töötasid Verbatimi USB lauakaamera ja XIAO USB-jada
  tööriistakaamera kohalikul lehel. Taaskasuta seda vaadet.
  Hubi kaamerapaneel annab eeskuju samalt aadressilt laadimiseks.
  Hubi brauseri veebikaamera loeb brauseri enda kaamerat, seega
  telefoni vaade kasutab jaama kaameraserveri vooge.
  [Lab 2 kaamerakatsed](../lab2/README.md#3-kaamerad-ja-atomi-leht) ·
  [MG400 Station Hub](https://github.com/Dennel04/3d-printing-course/tree/main/3d-print/hub).

### Andmehõive Lab 3

[Kontrollitud dokumentatsioon, commit 74764e6](https://github.com/Dennel04/data-acquisition-course/blob/74764e6dc8a83f868b90862edb48158d3619b595/data-acquisition/lab3/README.md):
`pump → Y1 → iminapp / 3/2 klapp → süstal`.
Napp jääb otse pumba harusse. Klapp juhib ainult süstlaharu: voolu all pump
süstlasse, vooluta pump lahutatud ja süstal atmosfääri. See ei ole pumba
ümberlüliti napa ning süstla vahel. Tööjärjekord on
**doseerimine → klaasi tõstmine → kõvendamine → väljund**.

Enne Atomi lehe ja riistvara ühendamist tuleb kooskõlastada klapi ja UV
LED-i käsud, vahemikud, riistvaraliides, ohutuskäitumine ning sündmuste
vorming. JSON-käsud on näited. Ühine C++ mudel ja testide ulatus on
kirjeldatud [Andmehõive püsivaraplaanis](https://github.com/Dennel04/data-acquisition-course/blob/b4b6a08aafc643e2345c66a2168da18e135640b3/data-acquisition/lab3/src/README.md#olemasolev-tarkvaramudel).
**TODO — füüsiline teostus ja liidese kokkulepe pole veel kinnitatud.**

### 3D printimise Lab 3

[Kontrollitud dokumentatsioon, commit 6068053](https://github.com/Dennel04/3d-printing-course/blob/6068053f90d09fa301889ee4476e139a78dd82ad/3d-print/lab3/README.md):
ühine tööriist iminapa, süstla, UV-lambi ja kaameraga; sama Y-pneumaatika ning
musta katte all kõvendamine. Vajalikud on neli kontrollitud flantsinihet:
iminapp, süstla otsik, UV-laigu keskpunkt ja kaamera pildi keskpunkt.
Uue tööriistaga õpetatakse/kontrollitakse punktid uuesti.
**TODO — uus tööriist, neli nihet ja füüsiline sobivus pole veel kinnitatud.**

## Tööfailid

- [Aadressiplaan](docs/network_plan.md) — LAN/WAN, seadmed ja tõendite allikad.
- [Ruutimine ja NAT](docs/routing.md) — tabelid, ennustused ning päris tulemuste väljad.
- [WireGuardi plaan](docs/wireguard/README.md) — peer'id, lubatud teed ja tulevased kontrollid.
- [Ohutuskokkulepe](docs/safety.md) — otsejuhtimine, katkestused ja UV.
- [Atomi leht](docs/atom_page.md) — olemasoleva lehe klapi/LED-i seaded ja testid.
- [BOM](docs/bom.md) — inventuur ja põhjendatud tellimisvajadus.
- [Mõõtemetoodika](docs/measurements.md) — ühikud, ajabaas ja analüüsi plaan.
- [Kohalik latentsus](data/latency_local.csv) ja [VPN-latentsus](data/latency_vpn.csv).
- [VPN-kaamerad](data/camera_vpn_metrics.csv) ja [48 tunni tunneli logi](data/tunnel_48h.csv).

### Arenduspäevik

**KAARDISTA ISE — päevik.** Üks sissekanne iga töösessiooni kohta, kirjutatud nii, et inimene, kes kohal ei olnud, saab aru. Sissekandeid lisatakse, mitte ei muudeta.

**PP.KK.AA — kes olid kohal**
* Tegime:
* Juhtus (numbrid):
* Otsustasime, ja miks:
* Lahti järgmiseks korraks:

**12.10.26 — Nikita**
* Tegime: valmistasime ette tulevase Labori 3 kaustastruktuuri, salvestasime õppejõu ametliku ülesande muutmata kujul ning koostasime README, dokumentatsiooni ja andmete mallid. Füüsilisi katseid ei tehtud; ruuterit, VPN-i, dropletit, MG400-t ega Atomi riistvara ei kasutatud.
* Juhtus (numbrid): valmis 4 ainult päisega CSV-malli. Ülesande ametlik väljaandmiskuupäev on 28.10.26, tellimise tähtaeg 06.11.26 ja esimene kaitsmine 17.11.26; need on ajakava, mitte katsetulemused.
* Otsustasime, ja miks: IP-aadresse, ruute, võtmeid ega mõõtetulemusi ei täideta enne päris süsteemi kontrollimist, et ettevalmistust ei esitletaks tehtud laborina.
* Lahti järgmiseks korraks: lõpetada kõigepealt Labor 2 ning alustada Labor 3 tööd alles siis, kui selle sõltuvused on päriselt saadaval.

**25.10.2026 — dokumentatsiooni sünkroonimine; osalejad teadmata**

* Tegime: kontrollisime ametlikku ülesannet ja kokkuvõtet ning seotud Andmehõive ja 3D printimise Lab 3 avaldatud dokumente; uuendasime ainult Lab 3 dokumentatsiooni ja juurkausta juhiseid.
* Juhtus (numbrid): ametliku ülesande blob SHA on `2d991551f8edd69751cf8a6940b77a6231e60d51`; 17 kontrollpunkti kopeeriti sõna-sõnalt ja kõik jäid lahti. Esimene kaitsmine on nüüd 19.11.2026; tellimise tähtaeg on 06.11.2026. Need on allika ja ajakava andmed, mitte mõõtmised.
* Otsustasime, ja miks: klapp juhib süstlaharu ning tühjendab selle vooluta atmosfääri; UV kasutamine on ainult kohalik, läbipaistmatu katte all ja Atomi taimeriga. Aadressid, AllowedIPs, ohutu katkestuskäitumise teostus ja kõik päris tulemused jäävad TODO.
* Tegelik tulemus: dokumentaalne ettevalmistus. Füüsilist sessiooni, riistvara koostamist, võrgu seadistamist, firmware laadimist ega mõõtmisi ei toimunud; ruuterit, tunnelit, dropletit, MG400-t, klappi ja LED-i ei katsetatud. Varasem päevikukanne säilitati muutmata; selle 17.11 kuupäev kajastab toonast ülesannet.
* Lahti järgmiseks korraks: kontrollida Lab 2 sõltuvusi, ruuteri mudelit ja inventuuri; kooskõlastada riistvaraliides, otsejuhtimise ohutus ning neli tööriistanihet enne päris Lab 3 tööd.

**07.11.2026: Step 1, klapi ja UV ohutusmudel**

* Tegime: lisasime Lab 2 PlatformIO projekti C++17 olekumudeli klapi, UV ja alarmiluku jaoks. Mudel nõuab enne väljundi lubamist ühekordset taimerit. UV käivitamiseks ja alarmiluku vabastamiseks on vaja uut kohalikku kinnitust.
* Kontroll: pärast operatsiooni-ID käsitluse täpsustamist läbisid 19 mudelitesti. In-place lähtestus säilitab viimase aktsepteeritud ID; uue käivituse pakettide eristamine jääb tulevase USB-adapteri ülesandeks.
* Järgmine samm: kinnitada GPIO-d, elektrilised tasemed ja sõltumatu UV-blokeering. Mudel ei juhi füüsilisi väljundeid. [Step 1 ja Step 2B commit](https://github.com/Dennel04/smart-solutions-course/commit/5fc4fbf76653ef1a0e92037cb38ebd10012faf00).

**07.11.2026: Step 2B, sündmuste edastuse simulatsioon**

* Tegime: lisasime sündmuste puhvri, mis säilitab lühikese komparaatorihäire ja edastab selle mudelile enne taimeri aegumise teadet. Kontrollime seansi- ja operatsiooni-ID-d, et eelmise käivituse või toimingu teade ei lõpetaks uut toimingut.
* Kontroll: läbisid 13 sündmuste testi ja kõik 104 native-testi. PlatformIO koosted `atoms3r_normal`, `atoms3r` ja `atoms3r_health` õnnestusid.
* Järgmine samm: lahendada sündmuste ohutu üleandmine katkestusrutiinist ja kontrollida väljundi füüsilist väljalülitust. Simulatsioon ei kasuta päris GPIO-d ega taimerikatkestusi.

**07.11.2026: Step 3A, WireGuardi logimise ettevalmistus**

* Tegime: lisasime 48 tunni tunneli logija ja võrguühenduseta analüüsi. Pärast ülevaatust lisasime WireGuardi liidese ja marsruudi kontrolli ning 48 tunni akna valideerimise. Logija salvestab alustatud kontrolli tähise enne päringut, et taaskäivitus ei kordaks sama kontrolli. Puuduv või teadmata tulemus ei lähe arvesse katkestusena.
* Kontroll: läbisid 23 Python-testi sünteetiliste andmete ja asendatud käsuvastustega. 17 280 on 10-sekundiliste kontrollivahemike kavandatud arv. Ametlik CSV jäi ainult päisega. [Step 3A commit](https://github.com/Dennel04/smart-solutions-course/commit/f13f2d8ba6df99e16f3ffaad3ff75376e6e3ad4b).
* Järgmine samm: kooskõlastada siht, liides ja mõõteaken enne päris seiret. Dropletil logijat ei käivitanud ning VPN-i ega riistvara ei katsetanud.

**07.11.2026, dokumentatsiooni sünkroonimine**

Codex võrdles lähtekoodi, teste, avaldatud commit'e ja Andmehõive Lab 3
kirjeldust. Codex täpsustas Atomi lehe plaanis, mõõtemetoodikas ja README-s
mudeli, sündmuste puhvri ja VPN-logija seisu ning testide ulatust.
Mõlema viidatud commiti autoriks on GitHubis märgitud `Nikikikl`.
Riistvara integreerimine ja päris VPN-seire on TODO.

**29.11.2026, võrguühenduseta ettevalmistus**

Codex lisas ASUS-e ja WireGuardi kandidaatplaani, Lab 2 komponentidel
põhineva jaama simulatsiooni ning ühise Atomi püsivara Lab 3 BENCH-i.
Tõenditeks on kohalikud testid ja koosted. Seadmete tuvastus ja varundus,
VPN, füüsiline ohutusahel ning laborimõõtmised on ootel.

**29.11.2026, jaama ligipääsu ja mock-lüüsi jätkukontroll**

Codex sidus Lab 2 kaameravaate privaatse jaamaga ning kontrollis
loopbackil mTLS-i ja mobiilivaadet. Brauseri näidistöö ja
postkontori taasesitus kasutasid sama operaatorilukku. Lauakaamera
ning heartbeat'i kadu ja taaskäivitus nõudsid uut kohalikku luba.
DA3 algne importija töötles sünteetilise kõvera, pildi ja alarmi.
Seadmete ja päris katkestuskaitse katsed on ootel.

**04.12.2026 — ASUS-e ja dropleti WireGuardi ühenduse kontroll**

- ASUS-e ja dropleti käepigistus toimis ning uuenes lühikese vaatluse ajal.
  Kolme keepalive-paketi vahed olid 25,091 s ja 25,088 s.
- Dropletilt saadetud kolmele ICMP-päringule ASUS ei vastanud.
  Lubati dropletil `wg-quick@wg-lab3.service` automaatkäivitus. Teenust ega
  dropletit ei taaskäivitatud. IPv4 ja IPv6 edastus jäi välja.
- ASUS-e käsitsi taaskäivituse kontroll on ette valmistatud. Jaama
  võrguseaded, telefon ja 48 tunni seire on ootel.
  [Kontrolli tõendid](docs/wireguard/README.md#asus-e-ja-dropleti-ühenduse-kontroll-04122026).

**04.12.2026 — WireGuardi automaatne taastumine pärast ASUS-e taaskäivitust**

- Kasutaja vajutas ASUS-e haldusliideses `Reboot` kell 19:01:29 EET.
  Wi-Fi ja WireGuard taastusid käsitsi profiili aktiveerimata. VPN Fusion
  näitas kell 19:03:47 olekut `Connected`, seega oli ühendus kasutaja
  vaatluse järgi taastunud hiljemalt 2 min 18 s pärast taaskäivituse algust.
- Droplet näitas viimaseks käepigistuseks 19:05:04. Esimese
  taaskäivitusjärgse käepigistuse täpne aeg jäi salvestamata.
  Vaikeprofiili ajal töötasid Macist tava-HTTPS ja Lab 2 postkontori
  `/health`. Jaama võrguseaded, telefon ja 48 tunni seire on ootel.
  [Kontrolli tõendid](docs/wireguard/README.md#asus-e-ja-dropleti-ühenduse-kontroll-04122026).

**04.12.2026 — jaama DHCP-reservatsioon ASUS-es**

ASUS-e haldusliideses salvestati ja kontrolliti jaama DHCP-reservatsiooni
aadressile `192.168.1.20`. Jaam ei olnud veel ühendatud. 48 tunni seiret
ei käivitatud. [DHCP kontroll ja reservatsiooni andmed](docs/network_plan.md#jaama-dhcp-reservatsioon-04122026).

**04.12.2026 — ruuteri seadistus ja lõppseire tööjärjekord**

ASUS RT-BE58U lähtestati tehaseseadetele ja seadistati laboris.
Administraatori parool vahetati ning internetti kontrolliti Etherneti
ja Wi-Fi kaudu. [Kinnitatud ruuteri seaded](docs/network_plan.md#asus-e-seadistus-04122026).

Õppejõud Kaspar Kallas täpsustas suuliselt 04.12.2026, et kohustuslik
48 tunni seire tehakse Lab 3 lõpus kodust, pärast seadistuse lõpetamist
ja füüsilisi katseid. [Uuendatud tööjärjekord](#g-48-tunni-lõppseire).

**05.12.2026 — jaamaks valiti MacBook**

Õppejõud Kaspar Kallas täpsustas, et jaam võib olla kasutaja MacBook
ja Denysi Windowsi-arvuti kasutamine on vabatahtlik. Valisime
jaamaks MacBooki. Windowsi OpenSSH ja tulemüüri seadistamine jäeti
tööplaanist välja. Intel I210 reservatsioon ja Intel I225 katse on
[aadressiplaanis](docs/network_plan.md#macbook-jaamana-05122026).

**05.12.2026 — MacBooki DHCP-reservatsioon ja ASUS-e püsivara**

Kasutaja kinnitas MacBooki reservatsiooni salvestamise ja Intel I210
vana kirje eemaldamise. MacBook oli järelkontrolli alguses 2,4 GHz võrgus.
Pärast ühendamist võrku `NarvaLab_5G` sai MacBook ASUS-e DHCP-lt
`192.168.1.20/24`. ASUS vastas pingile ning avalik HTTPS ja Lab 2
`/health` vastasid HTTP 200. VPN-i aadresside kohalik tagasitee
läheb ASUS-e kaudu.
[Reservatsiooni andmed](docs/network_plan.md#macbook-jaamana-05122026).

Kasutaja kinnitas, et ASUS-e püsivara versioon muutus
`3.0.0.6.102_39263` → `3.0.0.6.102_40338`. Uuenduse aeg ja põhjus
on teadmata. Dropletilt kinnitati värske WireGuardi käepigistus ASUS-t
taaskäivitamata. [WireGuardi järelkontroll](docs/wireguard/README.md#asus-e-püsivara-ja-wireguard-05122026).

**05.12.2026 — WireGuardi diagnostiline marsruut MacBookini**

Droplet saatis kell 11:07 EET liidesel `wg-lab3` jaamale kolm
ICMP-päringut ja sai kolm vastust. Keskmine RTT oli 30,354 ms.
Postkontori cgroup'ist ei jõudnud päring jaama tunnelisse. SSH,
kohalik terviseotspunkt ja avalik Lab 2 HTTPS töötasid.
IP-edastus jäi välja. Telefoni ligipääs ja 48 tunni seire on ootel.
[Katse ja tagasipööre](docs/wireguard/README.md#jaama-icmp-katse-05122026).

**05.12.2026 — Androidi VPN ja privaatse jaama näidisvood**

Kasutaja lisas ASUS-e profiili telefoni /32.
Droplet kinnitas Androidi WireGuardi käepigistuse. Jaam vastas kell
14:41 EET telefoni aadressile `10.77.31.3` avalehel ja mõlemas
näidisvoos HTTP 200-ga. Kasutaja kinnitas, et katsel oli Wi-Fi väljas
ja mõlemad vood avanesid mobiilse andmesidega. WireGuardi
väljalülitamise järel jaama leht ei avanenud.
Kliendisertifikaadita TLS-ühendus tõrjuti. Päriskaamerad olid
ühendamata ja robotit ei juhitud.
[Telefoni VPN-katse](docs/wireguard/README.md#telefoni-vpn-katse-05122026).

**05.12.2026 — Lab 1 operaatorileht privaatse HTTPS-i kaudu**

Codex ühendas olemasoleva Lab 1 operaatorilehe ja Lab 2 kaameravaate
privaatse jaamaga. Tarkvaratestides avas sama jaama aadress mõlemad
näidisvood ning kaitses neid lähteaadressi ja kasutajarolli järgi.
Lab 1 tekstijoonistuse kuivkäik ja Lab 2 StationAdapteri kohalik
taasesitus jagasid sama lüüsi. Testid kontrollisid tööde vastastikust
tõrjumist ning lauakaamera värskuse kadumise järel lukustust. Päriskaameraid,
Atomit ega MG400-t ei kasutatud. Füüsiline juhtimine jääb suletuks.
[Jaama käivitus ja kaamerad](docs/wireguard/README.md#privaatse-stationi-https).

**05.12.2026 — Verbatimi ja XIAO päriskaadrid MacBooki jaamas**

Mõlemad kaamerad ühendati USB kaudu MacBookiga. Verbatimi
kaamerakasutuseks anti macOS-is Terminalile luba. Kell 15:14 EET
läbisid jaama kohalikus kontrollis mõlemad MJPEG-vood JPEG-dekodeerimise
(Verbatim 1280 × 720, XIAO 800 × 600). Jaam käivitati senisel kaitstud
HTTPS-aadressil. MG400-t ei liigutatud ja kaamerate püsivara ei muudetud.
[Kaamerakatse](docs/measurements.md#mõlemad-kaamerad-vpn-i-kaudu).

**05.12.2026 — Päriskaamerad Androidis üle WireGuardi**

Kasutaja kinnitas mõlema kaameravaate uuenemist mobiilse andmeside ja
WireGuardiga. Codex eristas XIAO hilinenud USB-vastuse ja brauseris seisma
jäänud voo ning kohandas olemasolevat kaamerakoodi. Jaama taaskäivituse
järel avas Android mõlemad vood uuesti. Mõõteakendes koguti FPS ja
JPEG-voo andmemaht. Pildi kuvamise viide on veel mõõtmata. Robotit ei
liigutatud. [Mõõtmised](docs/measurements.md#päriskaamerad-androidis-05122026).

**05.12.2026 — MG400 Station Hub privaatse jaama avalehel**

Codex sidus olemasoleva Hubi, Pickeri ja 3D-vaate jaama HTTPS-i
ligipääsuga. Hub kasutab samu kaameraallikaid ja jagab Lab 2
taasesitusega operaatorilukku. Tarkvarakatsed kontrollisid rolle,
võistlevat operaatorit, kaamerakadu ja aegunud seanssi.
Füüsiline juhtimine jäi suletuks. Kaameramõõtmisi ei korratud.
[Hubi käivitus](docs/wireguard/README.md#mg400-station-hub-simulatsioonis).

**05.12.2026 — Hubi vastuvõtukatse Androidis**

Kasutaja kinnitas, et MG400 Station Hub avanes Androidis mobiilse
andmeside ja WireGuardiga. 3D-mudel kuvati ning Camera vahekaardil
olid saadaval mõlemad päriskaamerad. Start/Stop stream töötas.
Hub oli simulatsioonirežiimis. Kaadri viide jääb mõõta.
FPS-i ja ribalaiust selles katses uuesti ei mõõdetud.

**05.12.2026 — Pildi viide Hubis**

Kasutaja asetas Androidi ja liigutas proovipaberit. Codex salvestas
sündmused MacBooki sisseehitatud FaceTime HD-ga ning võrdles füüsilist
muutust telefonis kuvatud kaadriga. Mõlemast voost mõõdeti kolm
muutust. Originaalvideod jäid privaatselt jaama.
[Mõõtmistulemused](docs/measurements.md#pildi-viide-hubis-05122026).

**05.12.2026 — Atom ASUS-e võrgus ja postkontori polling**

Kasutaja kinnitas Atomi Wi-Fi ja postkontori seaded ning lisas ASUS-e
DHCP-reservatsiooni. Codex laadis olemasoleva NORMAL-i, kinnitas
USB logist aadressi `192.168.1.21` ja sidus eduka HTTPS-pollingu
dropletis nähtud lähteaadressiga. MG400 oli välja lülitatud.
[Aadressiplaan](docs/network_plan.md#atoms3r-asus-e-võrgus-05122026) · [NAT](docs/routing.md#nat).

**05.12.2026 — päris MG400 tee jaama kaudu (tarkvara)**

Hoidsime roboti aadressi `192.168.1.6`; see vastas otseühendusel.
Jaam sai Real-lüüsi: Hubi olemasolev `RealRobot` töötab jaama
omandilukus. Real lülitub sisse ainult jaama terminalis
(`real FENCE`). Kaugelt saab saata ainult piiratud liigutusi.
Hoitava nupu kadu peatab käe 0,35 s järel ja viib jaama olekusse
`UNCERTAIN`. Iga töö lõpp sulgeb roboti ühenduse. Jaam kirjutab
latentsuse read ise. Robotit ei liigutatud.
[Ohutus](docs/safety.md#päris-mg400-jaama-kaudu-05122026) ·
[Käivitus](docs/wireguard/README.md#päris-mg400-jaama-kaudu) ·
[Latentsuse meetod](docs/measurements.md#meetod-05122026).

**05.12.2026 — kodune Station ja NORMAL-i simulatsioon**

Codex uuendas MacBookis Hubi privaatse töökoopia ja kontrollis jaama
simulatsioonis. NORMAL-i olemasolevale seadetelehele lisati klapi ja UV
simulatsioon, mis nõuab Atomi nuppu. Läbisid 2 Stationi testi, 71 sihitud
native-testi ja NORMAL-i koostamine. Seadmeid ei ühendatud.
[Station](docs/wireguard/README.md#mg400-station-hub-simulatsioonis) ·
[Atom](docs/atom_page.md#normal-i-klapi-ja-uv-simulatsioon-05122026).

**06.12.2026 — ASUS-e seadistuse tõendid**

Kasutaja esitas viis ASUS-e haldusvaate ekraanipilti. Codex lisas
pildid ning kandis dokumentatsiooni DHCP, reservatsioonide, püsivara,
tulemüüri, WAN ICMP ja pordisuunamise seisu. Paberjoonis ja MG400
ühenduse kinnitus jäid ootele. [Ekraanipildid ja seadistus](docs/network_plan.md#asus-e-seadistuse-tõendid-06122026).

**06.12.2026 — Tahtlikult katkine marsruut**

Kasutaja tegi Androidis 5G kaudu katse jaama simulatsiooniga. Jaama
`/32` eemaldamisel kadus privaatne ligipääs, avalik Postkontor ja
internet töötasid edasi. Sama marsruudi taastamisel avanes jaam uuesti.
Codex salvestas kuus ekraanipilti ja kellaajad. Punkt 9 on täidetud.
[Katse ja taastamine](docs/routing.md#katse-ja-taastamine-06122026).

**06.12.2026 — NORMAL-i DA3 riistvaraliides**

Olemasolev NORMAL sai klapi riistvarataimeri, 100 Hz ADC ajakava
ja alarmi edastuse Stationi omandilukule. Koostamine ja sihitud
tarkvarakatsed läbisid. Väljundid jäävad elektriliste parameetrite
kinnitamiseni blokeerituks. [Liides ja lahtised kinnitused](docs/atom_page.md#normal-i-da3-riistvaraliides-06122026).

**06.12.2026 — B1:34 NORMAL-i laadimine**

Kirjutati ainult Atomi rakendus. Pärast käivitust säilis ASUS-e aadress,
HTTPS-polling töötas ja olemasolev klapi ning UV väljadega leht avanes.
USB kinnitas blokeeritud füüsilised väljundid.
[Laadimine ja vastuvõtt](docs/atom_page.md#b134-normal-i-laadimine-ja-vastuvõtt-06122026).

**06.12.2026 — B1:34 ADC makettplaadil**

Atmosfääril saadi G5-lt 478 proovi, keskmine 1035,8 ADC.
DA3 andmevoog töötas ja Postkontor sai pärast lugemist heartbeat'i.
Väljundid olid blokeeritud. [Mõõtmine, võrdlus ja foto](docs/atom_page.md#b134-g5-atmosfääril-06122026).

**06.12.2026 — ASUS-e lähte-NAT**

Kasutaja luges umbes kell 15:41 EET ASUS-e conntrack-kirje.
Katse järel lülitas kasutaja ruuteris SSH käsitsi välja.
See kinnitas Atomi lähteaadressi teisenduse LAN-ist WAN-i.
Võrdlesime seda 05.12 Caddy avaliku lähteaadressiga ja selgitasime
vastuste tagasiteed. Punkt 5 on täidetud.
[Conntrack ja selgitus](docs/routing.md#asus-e-conntrack-06122026).

**06.12.2026 — Võrgu inventuur ja tellimisotsus**

Kasutaja kinnitas vajalike kaablite, adapteri, USB-jaoturi ja
toitevahendite olemasolu. Ühise tellimistabeli meeskonna read 10–15
kuuluvad 3D printimise ja CAD-i UV-alamsüsteemile. Nutikad Lahendused
ei vaja lisatellimust. Punkt 16 on täidetud. [BOM](docs/bom.md#tellimisotsus).

**06.12.2026 — Paberil aadressiplaan**

Kasutaja lisas käsitsi joonistatud aadressiplaani foto. Võrdlesime
aadresse, maske ja määramisviise tabeli ja draw.io skeemiga.
Punkt 1 on täidetud. MG400 ühendus ASUS-e LAN-i jäi ootele.
[Paberjoonis ja algfail](docs/network_plan.md#paberil-aadressiplaan-06122026).

### Väljundid ja tulemused

Tarkvaratulemused ja nende ulatus on [tõenditabelis](#tõendid-ja-tulemused).

**Väljundid**
* Andmehõive L3: TODO — kontrollitud klapi ja UV LED-i käsud, seaded, testid ning vajaduse korral alarmisündmus.
* 3D printimine L3: TODO — kaugelt nähtav ühendatud tööriist ja kontrollitud tööriistanihked.
* Nutikad Lahendused L4: TODO — kontrollitud võrk, tunnel ja droplet.

**KAARDISTA ISE, lõpus.**
* Git repo ja tag: TODO — tag luuakse alles esitamisel.
* Numbrid, mille see labor andis, ühikutega: TODO — päris mõõtmised.
* Mida me teeksime teisiti: TODO — täita pärast laborit.
* Mida järgmine labor peaks enne alustamist teadma: TODO — täita kontrollitud tulemuste põhjal.
