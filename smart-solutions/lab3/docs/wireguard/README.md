# Lab 3 WireGuardi dokumentatsiooniplaan

Siin on tulevase seadistuse ja tõendite mall. Tunnelit pole selles
dokumentatsioonitöös paigaldatud, tulemüüri muudetud ega porte avatud.

## Tunneli lõpp-punkti valik

Põhivariant: labori ruuter algatab dropleti suunas väljamineva WireGuardi
ühenduse. Telefon on oma võtmepaariga eraldi peer.
Ruuteri mudel on ettevalmistuse järgi ASUS RT-BE58U. Paigaldatud
püsivara ja nõutav sissetulev marsruut tuleb seadmel kinnitada.
Kui ruuter seda ei toeta, lubab õpetaja tunneli lõpetada Station PC-s.
Varuvarianti ei valita enne mudeli kontrolli; selle mõju teiste seadmete
kättesaadavusele tuleb eraldi põhjendada.

| Peer | Endpoint või selle leidmise viis | Tunneli aadress | Minimaalsed AllowedIPs / marsruudid | Põhjendus ja tõend |
|---|---|---|---|---|
| Droplet | Kinnitatud avalik host ja UDP-port | `10.77.31.1/32` | ASUS, telefon ja jaama /32 nende profiilide järgi | Sõlmpunkt, tegelik seadistus TODO. |
| ASUS; vajadusel jaam | Algatab ühenduse dropletini | `10.77.31.2/32` | Dropleti ja telefoni tunneliaadressid | LAN-i ja tagasi suunamine TODO. |
| Telefon | Algatab ühenduse dropletini | `10.77.31.3/32` | Jaama /32 | Mobiilne katse TODO. |

## Ligipääs ja tulemüür

| Siht | Kas telefon vajab ligipääsu ja miks? | Minimaalne marsruut/AllowedIPs | Vajalik tulemüürireegel ja suund | Kontroll |
|---|---|---|---|---|
| Station'i leht | Jah, autenditud vaateks | Jaama /32 | Telefon → jaama TLS | TODO |
| Laua- ja tööriistakaamera | Jah, sama jaama lehe kaudu | Sama jaama /32 | Sama TLS teenus | TODO |
| MG400, AtomS3R ja XIAO otse | Ligipääs keelatud | Marsruudid puuduvad | Keela forwarding | TODO |

Iga lubatud alamvõrk põhjendatakse eraldi; üldist kogu võrgu luba ei eeldata.
AllowedIPs ei asenda teenuse autentimist ega tulemüüri.
Avalik postkontor jääb ainult kõrgtaseme HTTPS-tööde teenuseks.
Selle protsessi eraldamine tunneli juhtimisrajast ja videovoogudest: TODO.
Valitud port, endpoint, marsruudid ja tulemüür: TODO, tegelikke väärtusi siin
ette ei kirjutata. [Aadressiplaan](../network_plan.md).

## Tulevased kontrollid

| Kontroll | Meetod / ootus | Kuupäev, tulemus ja tõend |
|---|---|---|
| Telefoni positiivne katse | Mobiilne andmeside, Wi-Fi väljas, VPN sees; jaama leht avaneb | TODO |
| Telefoni negatiivne katse | Sama mobiilühendus, VPN väljas; station ja robot pole kättesaadavad | TODO |
| Välise piiri kontroll | Ainult tegelikult lubatud pordid vastavad; katse ulatus enne kokku leppida | TODO |
| Automaatne taastumine | Ruuteri reboot; tunnel taastub sekkumiseta | TODO |
| Taastumisaeg | Reboot'i ja kinnitatud ühenduse ajatemplid, vahe sekundites | TODO |
| Ühenduse hoidmine NAT-i taga | Valitud mehhanism ja põhjendus, katkestuse vaatlus | TODO |
| Katkine marsruut | Ennustus, tulemus ja taastamine [routing.md-s](../routing.md) | TODO |
| Liikumise katkestus | Ohutuskäitumine enne kaugliikumist; kolm füüsilist katset | TODO |

Liikumist sisaldav katse eeldab [ohutuskokkuleppe](../safety.md) täitmist,
ruumis olevat vastutajat ja hädastoppi. Tabel ei ole käivitamisluba.

## Saladusteta dokumentatsioon

