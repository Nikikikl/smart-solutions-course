# Nutikad Lahendused · Labor 4 — Ühine andmebaas ja töövoo salvestaja

**Tellimine** 27.11.2026 · **Esimene kaitsmine** 10.12.2026 veebis

Jaam saadab ühe kirje tsükli kohta kõigi meeskondade ühisesse andmebaasi. Operaator õpetab jaama lehel poosid ja tegevused, salvestab töövoo JSON-i ja saab selle sama jaama kaudu uuesti läbi mängida. Üks operaator juhib robotit. Vaatlejad ja MCP klient saavad ainult lugeda.

[Õppejõu täielik ülesanne](https://github.com/KKallas/Narva-subjects/blob/main/EST/2026-27/Smart%20Solutions/Smart%20Solutions%20%5BLab%204%5D%20EST.md) · [Ametlik kokkuvõte](https://github.com/KKallas/Narva-subjects/blob/main/EST/2026-27/Smart%20Solutions/Smart%20Solutions%20%5BLabor%204%20kokkuv%C3%B5te%5D%20EST.md)

## Seis 15.11.2026

Valmis on dokumentatsiooni kavand. [Andmehõive 27-väljaline kirje](docs/record.md) on **PROPOSED**. [CAD-i kandidaat ja vahetuslogi](docs/integration.md#cad-i-vahetus) on ettepanekud. Lab 4 teenuste, püsivara ja töövoo rakendus ning kõik Lab 4 vastuvõtukatsed on ootel.

Lab 2 tõend näitab avalikku `letter A` ahelat, mõlemat `display_image` tööd, tõrjutud käske ja aegunud tööd, Atomi `stale/offline` olekut, kolme Wi-Fi taastumist ning mõlemat kohalikku kaamerat. Lab 3 WireGuardi, fail-safe'i, UV ja klapi katsed ning Lab 4 MQTT katsed on lahtised. [Lab 2 tõendid 15.11](https://github.com/Dennel04/smart-solutions-course/blob/3d3743326901ca48b8f9d1868fce8b4ed3d90f69/smart-solutions/lab2/README.md#praegune-seis-15112026) · [Lab 3](../lab3/README.md)

## Seis 29.11.2026

**IMPLEMENTED** on loopback Stationi töövoo salvestaja, jagatud operaatorilukk, Atomi BENCH järjekord, tsükli validaator, püsipuhver, failiteenus, MQTT salvestaja ja lugemiseks mõeldud MCP. Ühine kirje on endiselt **PROPOSED**. Kodune režiim kasutab ainult sünteetilisi sündmusi ja virtuaalseid poose. Tähis **PHYSICALLY-VERIFIED** vajab laboritõendit.

## Kodune käivitus

Allolev macOS-i käik kasutab Python 3.11, C kompilaatorit ja `make` käsku. Homebrew'ga saad Pythoni vajaduse korral käsuga `brew install python@3.11`. Mosquitto 2.0.22 ehitatakse värskesse ajutisse kausta samade valikutega nagu koduses katses. [Pythoni pakett](https://formulae.brew.sh/formula/python@3.11)

Käivita repo juurkaustas.

```sh
(
  set -e
  lab4_tmp="$(mktemp -d /tmp/lab4-demo.XXXXXX)"
  python3.11 -m venv "$lab4_tmp/venv"
  lab4_python="$lab4_tmp/venv/bin/python"
  "$lab4_python" -m pip install -r smart-solutions/lab4/server/requirements.txt
  curl -fL https://mosquitto.org/files/source/mosquitto-2.0.22.tar.gz -o "$lab4_tmp/mosquitto.tar.gz"
  printf '%s  %s\n' 2f752589ef7db40260b633fbdb536e9a04b446a315138d64a7ff3c14e2de6b68 \
    "$lab4_tmp/mosquitto.tar.gz" | shasum -a 256 -c -
  tar -xzf "$lab4_tmp/mosquitto.tar.gz" -C "$lab4_tmp"
  lab4_broker="$lab4_tmp/mosquitto-2.0.22/src/mosquitto"
  make -j4 -C "$lab4_tmp/mosquitto-2.0.22/src" WITH_TLS=no WITH_CJSON=no \
    WITH_WEBSOCKETS=no WITH_DOCS=no WITH_SRV=no WITH_UNIX_SOCKETS=no
  export PYTHONPATH="$PWD/smart-solutions:$PWD/smart-solutions/lab2:$PWD/smart-solutions/lab3"
  "$lab4_python" -m lab4.server.local verify --workdir "$lab4_tmp/verify" \
    --mosquitto "$lab4_broker" --plaintext-test-passwords
  "$lab4_python" -m lab4.server.local serve --workdir "$lab4_tmp/serve" \
    --mosquitto "$lab4_broker" --plaintext-test-passwords
)
```

`verify` kasutab kaht sünteetilist meeskonda ning kirjutab töökausta loenduse, lähtekirjete CSV, manifesti, algfailid ja andmebaasid. `serve` küsib terminalis kaks kohalikku parooli ja avab jaamalehe aadressil `http://127.0.0.1:5003`. Anna terminalis `recover FENCE`, võta brauseris juhtimine, laadi näidis ja anna `permit JOB`. Seejärel mängi töövoog läbi. Kõik kuulajad kasutavad loopback-aadressi. Sama `serve` töökausta saab hiljem uuesti avada. Ootel kirjete saatmine jätkub. Lõpetamata alguskanded paistavad jaamalehel ja vajavad kohalikku otsust. Katses ehitatud broker kasutab ajutisi ühekordseid kasutajaid kaitstud ajutises kaustas. Pakendatud Mosquitto ja `mosquitto_passwd` korral käivita mõlemad Python käsud ilma lülititeta `--mosquitto` ja `--plaintext-test-passwords`.

## Kodused tõendid ja labori eeltingimused

- **SOFTWARE-TESTED.** Mosquitto katses salvestati 500 erinevat sünteetilist kirjet. Esimene salvestuskinnitus jäeti tahtlikult saatmata ja broker katkestati. Pärast taastumist kontrolliti puuduvaid ja ootamatuid võtmeid, duplikaate ning 1000 faili räsi. 29.11 katses tehti 501 saatmiskatset. Saabunud kordusi oli üks ning kaotatud võtmeid, üleliigseid võtmeid, topeltridu ja ootel kirjeid oli null. Kõigi 500 tsükli töövoosammud käivitati otse `Scene`-is. Kirjed ja failid lõi `SyntheticCycles`. Workflow Recorderi ajastatud esitus läbis eraldi 20 korduse katse. [Loenduse JSON](evidence/synthetic-report.json) · [Katsetõendid](evidence/home-tests.md)
- **SIMULATION-TESTED.** Sama töövoo 20 sõltumatut esitust andsid sama poosi, samad virtuaalsed klaasid ja samad sammud. Kontrolliti kahte operaatorit, vaatlejat, korduspiletit, aegumist, Stopi, side- ja kaamerakatkestust, taaskäivitust ning võistlevat Lab 2 taasesitust.
- **SOFTWARE-TESTED.** Ühise püsivara native-katsed ja viis ESP32 koostet läbisid. MCP testklient kontrollis nelja tööriista ja keeldumist. Codex CLI vastas kolmele küsimusele ühe `status` kutsega. [Atomi koostejuhis](firmware/README.md) · [MCP](docs/mcp.md)
- **TODO laboris.** Kinnita andmeleping, inventuur ja ühise lüüsi piirid. Rakenda ja kontrolli tegelik VPN ja dropleti kontoõigused, füüsiline fail-safe, välkmälu toitekao taastumine, kaamerad, tööriist ja kalibratsioon. Kinnita kohalik ohutus enne liikumiskatset. Töövoo päriskatsed, teise meeskonna vastuvõtt ning pärisandmed vajavad osalejaid ja seadmeid.

## Kontrollnimekiri

Punktid on õppejõu täisteksti järjekorras. Lisa täidetud punkti juurde kuupäev, arvud ühikutega ja tõendiviide.

| Nr | Nõue | Seis ja tõend või TODO |
| --- | --- | --- |
| 1 | Andmehõive ja kõik meeskonnad kinnitavad kirje kuju, välja ühiku ja päritolu. | [27 välja](docs/record.md) on kirjas. Ühine kinnitus ja versioon on TODO. |
| 2 | Ühine dropleti andmebaas ainult tunnelis, meeskonnal oma konto ja õigus ainult oma kirjetele. | Kahe tiimi [MQTT ACL](docs/mqtt.md) ja [SQLite](docs/database.md) kontrollitud loopbackis. Droplet ja tunnel on TODO. |
| 3 | Jaam saadab iga tsükli ja droplet salvestab selle õige meeskonnatunnusega. | [Andmetee ja salvestuskinnitus](docs/mqtt.md#salvestuskinnitus). Otsast lõpuni kontrollitud koduses katses. Dropleti tõend on TODO. |
| 4 | 500 kirje puhul on teada saadetud, saabunud ja topelt kirjete arv. Kaod 0. | [Loendusmeetod](docs/buffering.md#500-kirje-kontroll). 500 sünteetilist kirjet, 0 kadunud võtit. Dropleti katse on TODO. |
| 5 | Jooksu keskel katkeb tunnel ja teises katses Atomi toide. Ootel kirjed saabuvad ilma topeltreata. | [10 minuti ja Atomi toite katsed](docs/buffering.md#taastumiskatsed). Brokeri taaskäivitus, salvestaja kliendi asendamine ja püsipuhvri uuesti avamine läbisid katse. Päris VPN ja Atomi toitekatse on TODO. |
| 6 | Jaama lehel saab õpetada punkti ja tegevust, salvestada ning mängida. Töövoog on repo JSON. | [Failikuju](docs/workflow.md) ja [töövoofailide kaust](workflows/README.md). Salvestaja ja näidis-JSON töötavad simulatsioonis. Päriselt õpetatud fail on TODO. |
| 7 | Sama töövoog mängib 20 korda järjest sama tulemusega. | [Katseplaan](docs/workflow.md#töövoo-katsed). 20/20 ühesugust simulatsiooni. Päris kordused on TODO. |
| 8 | Üks kasutaja juhib, teine vaatleb. Luku vabastamise kord on kirjas ja katsetatud. | [Reeglid ja kahe brauseri katse](docs/operator_lock.md). Mock-lüüsi katsed läbisid. Päris lüüs ja kohaliku vastutaja katse on TODO. |
| 9 | Jaamas on neli lugemistööriista, vaikimisi kinni, salajase lingi ja automaatsulgemisega. Kutsed logis. | [MCP kavand](docs/mcp.md). Neli tööriista ja audit kontrollitud protokollikliendiga. VPN-i katse on TODO. |
| 10 | Keelatud kutse ja kinnine ligipääs vastavad arusaadava lausega. | [Vastusetekst ja kontroll](docs/mcp.md#ligipääs-ja-keeldumine). Testklient kontrollis keelde. VPN-i ligipääs on TODO. |
| 11 | Agent vastab ainult lingi kaudu kolmele küsimusele. Vastused ja kutseloendus on kirjas. | [Küsimused ja võrdlus](docs/mcp.md#vastuvõtukatse). Codex CLI vastas loopbackis kolmele küsimusele ühe kutsega. VPN-i katse on TODO. |
| 12 | Teine meeskond salvestab ja mängib töövoo läbi alla 5 minuti, kõrvalise abita. | [Ajavõtt ja märkmed](docs/workflow.md#töövoo-katsed). Meeskond, aeg ja tagasiside on TODO. |
| 13 | Lab 3 ohutuskokkulepe täpsustab, kes tohib töövoogu kaugelt käivitada. | [Lab 4 täiendus](docs/safety.md) on kirjas. Isiklikud kinnitused ja kaugkäivituse eeltingimused on TODO. |
| 14 | 27.11 tellimus on `docs/bom.md`-s. | [Inventuur ja tellimuse tööleht](docs/bom.md). Tähtaeg möödus. Tellimuse tegelik seis vajab kinnitust. |
| 15 | Repo, arenduspäevik ja tag `smart-solutions-lab4`. | Dokumentatsioon ja päeviku jaotis on olemas. Kodune prototüüp ja katsed on kirjas. Meeskonna kanne, laboritõendid ja esitamise tag on TODO. |

## Tööfailid

- [Arhitektuur ja skeem](docs/architecture.md) · [Kursuste integratsioon ja lähterevisjonid](docs/integration.md)
- [Kirje](docs/record.md) · [MQTT](docs/mqtt.md) · [Andmebaas](docs/database.md) · [Püsipuhver ja kaoloendus](docs/buffering.md)
- [Töövoo JSON ja valideerimine](docs/workflow.md) · [Töövoofailide kaust](workflows/README.md) · [Operaatorilukk](docs/operator_lock.md)
- [Lugemiseks mõeldud MCP](docs/mcp.md) · [Ohutuskokkulepe](docs/safety.md) · [Inventuur ja tellimus](docs/bom.md)

## Tööjärjekord

1. **Enne laborikatset.** Vaata üle [kodused katsetõendid](evidence/home-tests.md). Kooskõlasta ühine kirje, failitõendid, MQTT kinnitus, CAD-i sidumine ja töövoo piirid.
2. **Laboris.** Tee inventuur ja kinnita 27.11 tellimise seis. Kontrolli Lab 3 võrku ja ohutust, jaama ühendusi, flashi, kalibratsiooni ja viie klaasi paigutust. Käivita uus töövoog esmalt lokaalsel 20% kuivkäigul. Kogu 500 kirje loendus, kaks katkestuskatset, 20 kordust, luku-, MCP- ja teise meeskonna katse. Kaugkäivitus eeldab [ohutuskokkuleppe](docs/safety.md) kinnitamist ja kohalikke tõendeid.
3. **Esitamisel.** Seo tulemused kontrollnimekirjaga. Lisa kuupäevad, tegelikult kasutatud vahendid, tõendid ja lahtise töö põhjused. Tee esitamise tag, kui repo ja päevik on valmis.

## Kaitsmise ettevalmistus

Planeeri 15 minutit. Näita skeemil avaliku postkontori ja privaatse salvestustee piiri. Lase õppejõul töövoog ise salvestada ja läbi mängida. Näita ohutus katseseisus tunneli katkestust ning võtmete ja loenduse vastavust pärast taastumist. Proovi operaatorilukku kahes brauseris. Ava ajutine MCP link ja lase agendil vastata õppejõu küsimusele. Hoia käepärast 20 korduse logi, teise meeskonna ajavõtt, ohutuskinnitused ja arenduspäevik.

Esitamiseks lisa Git-repo link ja tag `smart-solutions-lab4`. Pane valmis töötavad lähtefailid ja püsivara, paroolideta teenuseseadistuse kirjeldus, JSON-töövood ning katsetõendid. Kodune teostus ja laboritõendid on vastavalt kontrollnimekirja seisule.

## Arenduspäevik

Lisa pärast iga töösessiooni uus kanne. Meeskond märgib kuupäeva, osalejad, tegevuse, tõendid koos mõõtarvude ja ühikutega ning lahtise järgmise sammu.

**15.11.2026 · dokumentatsiooni ettevalmistus**

Codex võrdles õppejõu 15 kontrollpunkti kolme kursuse repodega ja sidus Lab 4 kavandi Andmehõive kirje ning CAD-i vahetuslogiga. Meeskonna kinnitused, rakendus ja mõõteread lisanduvad pärast asjaomaseid töid ja katseid.

**29.11.2026 · kodune tarkvarakatse**

Lisasime olemasolevale Lab 3 jaamale Lab 4 töövoo salvestaja ja lugemiseks mõeldud MCP-liidese. Eraldi Atomi BENCH-kooste lisas püsiva sündmusejärjekorra. Kohalikus Mosquitto katses salvestus 500 sünteetilist kirjet 501 saatmiskatsega. Pärast esimese salvestuskinnituse tahtlikku ärajätmist ja brokeri taaskäivitust saabus üks kordustarne. Kadunud võtmeid ja topeltridu oli null. Kõigi 1000 faili SHA‑256 kontroll õnnestus. Sama algseisuga töövoog andis 20 simulatsioonis sama lõppasendi, klaaside jaotuse ja tegevusjada. Codex CLI vastas kolmele küsimusele ühe `status` kutsega. Lab 4 läbis 46 Python-testi, ühine püsivara 114 native-testi ja kõik viis ESP32 koostet õnnestusid. Laboris tuleb kinnitada andmeleping, seadmete ühendused, füüsiline ohutus ning VPN-i ja Atomi toitekatse.
