# Lab 3 olemasoleva Atomi lehe laienduse plaan

Kasutatakse olemasolevat AtomS3 seadete/testide lehte; uut lehte ei looda.
Klapi ja UV simulatsioon on olemasoleval Atomi lehel nii BENCH-i kui
ka NORMAL-i lähtekoodis. Füüsiline juhtimine on TODO.

Klapi juhtkäsk `DA3_VALVE_V1` kinnitati 05.12.2026. UV käsuleping,
ühine väljundiadapter ja füüsiline liides jäävad Andmehõivega kinnitada.

[Andmehõive avaldatud alus](https://github.com/Dennel04/data-acquisition-course/blob/74764e6dc8a83f868b90862edb48158d3619b595/data-acquisition/lab3/README.md)
sisaldab näidiskäske. Need ei kinnita meeskonna lõplikku käsulepingut,
GPIO-sid, releekontakte, vahemikke ega töötavat riistvara. Kinnitatud
`DA3_VALVE_V1` klapileping on kirjeldatud allpool; UV leping ja füüsiline
Atom-liides ei ole kinnitatud.

## Tarkvaramudel ja integratsiooni seis

[Step 1 ja Step 2B](https://github.com/Dennel04/smart-solutions-course/commit/5fc4fbf76653ef1a0e92037cb38ebd10012faf00)
lisavad Lab 2 püsivaraprojekti ühise C++17 olekumudeli klapi, UV ja
alarmiluku jaoks ning sündmuste puhvri. 19 mudelitesti ja 13 sündmuste
testi läksid läbi. [Andmehõive Lab 3 lähtekoodi kirjeldus](https://github.com/Dennel04/data-acquisition-course/blob/b4b6a08aafc643e2345c66a2168da18e135640b3/data-acquisition/lab3/src/README.md#olemasolev-tarkvaramudel)
viitab samale mudelile ja testidele.

Keskkond `atoms3r_lab3_bench` jätab Lab 2 keskkonnad eraldi.
Olemasolev kaitstud AP ja NVS-i blokeering jäävad kehtima. Veebis saab
muuta ainult RAM-is hoitavaid kestusi ning käivitada ühe sünteetilise
klapiimpulsi. Vahemik 10–1000 ms on simulatsiooni seadistus ja füüsilised
piirid on TODO. Korduv operatsiooni ID või vana `boot_id` lükatakse tagasi.
LCD ja veeb kuvavad loogilise oleku. Pärast käivitust või alarmi on vaja
värsket Atomi nupu vabastamist ja vajutust. Vabas olekus käivitab uus
kohalik vajutus UV simulatsiooni. HTTP, USB ja VPN kaudu puuduvad UV
käivitus ja alarmi vabastus. [BENCH-i mudel](../../lab2/firmware/include/actuator_bench.h)
· [Platvormi seadistus](../../lab2/firmware/platformio.ini).

GPIO, relee, ISR, LED-draiver, sõltumatu väljalülitus ja ohutu vooluta
olek vajavad päris riistvara kontrolli. BENCH-i väljundid on muutujad.
Sünteetiline taimer töötab põhitsüklis ja alarmi tee on testitav
hostis. Füüsilise komparaatori adapter puudub.

## Klapp

Pump hargneb Y-liitmikust otse napale ja läbi 3/2 klapi süstlasse.
Klapp ei lülita pumpa napa ja süstla vahel. Voolu all ühendatakse pump
süstlaga; vooluta lahutatakse pump ning süstal ühendatakse atmosfääriga.
Päris ohutu oleku mõõtmine: TODO.

| Väli või tegevus | Nõue | Kokkulepe / katsetõend |
|---|---|---|
| Impulsi pikkus | Millisekundites | `DA3_VALVE_V1`: 1–2000 ms; Atomi füüsiline integratsioon on kontrollimata. |
| Vahemiku kontroll | Lubatud miinimum/maksimum enne käsu saatmist ja Atomis | Leping lükkab väärtused väljaspool 1–2000 ms tagasi; NORMAL-i simulatsioonikontroll läbis tarkvaratestid. Füüsilise käsutee kontroll on TODO. |
| Testinupp | Üks testimpulss; korduse ja alarmi käsitlus kokku leppida | BENCH-is salvestati operatsiooni 4 sünteetiline `dispense_start` / `dispense_end` 20 ms seadistusega. Füüsilist impulssi ei mõõdetud; alarmi integreerimine on TODO. |
| Ajastus ja ohutu olek | Andmehõive riistvarataimer ning vooluta süstal atmosfääri | Andmehõive kinnitas riistvarataimeri ja vooluta oleku; Atomi ühendus ning kohapealne korduskinnitus on TODO. |
| Käsud ja alarmid | Kooskõlastatud valideeritud leping | `dispense` (`ms`), `stop`, `ms_range` ja `busy` on `DA3_VALVE_V1`-s dokumenteeritud. Alarmide ühine käsitlus on TODO. |

## UV LED

| Väli või tegevus | Nõue | Kokkulepe / katsetõend |
|---|---|---|
| Põlemise kestus | Millisekundites | NORMAL-i simulatsioonis 10–1000 ms; füüsilist UV lepingut ega kestust pole kinnitatud. |
| Ülempiir | Kontrollitud maksimaalne kestus, kontroll ka Atomis | TODO |
| Kohalik testinupp | Ainult ruumis olevale inimesele; kaugaktiveerimine keelatud ka VPN-ist | BENCH-i simulatsioon käivitus kohaliku nupuga; füüsilise kohaliku loa tõke ja LED-i test on TODO. |
| Automaatne väljalülitus | Aega loeb Atomi taimer, mitte brauseri JavaScript | NORMAL-i tarkvaramudel läbis taimeri lõppemise testi ilma brauserisündmuseta; füüsilise väljundi väljalülitus on TODO. |
| Ühenduse kadu | LED kustub Atomi taimeriga ka brauseri sulgemise või ühenduse kadumisel | 05.12 BENCH-i `UV_MOCK` naasis Wi-Fi katkemise järel olekusse `IDLE`; UV LED oli ühendamata, seega füüsiline tulemus on TODO. |
| Ohutus | 405 nm kaitseprillid, lamp laua poole, läbipaistmatu must kaitsekate; valgus ei pääse välja | TODO — kohalik kontroll |

Võrguasukohta või VPN-i kuulumist ei loeta kohaloleku tõendiks.
Kohaliku lubamise mehhanism kooskõlastatakse enne Atomi juhtliidese teostamist;
seni UV kasutamist ei lubata.

## Kinnitatud klapiliides 05.12.2026

Andmehõive püsivara `DA3_VALVE_V1` käsud USB kaudu, üks JSON rida:
`{"cmd":"dispense","ms":N}`, kus N on 1–2000 ms. Vahemikust väljas
tuleb vastus `rejected` / `ms_range`, impulsi ajal `busy`. Käsk
`{"cmd":"stop"}` viib klapi ohutusse olekusse. Impulsi pikkust loeb
ESP32 riistvarataimer. Vooluta klapi korral on süstal õhu peal ja
pumbast lahti; see on [mõõdetud](https://github.com/Dennel04/data-acquisition-course/blob/335be5d1a78edeee6e4e0cf7d8b4a2a9b3224e35/data-acquisition/lab3/README.md#kontrollnimekiri).
[Püsivara](https://github.com/Dennel04/data-acquisition-course/blob/335be5d1a78edeee6e4e0cf7d8b4a2a9b3224e35/data-acquisition/lab3/src/firmware/src/main.cpp).
BENCH-i lehe 10–1000 ms on endiselt simulatsioon. NORMAL-i
simulatsioon kasutab kinnitatud klapikäsu vahemikku 1–2000 ms.

UV-d püsivara ei toeta: käsk `uv` saab vastuse
`uv_not_in_this_firmware`. UV kestus, ülempiir, GPIO, draiver ja
elektriskeem ei ole kokku lepitud.

## Andmehõive liidese näidis

Arvuti saadab USB kaudu ühe JSON-objekti rea kohta. BENCH toetab
ainult `dispense` käsku ja nõuab oma käivitusel loodud `boot_id`-d.
Operatsiooni ID on positiivne uint64 kümnendstring. Klapi ja UV
loogilised toimingud kasutavad sama kasvavat jada. Järgmine vaba ID
ja `boot_id` on `GET /lab3/state` vastuses.

```json
{"cmd":"dispense","boot_id":"CURRENT_BENCH_BOOT_ID","operation_id":"1","ms":20}
```

Salvestaja valib kindla `(boot_id, operation_id)` JSONL-read
(`dispense_start` koos `pulse_ms`-iga, `dispense_end`, `sample` ja
häire korral `alarm`, mille põhjus on `why`). `t_ms` on uint32.
`sample` sisaldab `seq`, `adc`, `missed` ja `config`. BENCH märgib
iga rea `source_kind=synthetic`. `adc=1024` ja 10 ms ajatabel
on korduskatse andmed. Filtreeri muu logi ja teiste operatsioonide
read. `drop_id` määratakse arvutis Andmehõive impordil.
Päris ADC ajastus, kalibratsioon, `empty` alarm ja transpordi
vastuvõtukinnitused on kooskõlastamisel. [Avaldatud DA3 ettepanek](https://github.com/Dennel04/data-acquisition-course/blob/da24512aca82d6ce10490688c216ad21805c63ec/data-acquisition/lab3/src/README.md)
· [JSONL kood](../../lab2/firmware/include/lab3_bench_protocol.h).

DA3 algne importija võttis vastu C++ BENCH-i JSONL-i. Täisimport
kasutas sünteetilist pilti ja skaalapilti ning koostas kontuuri,
kõvera ja kandidaattabelid. Alarmi kõvera import säilitas `alarm.why`.
Kordusimport andis samad kandidaattabelid ja uint64 maksimaalne ID
säilis täpselt. Kõik katsefailid olid ajutises kaustas.

## Uus AtomS3R kodusel katsel

1. Hoia ühendatud ainult uus seade, ilma klapi, UV, relee ja anduriteta.
   Võrdle macOS-is `ls /dev/cu.*` väljundit enne ühendamist ja
   pärast ühendamist. Tuvasta uus port ning võrdle silti. Salvesta MAC, flash'i maht ja
   turbeolek privaatselt. Järgmised käsud on hilisemaks kohalikuks
   kasutamiseks PlatformIO esptool 4.11 keskkonnas. Kasuta kinnitatud
   USB porti ja sisesta päris tee muutujasse `ATOM_PORT`.
2. Kui turbeolek lubab lugemist, hoia täielik varukoopia kinnises
   kaustas väljaspool repot. Kontrolli, et maht vastab tuvastatud flash'ile,
   ja salvesta räsi. Kui lugemine on keelatud, peata üleminek.
3. Kontrolli varukoopia partition-tabelit. `0x8000` on ainult kontrollitav
   kandidaat. Kui parser ei tuvasta tabelit või suurus ei sobi,
   kinnita tehase paigutus enne mistahes kirjutamist.
4. Lõpeta eeltöö, kui turvakontroll näitab secure boot'i, välgu
   krüptimist, piiratud allalaadimisrežiimi või oodatust erinevat
   riistvara ja paigutust. Kinnita taastamisviis enne kirjutamist.

```sh
umask 077
PIOT_PY="$HOME/.platformio/penv/bin/python"
ESPTOOL="$HOME/.platformio/packages/tool-esptoolpy/esptool.py"
PART_TOOL="$HOME/.platformio/packages/framework-arduinoespressif32/tools/gen_esp32part.py"
: "${ATOM_PORT:?Määra kontrollitud USB port}"
"$PIOT_PY" "$ESPTOOL" --chip esp32s3 --port "$ATOM_PORT" flash_id
"$PIOT_PY" "$ESPTOOL" --chip esp32s3 --port "$ATOM_PORT" read_mac
"$PIOT_PY" "$ESPTOOL" --chip esp32s3 --port "$ATOM_PORT" get_security_info
```

Vaata seadme identiteet ja turvaseaded üle. Jätka varukoopiaga samas
terminalis ainult siis, kui lugemine on lubatud.

```sh
Backup=$(mktemp -d)
"$PIOT_PY" "$ESPTOOL" --chip esp32s3 --port "$ATOM_PORT" read_flash 0 ALL "$Backup/factory.bin"
wc -c < "$Backup/factory.bin"
shasum -a 256 "$Backup/factory.bin" > "$Backup/factory.sha256"
dd if="$Backup/factory.bin" of="$Backup/partition.bin" bs=4096 skip=8 count=1
"$PIOT_PY" "$PART_TOOL" --offset 0x8000 "$Backup/partition.bin" "$Backup/partition.csv"
shasum -a 256 -c "$Backup/factory.sha256"
```

### BENCH-i hilisem laadimine ja vastuvõtt

1. Võrdle `factory.bin` mahtu `flash_id` väljundiga. Veendu, et
   varukoopia ja räsi on alles. Hoia ajutine kaust privaatsena või
   tõsta failid kinnitatud privaatsesse varukoopiasse.
2. Ava [ühine PlatformIO projekt](../../lab2/firmware/README.md).
   Ehita ainult allolev keskkond. Loe koostatud partitsioonitabel ja
   kontrolli pildi ning seadme sobivust. Enne kirjutamist kinnita
   allalaadimisrežiimi port uuesti. See võib pärast resetti muutuda.

```sh
cd smart-solutions/lab2/firmware
pio run -e atoms3r_lab3_bench
"$PIOT_PY" "$PART_TOOL" --offset 0x8000 .pio/build/atoms3r_lab3_bench/partitions.bin
```

Seadme, varukoopia ja loa kinnitamise järel käivita eraldi laadimiskäsk.

```sh
pio run -e atoms3r_lab3_bench -t upload --upload-port "$ATOM_PORT"
```

3. Kinnita LCD-l BENCH, isoleeritud kaitstud AP ja algolek
   `BOOT_BLOCKED`. Pärast laadimist vali uuesti rakenduse USB-port.
   Kasuta olemasolevat Atomi avalehte ja loe `GET /lab3/state`.
   Kinnita `physical_outputs: false` ning uus `boot_id`.
4. Katseta hoitud käivitusnuppu ja uut vabastust-vajutust. Proovi
   lubatud kestusega üht klapi näidisimpulssi ning korduvat ja vana
   `boot_id`-ga käsku. Kontrolli UV näidistaimerit kohaliku nupuga ning
   kinnita, et HTTP/USB kaudu UV käivitust ega alarmi vabastust pole.
   Tõrke korral peata katse ja säilita logi. Otse GPIO kontroll on
   järgmine füüsilise ahela eraldi etapp.

## Tulevase kontrolli väljad

- Klapi käsuleping: `DA3_VALVE_V1`, 05.12.2026; UV leping ja alarmi integratsioon: TODO
- Klapi üks füüsiline impulss ning sisendi piiride kontroll: TODO; BENCH-i sünteetiline 20 ms sündmuspaar on eespool kirjas.
- Voolukatkestusel süstla atmosfääri tühjenemise tõend: TODO
- UV ülempiir, kaugaktiveerimise keeld ning automaatne kustumine: TODO
- Brauseri sulgemise / ühenduse kadumise katse kuupäev, meetod ja tulemus: TODO
- Mõlema testi kohaliku ohutuse tõendid: TODO

### BENCH-i käivitus AtomS3R-il 05.12.2026

USB kaudu tuvastati ESP32-S3-PICO-1 v0.2, 8 MiB flash'i ja 8 MiB
PSRAM-iga. Secure Boot ja flash'i krüptimine olid väljas.
Aadressilt `0x8000` loetud tehase partitsioonitabel vastas M5Stacki
AtomS3R-i UserDemo tabelile. BENCH-i 8 MiB tabel kontrolliti enne
kirjutamist. Täisvarukoopiat kokkuleppel ei tehtud. Taastamiseks on
[M5Stacki AtomS3R-i UserDemo](https://github.com/m5stack/M5AtomS3-UserDemo/tree/atoms3r).

PlatformIO keskkond `atoms3r_lab3_bench` laaditi USB kaudu ja esptool
kinnitas kõigi kirjutatud piirkondade räsid. USB logi kinnitas Lab 3
BENCH-i uue käivituse ja kaitstud AP. MacBooki Wi-Fi skann tuvastas
`Lab2AtomBench` WPA2-PSK-ga. Täitureid ei ühendatud.

Pärast Atomi taaskäivitust ja Androidi Wi-Fi väljalülitamist küsis
macOS `Lab2AtomBench`-iga liitumisel uuesti parooli. MacBook ei saanud
Atomi võrgust DHCP-aadressi ja naasis ASUS-e võrku (`192.168.1.20`).
USB logi kinnitas kaitstud AP ja veebiserveri käivitust. Liitumistõrke
põhjus jäi tuvastamata. Atomi avalehe ja `GET /lab3/state` vastust ei
saanud MacBookist kontrollida.

Samal päeval kell 17.28 avanes Androidi telefonis otse BENCH-i
Wi-Fi kaudu `http://192.168.4.1/lab3/state`. Vastus kinnitas
`BOOT_BLOCKED`, `physical_outputs: false`, `valve_ms: 20` ja
`uv_ms: 100`. Need on simulatsiooni algseaded. Avalehe, klapi
näidisimpulsi ja UV näidistaimeri kontroll on veel ees.

Androidis avanes Atomi avalehe Lab 3 BENCH-i paneel. Klapi impulsi
ja UV kestuse väärtus 1000 ms salvestati RAM-i. Lehel kinnitati
`IDLE`, `physical_outputs: false` ja `next_id: 10`. Klapi testnuppu
vajutati, kuid LCD-l olekuvahetust ei märgatud. Üksiku impulsi käiku
nendest vaatlustest ei tuvastatud.

Ühel kordusvajutusel jäi lehele `IDLE`, `next_id: 10` ja varasema
salvestuse vastus `saved_ram_only`. Passiivses USB salvestuses puudusid
`dispense_start` ja `dispense_end`. Olemasoleval BENCH-i lehel on
ADC lugemise ja klapi näidisimpulsi nuppudel sama `id="test"`.
Klapi sündmusetöötleja seotakse seetõttu DOM-is esimese ehk ADC nupuga.
Minimaalne parandus on anda klapi nupule eraldi ID ja kasutada seda
sündmusetöötlejas. Püsivara ei muudetud.

Kohaliku nupuvajutuse järel kuvati Atomi LCD-l `UV_MOCK` ja seejärel
naasis olek ise `IDLE`-sse. UV seadistus oli 1000 ms, tegelikku
kestust ei mõõdetud. Selle katse ajal jäi telefoni Wi-Fi ühendatuks.

Ühenduse katkestuse katses käivitati UV simulatsioon Atomi kohaliku
nupuga ja Androidi Wi-Fi lülitati välja, kui LCD näitas `UV_MOCK`.
LCD naasis seejärel ilma lisavajutuseta `IDLE`-sse. Katse kinnitas
simulatsiooni automaatse lõppemise ühenduse kadumisel. Füüsiline
UV LED oli ühendamata.

Klapi testnupule anti eraldi ID `lab3-valve-test`. Uus
`atoms3r_lab3_bench` koostati ning esptool kinnitas USB kaudu kirjutatud
piirkondade räsid. Klapi nupu katsel sisaldas USB logi ühe sünteetilise
operatsiooni `4` sündmusi `dispense_start` ja `dispense_end` samas
käivitusseansis. Seadistus oli 20 ms, sündmuste sisemised ajatemplid
olid 162 136 ms ja 162 156 ms (vahe 20 ms). Füüsilist impulssi ei
mõõdetud. UV katset ei korratud.

### Üleminek NORMAL-režiimile 05.12.2026

Sama AtomS3R-i jaoks koostati ja laaditi `atoms3r_normal`. Esptool
kinnitas kirjutatud piirkondade räsid ja USB logi kinnitas Lab 2
rakenduse käivituse. Enne laadimist kontrolliti, et postkontoris
puudusid kehtivad ootel või väljastatud tööd. MG400 oli välja
lülitatud ning klapp ja UV LED olid ühendamata.

Lab 3 klapi ja UV näidispaneel ning `/lab3/state` kuuluvad praegu
BENCH-i. NORMAL-is on Lab 2 seadeteleht ja postkontoriklient.
Selles katses laaditud NORMAL-is puudusid Lab 3 juhtnupud.

Pärast Wi-Fi ja HTTPS-i seadete kohalikku kinnitamist sai Atom ASUS-elt
`192.168.1.21`. Postkontor vastas Atomi pollingule HTTP 200 ja registreeris
sama seadme heartbeat'i. Katseks ei saadetud tööd ega käivitatud
MG400-t. [Pollingu ja NAT-i mõõtmine](routing.md#nat).

### NORMAL-i klapi ja UV simulatsioon 05.12.2026

Olemasoleval NORMAL-i seadetelehel on klapi impulsi (1–2000 ms) ja UV
kestuse (10–1000 ms) väljad ning eraldi testinupud. Klapi vahemik
pärineb `DA3_VALVE_V1` lepingust. UV vahemik on BENCH-ist üle võetud
simulatsioonipiir. Kestus kehtib ühe kinnitatud katse jaoks.

Testitaotlus tuleb Atomi kaitstud seadistusvõrgust koos olemasoleva
seadistusseansi tunnusega. Iga katse käivitab üksnes Atomi nupu uus
vajutus pärast LCD-l kuvatud klapi või UV taotluse kontrollimist.
Mudel lubab korraga ühe impulsi ja lõpetab loogilise väljundi Atomi
monotoonse kella järgi ka siis, kui brauser katkeb. Tarkvarakatse ei
mõõda füüsilist väljalülitust. Postkontori polling, tulemuste saatmine
ja USB-tööliides kasutavad senist rada.

NORMAL koostus ja testides kontrolliti klapi vahemikku, kattuva katse
keeldumist ning UV mudeli aegumist ilma brauserisündmuseta. Selle
versiooni laadimine ja lehe katsed päris Atomil on TODO. Andmehõivega
jääb kinnitada ühine väljundiadapter ja alarmi käsitlus, samuti UV
viik, juhtimistase, draiver, kaitseblokeering ning päris kestuse ülempiir.
[Lähtekood](../../lab2/firmware/include/normal_actuator_preview.h).

### NORMAL-i DA3 riistvaraliides 06.12.2026

Ühise püsivara kandidaat on AtomS3R B1:34 (DHCP 192.168.1.21).
Olemasolev NORMAL-i leht säilitab võrgu, Postkontori, LCD ja rõhu
seaded. Atomi nupu lühivajutus kinnitab lehel esitatud üksikkatse.
UV-d saab käivitada ainult selle kohaliku kinnitusega ja sõltumatu
riistvaralise blokeeringu loal. Ülempiir tuleb kinnitatud seadmestusest.

DA3 kasutab USB kaudu käske `dispense` (1–2000 ms), `stop` ja `stream`.
Klapi väljund on G2, ADC sisend G5. ADC ajakava on 100 Hz, 12 bitti;
iga proov on kaheksa lugemi keskmine. Mõõtmisread säilitavad väljad
`t`, `adc`, `valve`, `seq`, `missed`. Klapi algus ja lõpp
säilitavad `n` ja `ms`, taimeri lõpus lisandub `fw_us`. G5
sumbuvus, rõhu kalibratsioon ja Lab 2 analoogskeem jäid samaks.
USB `uv` ja `clear` ei käivita UV-d ega vabasta alarmi.

Ühekordne 1 MHz riistvarataimer lülitab väljundid katkestuses välja.
Kinnitatud komparaatori aktiivne front lülitab väljundid samuti välja
ning lukustab uue käivituse. Vabastamine nõuab ohutut komparaatori
taset ja uut lühivajutust Atomil. Alarm saadetakse USB kaudu uuesti kuni
jaama kättesaamiskinnituseni. Jaam kasutab olemasolevat omandilukku ja
seiskamisrada. Pärast Atomi alarmi vabastamist on jaamas vaja eraldi
kohalikku taastamist. [Püsivara](../../lab2/firmware/src/normal_actuators.cpp).

Jaamas lisa olemasolevale käivituskäsule `--atom-port <Atomi USB-port>`,
kui Atom ja juhtmestik on kinnitatud. Jaam hoiab selle pordi enda käes ja
eraldab DA3 sündmused Postkontori töödest ning nende kinnitustest.
DA3 mõõteskriptid ja jaam taotlevad sama jadaseadme ainukasutust.
Kasuta mõlemas sama seadmerada (macOS-is `/dev/cu.…`) ja vabasta
jaama USB-port enne eraldi mõõteskripti käivitamist. Real-režiim nõuab selle USB-valiku kasutamisel jaamale
värsket Atomi valmisolekuteadet.

**Enne riistvarakatset.** Ühise NORMAL-i vaikekoostes on väljundid
blokeeritud. Kinnita B1:34 ühendused, G2 relee aktiivne ja vooluta olek
ning G5 ohutu ADC pinge. Andmehõivega tuleb kinnitada komparaatori skeem,
lävi, hüsterees, ohutu 3,3 V loogikatase ja aktiivne front
(G7 on kandidaat) ning UV viik (G6 on kandidaat), draiver,
juhtimistase, sõltumatu blokeering ja lubatud põlemise ülempiir.
USB, taimeri ja alarmi katsed teha enne koormuste kasutamist.
Püsivara koostati arvutis ja seadmesse ei laaditud.

### B1:34 NORMAL-i laadimine ja vastuvõtt 06.12.2026

USB kaudu kinnitati MAC `B4:3A:45:BC:B1:34`, ESP32-S3 ja 8 MB flash.
Secure Boot ja välkmälu krüptimine olid väljas. Postkontoril polnud
laadimise eel ühtegi aegumata ootel ega töös olevat tööd. Kaks vana
`claimed` kirjet olid aegunud. Atomi värske poll kinnitas, et seade oli vaba.

Atomi partitsioonitabel kattus koostega. OTA valik näitas `app0`.
Kirjutati ainult rakendus aadressile `0x10000` ja esptool kinnitas räsi.
NVS-i, partitsioonitabelit, OTA valikut ega alglaadurit laadimine ei muutnud.
Teist Atomi ei kasutatud.

- USB käivitusteade `DA3_VALVE_V1` kinnitas `physical_outputs: false`.
- Atom ühendas ASUS-e võrku `NarvaLab_2.4G` aadressiga `192.168.1.21`.
- Atomi `/state` ja `/settings` näitasid `poll_ok_no_job`.
  Postkontor registreeris uue käivituse heartbeat'i kell 14:27:18 EET.
  HTTPS-aadress ja 5000 ms intervall säilisid, arendus-HTTP oli väljas.
- Olemasolev leht, `/state` ja `/settings` vastasid HTTP 200.
  Lehe HTML sisaldas klapi ja UV kestuse välju ning testinuppe.
  Lähteseisus oli juhtväljade rühm blokeeritud. Testinuppe ei vajutatud.

Klappi, UV-d, pumpa ja MG400-t ei käivitatud.

### B1:34 G5 atmosfääril 06.12.2026

AtomS3R B1:34 oli paigaldatud Andmehõive makettplaadile. USB
seerianumber oli `B4:3A:45:BC:B1:34` ning NORMAL-i käivitusteade
`DA3_VALVE_V1` näitas `physical_outputs: false`. DA3 olekuteated
andsid `alarm: false` ja `ready: false`. Komparaatori katkestust
ega alarmi rakendumist selle katsega ei kontrollitud.

Kell 14:42 EET loeti G5 toorkoode atmosfäärile avatud rõhuandurilt
seisva pumbaga. USB kaudu saadeti ainult `stream` sisse ja välja.
Mõlemale käsule tuli kinnitus. 478 proovi 4,769 sekundiga, intervalli
mediaan 10 ms (ligikaudu 100 Hz). Kõigil proovidel `valve=0` ja `missed=0`,
järjenumbrid 0–477. Keskmine **1035,8 ADC**, mediaan **1036 ADC**,
valimi standardhälve 2,47 ADC, vahemik **1028–1042 ADC**.

| Varasem atmosfäärivaatlus | Tulemus | Võrdlus B1:34 näiduga |
|---|---|---|
| Raimo, 15.11, Lab 2 LM358N aste | G5 0,865 V multimeetril, opamp-baasjoone keskmine 978,4 ADC | B1:34 keskmine 57,4 koodi kõrgem. |
| Denys, 04.12, Atom A0:18 | Mediaan 1004 ADC, vahemik 996–1009 ADC | B1:34 mediaan 32 koodi kõrgem. |
| Denys, 05.12, süstlaharu ohutu oleku baasjoon | Keskmine 1025,1 ADC, vahemik 1006–1049 ADC | B1:34 keskmine 10,7 koodi kõrgem, kõik uued proovid varasemas vahemikus. |

Need on eri katsete ADC toorkoodid. B1:34 pinget ega absoluutrõhku
eraldi ei mõõdetud. Denysi 05.12 klapikatse kinnitas varasemal stendil
süstlaharu avamise atmosfääri vooluta olekus. Siinses katses jäi klapp
välja ning pumpa, UV-d ega MG400-t ei käivitatud.
[Raimo analoogskeem](https://github.com/Dennel04/data-acquisition-course/blob/645981b/data-acquisition/lab2/docs/opamp_rebuild_2026-11-14.md)
· [Lab 2 baasjoon](https://github.com/Dennel04/data-acquisition-course/blob/645981b/data-acquisition/lab2/docs/bench_session.md)
· [Denysi 04.12 märkmik](https://github.com/Dennel04/data-acquisition-course/blob/645981b/data-acquisition/lab3/data/bench_2026-12-04/README.md)
· [Denysi 05.12 mõõtmine](https://github.com/Dennel04/data-acquisition-course/blob/645981b/data-acquisition/lab3/data/safe_state_2026-12-05_160709/summary.csv).

Pärast USB-lugemist registreeris Postkontor sama Atomi värske
HTTPS-heartbeat'i kell 14:42:52 EET. Pollinguintervall oli 5000 ms.
[Makettplaadi foto](evidence/atom-adc-2026-12-06/b134-makettplaat.png)
· [ADC algread](evidence/atom-adc-2026-12-06/adc-g5.jsonl).