Privaatseid WireGuardi/SSH-võtmeid, paroole, tokeneid ega toimivaid salajasi
konfiguratsioone ei panda reposse, tööriista väljundisse ega vestlusse.
Privaatvõti jääb selle loonud seadmesse. Jagatavad väljavõtted kontrollitakse
enne salvestamist ja avaldamist; saladustega QR-koode/ekraanipilte ei lisata.
Pärast päris seadistust lisa kinnitatud skeem ja puhastatud konfiguratsiooni
kirjeldus. Kadunud telefoni ligipääs tühistatakse samal päeval.

## Eeltäidetud profiilid ja ASUS-e kontrollvärav

[Droplet](droplet.conf.example) · [ASUS RT-BE58U](asus.conf.example) ·
[Telefon](phone.conf.example). Need failid sisaldavad ainult
[kandidaataadresse](../network_plan.md#asus-rt-be58u-katseplaan) ja
asendatavaid võtme/endpoint'i välju. Tee töökoopiad väljaspool repot,
loo iga privaatvõti selle seadmes ja jaga avalikud võtmed. Ära impordi
malli enne kattuvuste ja tegeliku endpoint'i kinnitamist.

ASUS dokumenteerib WireGuardi kliendi profiili impordi ja seadmete
valiku. Kontrolli RT-BE58U tegelikku püsivara, VPN Fusioni importi,
LAN-i suunamist dropletilt ja telefonilt, tagasiteed ning reboot'i
järel automaatset taastumist. Käepigistus üksi kinnitab peer'ide
ühendust. [ASUS VPN Fusioni juhend](https://www.asus.com/support/faq/1048282/).

Kui sissetulev jaama /32 või tagasitee ei tööta, peata ASUS-e variant.
Õppejõu lubatud varuvariandis on jaam ise peer ja saab ASUS-e asemel
`10.77.31.2/32`. Seo telefoni ja seire siht jaama tunneli /32-ga,
eemalda dropleti peer'ilt LAN-i /32 ja uuenda tulemüüri sihtkohti.
Kontrolli, et tee lõpeb jaamas.
Tegelik rakendus ja mõlema variandi tõendid on ootel.

## Minimaalne poliitika

| Piir | Luba pärast kinnitamist | Vaikimisi keela |
|---|---|---|
| Dropleti avalik liides | Olemasolevad Lab 2 ja haldusreeglid, lisaks ainult kinnitatud WireGuardi UDP-port. | Jaam, kaamerad ja roboti juhtimine avalikult. |
| Dropleti WG forward | Telefoni `10.77.31.3/32` → jaama `192.168.1.20/32` TCP 8443 ja ainult vastav tagasiliiklus. | Peer'ide muud omavahelised ühendused, LAN üldmarsruut ja otsetee robotisse. |
| Dropleti kohalik seire | Dropleti `10.77.31.1/32` → kinnitatud jaama /32 ICMP. Luba ainult eraldi monitoriteenusele ja vasta sellele allikale. | Avaliku postkontori protsessi väljund WG-liidesesse, tunneli peer'idele ja jaama/kaamerate aadressidele. |
| ASUS ja jaam | Eelnevad kaks sihitud voogu, kontrollitud tagasitee ja teenuse autentimine. | WAN → LAN pordisuunamine, otse Atomile, XIAO-le või MG400-le jõudmine. |

Tehniline piir dropletil vajab eraldi teenuseidentiteeti ja hostis
rakendatud väljundipoliitikat või eraldi võrguruumi. Üksnes avaliku
rakenduse API keeld ega `AllowedIPs` ei piira kohaliku protsessi
võrguteed. Kinnita enne VPN-i kasutuselevõttu blokeering tegeliku
postkontori teenuse identiteediga. Avaliku postkontori konfiguratsiooni
ei lisata jaama ega kaamerate proxy't. Jaam töötab dropletist eraldi.

## Privaatse Stationi HTTPS

[Jaama rakendus](../../private_station.py) kuulab vaikimisi aadressil
`127.0.0.1:5003`. VPN-i katserežiim vajab eraldi käivitust ja seob
HTTPS-i ainult selgelt valitud jaama aadressiga. Rakendus nõuab
kliendisertifikaati, kontrollib päris ühenduse lähteaadressi ning kasutab
eraldi operaatori- ja vaatlejakontot. Brauser laadib mõlemad vood samast
HTTPS origin'ist. Avaliku postkontori, loopback-iframe'i ega kaameraportide
suunamist pole vaja.

Enne käivitust kinnita lähteaadress, Stationi sidumisaadress ja see, et
tulemüür lubab kinnitatud telefoni /32-lt ainult Stationi TCP 8443.
ASUS-e variandis peab jaam nägema telefoni algset WireGuardi aadressi.
Kui ASUS teeb lähte-NAT-i, peata katse ja kasuta jaamas lõppeva tunneli
varianti. Tunnelipoolne teenus jääb eraldi avaliku postkontori proxy'st.

Hoia serverivõti, telefoni võti, sertifikaadid ja andmebaas väljaspool
repot. Serverisertifikaadi SAN peab sisaldama jaama tegelikku IPv4.
Telefon usaldab serveri väljastajat ning kasutab ainult sellele proovile
väljastatud kliendisertifikaati. Jaama `--client-ca` peab olema klientide
jaoks eraldi usaldusjuur. Käsk on hilisemaks katseks Lab 3 kaustas.

```sh
PYTHONPATH=../lab2 python -B private_station.py --db "$STATION_DB" --port 8443 \
  --vpn-bind "$STATION_IPV4" --vpn-peer "$PHONE_WG_IPV4" \
  --tls-cert "$STATION_CERT" --tls-key "$STATION_KEY" --client-ca "$STATION_CLIENT_CA"
```

Kontrolli telefonis samal aadressil mõlemat voogu ning vaata, et nupud
ilmuvad ainult operaatorile. Korda VPN-ita, vale lähteaadressiga ja
ilma kliendisertifikaadita. Kontrolli eraldi, et avalik postkontor ei
saa jaama ja kaamerate aadressidele ühendust. Tõrke korral peata jaama
VPN kuulaja ja taasta loopback. Kontrollid laboris on TODO.

## Kasutuselevõtt ja tagasipööre

1. Kinnita muudatuse aken, teenuste omanikud ja eraldi haldustee. Tee
   väljaspool repot varukoopia ASUS-e profiilist, dropleti marsruutidest,
   tulemüürist ja teenuse konfiguratsioonist. Kontrolli taastamise teed.
2. Kinnita plaan eraldi katsevõrgus. Lisa WG-liides, üks UDP kuulamispunkt,
   kitsas IP forwarding ja sihitud reeglid. Kontrolli, et avaliku HTTPS-i
   ning SSH olemasolev tee jääb alles. Hoia juhtimine ja kaamerad avalikult suletud.
3. Kontrolli mobiilse andmesidega VPN sees/väljas, jaama TLS-i ja
   ligipääsukeelde. Reboot'i katsel võrdle ajatempleid kuni jaama teenuse
   vastuseni. Marsruudikatse kasuta [eraldi plaanist](../routing.md#tahtlikult-katkine-marsruut).
4. Tõrke korral peata seire, keela uus ASUS-e/telefoni profiil ja eemalda
   ainult lisatud WG teenus, UDP luba, forward-reeglid ja marsruudid.
   Võrdle varukoopiaga ning kinnita SSH ja avaliku postkontori taastunud seis.

## 48 tunni seire pärast loa saamist

Kasuta Linuxi dropletil kinnitatud liidest, arvulist seiresihti ning UTC
algust. Määra muutujad tegelikest katseandmetest. Logi ja selle
`.state.json` peavad olema samas privaatses püsikaustas väljaspool repot.

```sh
umask 077
python3 tools/tunnel_monitor.py monitor --allow-live \
  --log "$WG_LOG" --start "$WG_START_UTC" \
  --interface "$WG_INTERFACE" --target "$WG_TARGET" --timeout 3
python3 tools/tunnel_monitor.py analyze --log "$WG_LOG" --start "$WG_START_UTC"
```

Taaskäivitamisel kasuta sama ajavahemikku, sihti, liidest, timeout'i ja
failipaari. ICMP vastus hindab seiresihti ega mõõda kaamera ega juhtimise
latentsust. Säilita anonüümitud tulemused ja märgi puuduvad proovid.
[Metoodika](../measurements.md#tunneli-48-tunni-logi).
