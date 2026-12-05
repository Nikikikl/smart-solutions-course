# Lab 3 võrguaadresside plaan

Ettevalmistusmall: meeskond täidab plaani enne seadistamist ning kinnitab
tegelikud väärtused päris seadmete ja kuupäevaga tõendite järgi.

| Seade või liides | Roll | IP-aadress | Mask / alamvõrk | Lüüs vajaduse korral | Aadressi määramine | Kinnituse allikas ja kuupäev |
|---|---|---|---|---|---|---|
| Ruuteri LAN | Kohaliku võrgu lüüs | `192.168.1.1` | `/24` | — | Ruuteri LAN-i seade | [04.12.2026](#asus-e-seadistus-04122026) |
| Ruuteri WAN | Ühendus labori ülemisse võrku | `172.26.0.69` | TODO | TODO | Ülesvoolu DHCP | [04.12.2026](#asus-e-seadistus-04122026) |
| MG400 | Robot | `192.168.1.6` | `/24` | — | Staatiline roboti seadistus, DHCP vahemikust väljas | [05.12.2026](#mg400-asus-e-lan-is) otseühendusel; ASUS-e LAN: TODO |
| MacBook (jaam) | Kohalik juhtimine ja kaamerad | `192.168.1.20` saadud DHCP-ga | `/24` | `192.168.1.1` | Wi-Fi `NarvaLab_5G`, ASUS-e DHCP | [05.12.2026](#macbook-jaamana-05122026) |
| AtomS3R | Kohalik liides ja postkontori polling | TODO | TODO | TODO | DHCP reservation: TODO | TODO |
| XIAO ESP32S3 Sense | Tööriistakaamera | TODO | TODO | TODO | DHCP reservation: TODO | TODO |
| Telefon | Eraldi VPN-peer | TODO | TODO | TODO | WireGuardi aadress: TODO | TODO |
| Droplet | Avalik postkontor ja eraldi VPN-i sõlmpunkt | TODO | TODO | TODO | Lab 2 kinnitatud host / VPN: TODO | TODO |
| Labori ülemine võrk | Ruuteri WAN-i ülesvool ja NAT | TODO | TODO | TODO | Õppejõu võrguinfo: TODO | TODO |

Kui seadmel on mitu liidest või eraldi VPN-aadress, lisatakse igaühele oma
rida. Üldvaatekaamera USB-ühendus jaama ei vaja eraldi IP-aadressi.

Õppejõu ülesandes on MG400 algseadistusena `192.168.1.6`; see on enne
kasutamist kontrollitav lähteinfo, mitte meeskonna lõpliku Lab 3 võrgu tõend.

## Enne seadistamist otsustatav

- Ruuteri mudel, püsivara ja WireGuardi tugi on kinnitatud [04.12.2026](#asus-e-seadistus-04122026).
- Paberplaani autorid ning kuupäev: TODO
- Draw.io lähtefail ja elav muudetav link: TODO
- Eksporditud skeemipilt samas dokumendis: TODO
- LAN, WAN, labori ülemine võrk ja NAT-piirid joonisel: TODO
- Roboti IP säilitamine või muutmine ning põhjendus: TODO
- DHCP-vahemik ja [MacBooki reservatsioon](#macbook-jaamana-05122026) on kinnitatud.
  Ülejäänud aadresside konfliktikontroll on TODO.
- Administraatori parooli vahetus on kinnitatud [04.12.2026](#asus-e-seadistus-04122026).
- Tulemüüri minimaalsed lubatud teed ja iga erandi põhjendus: TODO
- Station'i kaitstud LAN/VPN-ligipääs ja XIAO IP-ligipääs: TODO
- Lab 1 ja Lab 2 funktsioonide kontroll pärast võrgu vahetust: TODO

## ASUS RT-BE58U katseplaan

Allolevad aadressid on **kandidaadid**. Enne importi kontrolli ASUS-e
LAN/WAN võrku, dropleti ja telefoni marsruute ning olemasolevaid VPN-e.
Kui võrgud kattuvad, vali vaba võrk ja uuenda koos skeemi, reserveeringuid,
AllowedIPs-i ja tulemüüri. Säilita roboti lähteaadress ainult pärast
kohapealset kinnitust. ASUS-e WAN saab aadressi ülesvoolu võrgust.

| Liides | Kandidaat | Määramine |
|---|---|---|
| ASUS LAN | `192.168.1.1/24` | Ruuteri LAN. DHCP vahemik `192.168.1.20–192.168.1.199`. |
| MG400 | `192.168.1.6/24` | Õppejõu lähteaadress, staatiline ja DHCP-vahemikust väljas. |
| MacBook (jaam) | `192.168.1.20/24` | [DHCP-reservatsioon](#macbook-jaamana-05122026) andis MacBookile aadressi `192.168.1.20`. |
| AtomS3R | `192.168.1.21/24` | [Kinnitatud DHCP-reservatsioon ja üür](#atoms3r-asus-e-võrgus-05122026). |
| XIAO IP-kaamera, kui kasutame IP-varianti | `192.168.1.22/24` | Reserveeri STA MAC-ile pärast valikut. Lab 2 USB-jada variandil IP-aadressi vaja pole. |
| Lauakaamera | USB jaama | IP-aadressi vaja pole. |
| Droplet / ASUS / telefon | `10.77.31.1/32`, `10.77.31.2/32`, `10.77.31.3/32` | WireGuardi kandidaadid. Avalik endpoint võetakse kinnitatud teenuseandmetest. |

MAC-e ja WAN-i tegelikke andmeid kinnita kohapeal. Vaheta ASUS-e
vaikimisi admin-parool, hoia haldus LAN-is ja jäta WAN-i pordisuunamised
suletuks. Jaama test-HTTPS-i kandidaatport on `8443/tcp`.
[WireGuardi profiilid](wireguard/README.md) · [Marsruudid](routing.md).

![Lab 3 võrguühendused 05.12.2026](network.svg)

[Muudetav draw.io fail](network.drawio). ASUS-e WAN-i ühendatud võrk
oli `172.26.0.0/23` ja vaikelüüs `172.26.0.1`.
[ASUS-e ruutimistabel](routing.md#ruuteri-ruutimistabel).
Mõlemad kaamerad töötasid jaamaga USB kaudu ja IP-aadressi ei vajanud.
MG400 staatiline `192.168.1.6/24` jääb laboris kinnitada.

## ASUS-e seadistus 04.12.2026

Kasutaja kinnitas, et ASUS RT-BE58U lähtestati tehaseseadetele ja
seadistati laboris. Püsivara oli `3.0.0.6.102_39263`. Ruuteri
vaikimisi administraatoriparool vahetati.

| Seade | Kinnitatud väärtus |
|---|---|
| WAN | DHCP, saadud aadress `172.26.0.69` |
| LAN | `192.168.1.1/24` |
| DHCP-vahemik | `192.168.1.20–192.168.1.199` |
| Wi-Fi | `NarvaLab_2.4G` ja `NarvaLab_5G` |
| Internetiühendus | Kasutaja kinnitas ühenduse Etherneti ja Wi-Fi kaudu. |

## Jaama DHCP-reservatsioon 04.12.2026

ASUS-e vaadetes `DHCP Leases` ja `Client List` oli näha ainult MacBooki
aadressil `192.168.1.108`. Aadressi `192.168.1.20` konflikti ei tuvastatud.

Seade `Enable Manual Assignment` lülitati sisse. Jaama reservatsioonis
määrati MAC-aadress `8C:3B:4A:35:E3:84`, IP-aadress `192.168.1.20`,
hostinimi (`Host Name`) `Station` ja DNS-i valik `Default`. Seaded rakendati
ja kontrolliti haldusliideses visuaalselt. DHCP-vahemik
`192.168.1.20–192.168.1.199` jäi samaks.

Jaam ei olnud veel ühendatud. 48 tunni seiret ei käivitatud.

## MacBook jaamana 05.12.2026

Õppejõu Kaspar Kallase suulise täpsustuse järel valiti jaamaks MacBook.
Varasem Windowsi plaan asendati. Enne otsust sai Denysi arvuti Intel
I225 kaudu DHCP-aadressi `192.168.1.152` ja ping ASUS-eni õnnestus
kadudeta. MacBooki ARP-tabelis oli selle aadressi MAC
`8C:3B:4A:35:E3:85`. MacBookist ei saadud sellele aadressile kolme
pingiga vastust ega loodud TCP-ühendust porti 22. Intel I210
reservatsioon jäi sellel katsel kehtima.

MacBook sai liidesel `en0` ASUS-e DHCP-lt aadressi
`192.168.1.168/24`. DHCP-server ja vaikelüüs olid `192.168.1.1`.
Aktiivne privaatne Wi-Fi MAC oli `1A:D0:6A:3D:44:73`.

### Reservatsiooni üleviimise plaan

1. Vali jaama jaoks üks labori SSID. Veendu macOS-i selle võrgu
   seadetes, et `Private Wi-Fi Address` on `Fixed`. Kui seadet muudad,
   kontrolli pärast taasühendumist tegelik MAC MacBookist ja ASUS-e kliendiloendist.
2. Vaata ASUS-e DHCP-üüride loendist, et `192.168.1.20` pole aktiivselt
   teise seadme käes. Asenda ainult Intel I210 vana reservatsioon
   sama IP-ga MacBooki tegelikule Wi-Fi MAC-ile. Jäta DNS vaikeseadesse
   ja DHCP-vahemik samaks.
3. Uuenda MacBookis DHCP-üüri. Kinnita `192.168.1.20/24`, vaikelüüs
   `192.168.1.1` ning sama MAC ja IP ASUS-e loendis. Tõrke korral
   taasta Intel I210 reservatsioon ja uuenda MacBooki DHCP-üüri.

### Salvestatud reservatsioon

Kasutaja kinnitas ASUS-es järgmised sätted. Intel I210 vana
reservatsioon eemaldati.

| Väli | Väärtus |
|---|---|
| SSID | `NarvaLab_5G` |
| Private Wi-Fi Address | `Fixed` |
| MAC | `1A:D0:6A:3D:44:73` |
| IP | `192.168.1.20` |
| Host Name | `Station` |
| DNS | `Default` |

Järelkontrolli alguses oli MacBook 2,4 GHz võrgus ja ASUS-e DHCP andis
aadressi `192.168.1.108/24`. Vaikelüüs ja DNS olid `192.168.1.1`.
ASUS vastas pingile ning avalik HTTPS ja Lab 2 `/health` vastasid HTTP 200.
Pärast ühendamist võrku `NarvaLab_5G` (kanal 104, 5 GHz) kinnitati
sama Wi-Fi MAC ja DHCP-aadress `192.168.1.20/24`. ASUS oli DHCP-server,
vaikelüüs ja DHCP-ga saadud DNS (`192.168.1.1`). Ruuter vastas pingile.
Avalik HTTPS ja Lab 2 `/health` vastasid HTTP 200 ning TLS-i kontroll
õnnestus. Marsruudivalik aadressidele `10.77.31.1` ja `10.77.31.3`
näitas lüüsi `192.168.1.1` ja liidest `en0`. VPN-i läbiv tee jaamani
vajab eraldi katset.

ASUS jääb peamiseks ruuteriks ja WireGuardi
peer'iks. MG400 ühendatakse ASUS-e LAN-i ning AtomS3R selle Wi-Fi võrku.
Privaatse jaama katse järgib [WireGuardi plaani](wireguard/README.md#privaatse-stationi-https).

## MG400 ASUS-e LAN-is

Valisime roboti aadressi säilitamise. 05.12.2026 vastas MG400
otseühendusel aadressil `192.168.1.6`, MAC `00:0e:c6:93:f5:5f`.
Aadress on ASUS-e DHCP vahemikust (`.20–.199`) väljas, seega robotis
ega ruuteris midagi ei muudeta. Enne kaabli ümberpanekut peab
MacBookist `ping 192.168.1.6` vastuseta jääma. Pärast ühendamist ASUS-e
LAN-porti kontrollitakse MacBookist pingi, ARP-is sama MAC-i ja
TCP-porti 29999. Tulemus: TODO.

## AtomS3R ASUS-e võrgus 05.12.2026

Kasutaja lisas ASUS-e DHCP-reservatsiooni `B4:3A:45:BC:B1:34` →
`192.168.1.21`, hostinimega `AtomS3R` ja vaikimisi DNS-iga. NORMAL
ühendus `NarvaLab_2.4G` võrku. Pärast taaskäivitust kinnitas USB logi
STA DHCP-aadressi `192.168.1.21` ning MacBooki ARP-kirje sidus aadressi
sama MAC-iga. Katse ajal oli ASUS-e WAN-aadress `172.26.0.66`.
[Postkontori polling ja NAT](routing.md#nat).
