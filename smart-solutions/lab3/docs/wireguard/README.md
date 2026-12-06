# Lab 3 WireGuardi dokumentatsiooniplaan

Siin on Lab 3 WireGuardi plaan ja kontrollitud katsetulemused. ASUS-e ja
dropleti tunnel ja dropleti diagnostiline tee MacBookini on kontrollitud.
Androidis on kinnitatud privaatne HTTPS-ligipääs mobiilivõrgust
VPN-iga ja jaamalehe ligipääsukeeld VPN-ita.
Pärisjaama katsed ja 48 tunni seire on ootel.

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
| Droplet | `narva2.roboarena.org:51820/udp` | `10.77.31.1/32` | ASUS-e peer'il `10.77.31.2/32` ja ajutiselt jaama `192.168.1.20/32` | `wg-lab3` on aktiivne. |
| ASUS; vajadusel jaam | Algatab ühenduse dropletini | `10.77.31.2/32` | Dropleti `10.77.31.1/32` ja telefoni `10.77.31.3/32` | Käepigistus, dropleti ICMP-tee ja telefoni HTTPS-i tagasitee on kinnitatud. |
| Telefon | Algatab ühenduse dropletini | `10.77.31.3/32` | Jaama /32 | [Privaatne näidisleht avanes](#telefoni-vpn-katse-05122026). |

## Ligipääs ja tulemüür

| Siht | Kas telefon vajab ligipääsu ja miks? | Minimaalne marsruut/AllowedIPs | Vajalik tulemüürireegel ja suund | Kontroll |
|---|---|---|---|---|
| Station'i leht | Jah, autenditud vaateks | Jaama `192.168.1.20/32` | Telefon `10.77.31.3/32` → jaama TCP 8443 ja vastusliiklus | 05.12 Androidi mobiilne andmeside, Wi-Fi väljas: leht HTTP 200; mTLS-i ja vale lähteaadressi tõrked kontrolliti allpool. |
| Laua- ja tööriistakaamera | Jah, sama jaama lehe kaudu | Sama jaama `/32` | Sama TLS teenus | Päriskaamerate VPN-vood mõõdeti Androidis; [mõõtmised](../measurements.md#päriskaamerad-androidis-05122026). MG400 ei liikunud. |
| MG400, AtomS3R ja XIAO otse | Otsene ligipääs pole vajalik | Telefonile ei lisatud nende seadmete otsesihtmarsruute | Lubatud on ainult dokumenteeritud Stationi teenus; kogu välise ligipääsu kontroll pole tehtud | Roboti, Atomi ja XIAO otseligipääsu katse on TODO; XIAO kasutati jaamaga USB kaudu. |

Iga lubatud alamvõrk põhjendatakse eraldi; üldist kogu võrgu luba ei eeldata.
AllowedIPs ei asenda teenuse autentimist ega tulemüüri.
Avalik postkontor jääb ainult kõrgtaseme HTTPS-tööde teenuseks.
04.12.2026 piirati Postkontori teenuse `smart-solutions-lab2.service`
võrgupääs systemd lisaseadega loopback'ile. Pärast lühikest teenuse
taaskäivitust vastasid nii kohaliku HTTP kui ka avaliku HTTPS-i
`/health` päringud koodiga 200. Teenuse cgroup'is töötas loopback-ühendus ning sama hosti
avalikule IP-le suunatud TCP-ühendus aegus. Sama kontrollühendus
väljaspool cgroup'i õnnestus. Tulemüür lubab WireGuardi jaoks `51820/udp` liidesel
`eth0`. Jaamani on lubatud [diagnostiline ICMP](#jaama-icmp-katse-05122026)
ja telefoni HTTPS. IPv4 edastus on sisse lülitatud ainult `wg-lab3`
liidesel. [Aadressiplaan](../network_plan.md).

## ASUS-e ja dropleti ühenduse kontroll 04.12.2026

Kellaajad on Tallinna aja järgi (EET). Dropletil paigaldati
`wireguard-tools` ja seadistati `wg-lab3`. ASUS-e VPN Fusionisse
imporditi ja aktiveeriti profiil `NarvaLab-WireGuard`. Profiili
seade `Enable NAT` oli `OFF`. [Ruuteri seaded](../network_plan.md#asus-e-seadistus-04122026).

| Kontroll | Vaadeldud tulemus |
|---|---|
| Käepigistuse uuenemine | Dropletis registreeriti ASUS-e käepigistused kell 18:51:42, 18:53:48 ja 18:55:55. Lühikese kontrolli ajal suurenesid mõlema suuna baidiloendurid. |
| ICMP dropletilt ASUS-ile | `ping -n -I wg-lab3 -c 3 -W 2 10.77.31.2`, kell 18:54:54. Saadeti 3 päringut, vastuseid 0. Jätkukontrollis oli `wg-lab3` liidesel näha väljuvat Echo Requesti, Echo Replyd ei nähtud. Vastuse puudumise põhjus jäi kinnitamata. |
| `PersistentKeepalive = 25` | Dropleti `eth0` liidesel vaadeldi kolme ASUS-elt tulnud tühja WireGuardi andmepaketti. Vahed olid 25,091 s ja 25,088 s. |
| Dropleti automaatkäivitus | `wg-quick@wg-lab3.service` on `enabled` ja `active`. Teenuse käivitusaeg ja liidese indeks jäid samaks. Dropletit ei taaskäivitatud. |
| ASUS-e taaskäivitus | Kasutaja vajutas `Reboot` kell 19:01:29. Wi-Fi ja WireGuard taastusid automaatselt. VPN Fusion näitas kell 19:03:47 olekut `Connected`, ilma et kasutaja oleks profiili uuesti aktiveerinud. Vaadeldud taastumisaja ülempiir oli 2 min 18 s (138 s). |
| Käepigistus pärast taaskäivitust | Eelmise vaatluse viimane proov oli kell 19:01:18. Kell 19:06:06 näitas droplet viimaseks käepigistuseks 19:05:04 (215 s pärast `Reboot`-i). Täpne esimese käepigistuse aeg jäi vaatluste vahele. Jätkuvaatlus kestis 19:06:31–19:11:33. Droplet registreeris järgmised käepigistused kell 19:07:10, 19:09:15 ja 19:11:21. Mõlema suuna baidiloendurid suurenesid. |
| VPN Fusioni `Default Connection` | `NarvaLab-WireGuard` oli märgitud vaikeühenduseks. Imporditud profiilis oli `AllowedIPs = 10.77.31.1/32`. ASUS-e Wi-Fi kaudu said Macist IPv4 ja kehtiva TLS-iga `example.com`, `www.iana.org` ja Lab 2 postkontori `/health` kõik HTTP 200. Maci vaikelüüs oli ASUS. See kontroll hõlmas veebi ja postkontori terviseotspunkti. Atomi tööde pollimist ei katsetatud. |

Käepigistus ja keepalive-paketid kinnitavad WireGuardi ühendust. Jaama
marsruuti, telefoni ligipääsu ja pikaajalist kättesaadavust selles katses ei mõõdetud.

## ASUS-e püsivara ja WireGuard 05.12.2026

Kasutaja nägi ASUS-e haldusliideses versiooni `3.0.0.6.102_40338`.
04.12.2026 oli kinnitatud `3.0.0.6.102_39263`. Uuenduse täpne aeg
ja põhjus on teadmata.

Droplet näitas ASUS-e viimast käepigistust kell 10:54:32 EET,
päringu ajal kümne sekundi vanusena. Loendurid näitasid saadetud ja
vastuvõetud liiklust. `wg-quick@wg-lab3.service` oli aktiivne ja
automaatkäivitusega. IPv4 ja IPv6 edastus olid väljas.
Selle kontrolli ajal ASUS-t ega dropletit ei taaskäivitatud.

## Jaama ICMP-katse 05.12.2026

Dropletil lisati töötavale ASUS-e peer'ile jaama `192.168.1.20/32`.
Sama aadressi marsruut valis `wg-lab3` ja lähteaadressi `10.77.31.1`.
Eraldi nftables'i reegel lubas ainult juurkasutaja märgistatud ICMP
Echo Requesti ja selle Echo Reply. MacBook vastas tunnelis oma
LAN-aadressilt. IPv4 ja IPv6 edastus jäi välja.

| Kontroll | Tulemus |
|---|---|
| Droplet → MacBook, kell 11:07:10 EET | 3 päringut ja 3 vastust liidesel `wg-lab3`. RTT min/keskmine/max 29,464 / 30,354 / 31,068 ms. |
| Postkontori cgroup → MacBook | Sama diagnostika ei saanud vastust. `wg-lab3` jäädvustuses oli 0 päringut ja 0 vastust. |
| Postkontori cgroup → loopback | Kohalik `/health` vastas HTTP 200. |
| Postkontori cgroup → dropleti avalik IP | TCP-ühendus aegus. Kontrollühendus väljaspool cgroup'i õnnestus. |
| Olemasolevad avalikud teenused | MacBookist õnnestus uus SSH-ühendus. Lab 2 avalik HTTPS-i `/health` vastas HTTP 200 ja TLS-i kontroll õnnestus. |

Muudatused jäid tööolekusse. Püsiv WireGuardi konfiguratsioon jäi
samaks. Varukoopia on dropletil juurkasutaja privaatses kataloogis.
Tagasipöördel eemalda lisatud /32 marsruut ja diagnostikatabel ning
taasta ASUS-e peer'i `AllowedIPs = 10.77.31.2/32`.

## Telefoni VPN-katse 05.12.2026

ASUS-e AllowedIPs sisaldas kontrollis dropleti `10.77.31.1/32` ja
telefoni `10.77.31.3/32`. Jaam nägi telefoni algset lähteaadressi.
Dropleti tööolekus lisati telefoni peer ja /32 marsruut.
Lubatud oli ainult telefoni TCP-ühendus jaama porti 8443 koos
selle vastusliiklusega. Teised `wg-lab3` edastused ning telefoni
otseühendused dropleti kohalike teenustega olid blokeeritud.
Jaama diagnostiline ICMP jäi tööle.

| Kontroll | Tulemus |
|---|---|
| Android → jaam | Jaama logis oli `10.77.31.3` avalehel kell 14:41:23 ning `table` ja `tool` näidisvoogudel kell 14:41:24 EET. Kõik kolm vastasid HTTP 200. Kasutaja kinnitas, et Wi-Fi oli väljas ning mõlemad vood olid mobiilse andmeside ja VPN-iga nähtavad. |
| WireGuard | Droplet näitas ASUS-e käepigistust kell 14:45:44 ja Androidi käepigistust kell 14:45:47 EET. TCP 8443 loendurid kasvasid mõlemas suunas. |
| mTLS | Kliendisertifikaadita lokaalne katse jaama 8443 kuulajale tõrjuti TLS-is. Kehtiva kliendisertifikaadiga, kuid valelt lähteaadressilt sai katse HTTP 403. |
| Lab 2 ja Postkontor | Uus SSH-seanss õnnestus. Avalik HTTPS-i ja kohalik loopback'i `/health` vastasid HTTP 200. Postkontori cgroup'ist tehtud TCP-katse jaama porti 8443 aegus ning `wg-lab3` jäädvustuses oli 0 selle katse paketti. |
| Väline ligipääs VPN-ita | Pärast WireGuardi väljalülitamist ei avanenud jaama leht Androidis. Tulemus on kasutaja vaatluse põhjal. |

Katse kasutas näidiskaameraid. MG400, päriskaamerad ja 48 tunni seire
jäid katse ulatusest välja. Dropleti telefoni seadistus on ajutine
tööolek ja püsiv WireGuardi fail jäi samaks.

## Tulevased kontrollid

| Kontroll | Meetod / ootus | Kuupäev, tulemus ja tõend |
|---|---|---|
| Telefoni positiivne katse | Mobiilne andmeside, Wi-Fi väljas, VPN sees; jaama leht avaneb | [Leht ja näidisvood kinnitatud](#telefoni-vpn-katse-05122026); päriskaamerate mõõtmised on [eraldi](../measurements.md#päriskaamerad-androidis-05122026). |
| Telefoni negatiivne katse | Sama mobiilühendus, VPN väljas; jaam ja robot pole kättesaadavad | [Jaamaleht ei avanenud](#telefoni-vpn-katse-05122026); roboti välise kättesaamatuse katse on TODO. |
| Välise piiri kontroll | Ainult tegelikult lubatud pordid vastavad; katse ulatus enne kokku leppida | Lehe VPN-ita kontroll ja valitud cgroup'i ühendustestid on kirjas eespool; täielik lubatud/keelatud portide kontroll on TODO. |
| Automaatne taastumine | Ruuteri reboot; tunnel taastub sekkumiseta | [Kinnitatud 04.12.2026](#asus-e-ja-dropleti-ühenduse-kontroll-04122026) |
| Taastumisaeg | Reboot'i ja kinnitatud ühenduse ajatemplid, vahe sekundites | VPN Fusioni vaatluse järgi kuni 138 s. Esimese käepigistuse täpne aeg on teadmata. |
| Ühenduse hoidmine NAT-i taga | `PersistentKeepalive = 25` ja dropletil vaadeldud pakettide ajad | [04.12.2026 lühivaatlus](#asus-e-ja-dropleti-ühenduse-kontroll-04122026) |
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
võrguteed. [Cgroup'i kontroll](#jaama-icmp-katse-05122026) kinnitas
loopback'i eralduse pärast diagnostilise jaamamarsruudi lisamist.
Korda kontrolli, kui telefoni suunamine lubatakse. Avaliku postkontori konfiguratsiooni
ei lisata jaama ega kaamerate proxy't. Jaam töötab dropletist eraldi.

## Privaatse Stationi HTTPS

Jaamaks valiti [MacBook](../network_plan.md#macbook-jaamana-05122026).
MacBook sai ASUS-e DHCP-lt aadressi `192.168.1.20`. Kasuta seda
HTTPS-i sidumisaadressina. Telefoni kinnitatud aadress on `10.77.31.3`.
Varasem HTTPS-katse kasutas kaht näidisvoogu. Allolev käsk avab Denysi
Lab 1 operaatorilehe ja kasutab [Lab 2 kaameraallikaid](../../../lab2/docs/cameras.md).

[Jaama rakendus](../../private_station.py) kuulab vaikimisi aadressil
`127.0.0.1:5003`. VPN-režiim seob HTTPS-i ainult valitud jaama aadressiga.
Rakendus nõuab kliendisertifikaati ja kontrollib ühenduse lähteaadressi.
Vaatleja näeb eelvaadet ja kaameraid. Operaator saab lisaks käivitada
tekstijoonistuse kuivkäigu. Operaatorileht laadib `/cameras/` kaudu mõlemad
vood samalt HTTPS-aadressilt. Avalik postkontor ja kaamerad jäävad eraldi.

Enne käivitust kinnita lähteaadress, Stationi sidumisaadress ja see, et
tulemüür lubab kinnitatud telefoni /32-lt ainult Stationi TCP 8443.
ASUS-e variandis peab jaam nägema telefoni algset WireGuardi aadressi.
Kui ASUS teeb lähte-NAT-i, peata katse ja kasuta jaamas lõppeva tunneli
varianti. Tunnelipoolne teenus jääb eraldi avaliku postkontori proxy'st.

Hoia serverivõti, telefoni võti, sertifikaadid ja andmebaas väljaspool
repot. Serverisertifikaadi SAN peab sisaldama jaama tegelikku IPv4.
Telefon usaldab serveri väljastajat ning kasutab ainult sellele proovile
väljastatud kliendisertifikaati. Jaama `--client-ca` peab olema klientide
jaoks eraldi usaldusjuur. Käivita Lab 3 kaustast olemasolevas Python 3.11+
keskkonnas. Peata enne porti 8443 kasutav varasem näidisjaam.

```sh
PYTHONPATH=../lab2:../lab1/src python -B private_station.py \
  --operator-station --db "$STATION_DB" --port 8443 \
  --vpn-bind "$STATION_IPV4" --vpn-peer "$PHONE_WG_IPV4" \
  --tls-cert "$STATION_CERT" --tls-key "$STATION_KEY" --client-ca "$STATION_CLIENT_CA"
```

Käsk kasutab vaikimisi näidisallikaid. Ühenda laborikatsel Verbatimi
lauakaamera ja XIAO tööriistakaamera MacBooki USB-portidega.
Luba vajaduse korral kaamera kasutamine macOS-i terminalile ja kinnita
Verbatimi OpenCV indeks ning XIAO `/dev/cu.*` port. Kasuta selleks
olemasolevat Lab 2 keskkonda OpenCV ja PySerialiga. Lisa samale käsule
`--real-cameras --usb-device "$TABLE_DEVICE" --xiao-port "$XIAO_PORT"`.
Kui XIAO-l töötab Lab 2 Wi-Fi püsivara, saab USB-pordi asemel anda kinnitatud
kohaliku `--xiao-snapshot-url` väärtuse. Kasuta korraga üht XIAO allikat.

Vaata enne liikumiskatsete lubamist, et lauakaamera katab kogu tööala,
lähivaade näitab tööriista ja USB-kaablid jäävad roboti ulatusest välja.
Kontrolli mõlemat pilti telefonis sama HTTPS-aadressi kaudu.
Mõlemad päriskaamerad ja Hub avanesid telefonis mobiilse andmeside ja
VPN-i kaudu. [Kaameramõõtmised](../measurements.md#mõlemad-kaamerad-vpn-i-kaudu).
Pordi taasavamist pärast dropleti taaskäivitust käsitle eraldi. Dropleti
tulemüüri ja forwarding'u püsivus vajab veel kinnitamist.

### MG400 Station Hub simulatsioonis

Ekspordi [ühilduva CAD-i revisjoni](https://github.com/Dennel04/3d-printing-course/commit/ed5c8a973ce4f934ef10ad2800341661739ecef0)
Hubi, Lab 2, simulaatori ja mudelite kataloogid
`git archive` abil privaatsesse töökausta väljaspool Git-repot. Kasuta
Hubi ja Lab 2 Pythoni sõltuvusi. Töökoopia `lab2/slot-picker/layout.json`
väljad `camera_port` ja `pressure_port` peavad olema `null`, ka Hubi
enesetestide jaoks. Lisa eelnevale jaama käsule
`--hub-root "$HUB_COPY/3d-print"`. Enne kontrolli saab 3D-vaate luua
Hubi töökoopias olemasoleva `sim/export_viewer.py` skriptiga. Kaamera vahekaart kasutab jaama olemasolevat kaht voogu.

Hub käivitub ainult simulatsioonis, Motion väljas. Jaama terminali
`recover FENCE` avab simulatsiooni luku. Operaatori Motion võtab sama
omandiluku, mida kasutab Lab 2 töö taasesitus. Vaatleja näeb Hubi ja pilte.
Lingi või lauakaamera kadumisel katkestab jaam simulatsiooni. Uus töö vajab
kohalikku taastamist. Tagasipöördeks käivita senine jaam ilma
`--hub-root` argumendita.

Koduses ettevalmistuses uuendati MacBooki privaatne Hubi töökoopia
revisjonile `e24f4f9`. Kaamera ja rõhu jadapordid on Hubi paigutusfailis
`null`. Jaama kohalik käivitus kasutab vaikimisi näidiskaameraid ning Real
on välja lülitatud. VPN-i aadressid ja mTLS jäävad jaamas samaks. Hubi
kaitstud marsruute ja omandilukku kontrolliti Flaski testkliendiga.
Koduvõrgus jaama laboriaadressil kuulajat ei avatud.

### Päris MG400 jaama kaudu

Ekspordi Hub uuest CAD-i revisjonist [`e24f4f9`](https://github.com/Dennel04/3d-printing-course/commit/e24f4f91e4a5288490c52e0c8d22908c5fdd144d) samamoodi nagu
simulatsiooni jaoks. Uusi Pythoni sõltuvusi ei ole. Enne käivitust:
MG400 on ASUS-e LAN-is aadressiga `192.168.1.6`.
mg400-base server, eraldi Hub ja DobotStudio ei tööta.
Ruumis on inimene hädastopi juures. Mõõda praeguse tööriista madalaim
lubatud Z ja kasuta seda väärtusena `Z_FLOOR`.

Latentsusseeria ajaks käivita Lab 2 kaustas teises terminalis
`python -m src.motion_watch --out data/motion_events.csv`.
Lisa jaama käsule:

```sh
  --real-mg400-z-floor "$Z_FLOOR" \
  --latency-out data/latency_vpn.csv --latency-connection "$CONNECTION"
```

Kohalikus seerias kasuta faili `data/latency_local.csv` ja telefoni
LAN-aadressi argumendiga `--vpn-peer`. Ilma mõõtmiseta jäta
`--latency-*` argumendid ära. Jaama terminalis sisesta `recover FENCE`
ja seejärel `real FENCE`. Jaam ühendab ja lubab roboti 20% kiirusega.
Telefonis lülita sisse Motion ja hoia liigutuse nuppu. Stop, Motioni
väljalülitamine või ühenduse kadu sulgeb roboti ühenduse. Järgmine
Real vajab uut `real FENCE` käsku.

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

Käivita seire kodust kaugühenduse kaudu Lab 3 viimase tööna pärast
seadistuse ja füüsiliste katsete lõpetamist. [Tööjärjekord](../../README.md#g-48-tunni-lõppseire).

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
