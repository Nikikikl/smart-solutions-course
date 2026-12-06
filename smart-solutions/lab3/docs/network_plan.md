# Lab 3 võrguaadresside plaan

Viimane kinnitatud laboriseis on 05.12.2026. MG400 oli aadressil
`192.168.1.6` kättesaadav otseühendusel. Selle ühendus ASUS-e LAN-i jääb
ootele kuni stendi kokkupanekuni.

## Paberil aadressiplaan 06.12.2026

Paberjoonise aadressid, alamvõrgud ja määramisviisid vastavad allolevale
tabelile ja draw.io skeemile. Verbatim ja XIAO on märgitud USB-seadmetena,
millel puudub oma IP-aadress. MG400 staatiline aadress on
`192.168.1.6/24` ning ühendus ASUS-e LAN-i on joonisel ootel.

[Paberjoonise foto (JPEG)](evidence/network_plan_handdrawn_2026-12-06.jpg)
· [Foto algfail (PNG)](evidence/network_plan_handdrawn_2026-12-06.png)
· [Varasem digitaalne visand](network_plan_sketch.png).

| Seade või liides | Aadress ja mask | Kes määras / ühendus | Kinnitus |
|---|---|---|---|
| Laborivõrgu lüüs | `172.26.0.1`, ASUS-e WAN-võrk `172.26.0.0/23` | Ülesvoolu laborivõrk; lüüsi enda määramisviis teadmata | [ASUS-e ruutimistabel 05.12](routing.md#ruuteri-ruutimistabel) |
| ASUS WAN | `172.26.0.66/23`, lüüs `172.26.0.1` | Laborivõrgu DHCP; aadressi seis 05.12.2026 | [WAN-i vaatlus ja NAT](routing.md#nat) |
| ASUS LAN | `192.168.1.1/24`, võrk `192.168.1.0/24` | Meeskonna seadistus; DHCP `192.168.1.20–192.168.1.199` | [Ruuteri seadistus](#asus-e-seadistus-04122026) |
| MacBook (jaam) | `192.168.1.20/24`, lüüs `192.168.1.1` | ASUS-e DHCP-reservatsioon, Wi-Fi `NarvaLab_5G` | [Jaama reservatsioon ja üür](#salvestatud-reservatsioon) |
| AtomS3R | `192.168.1.21/24`, LAN-i lüüs `192.168.1.1` | ASUS-e DHCP-reservatsioon, Wi-Fi `NarvaLab_2.4G` | [Atomi reservatsioon ja üür](#atoms3r-asus-e-võrgus-05122026) |
| MG400 | `192.168.1.6`; `/24` on LAN-i plaan | Säilitatav staatiline aadress, ASUS-e DHCP-vahemikust väljas | [Otseühendus kinnitatud, ASUS-e LAN ootel](#mg400-asus-e-lan-is) |
| Verbatim (lauakaamera) ja XIAO (tööriistakaamera) | Eraldi IP-aadressi pole | Mõlemad ühendatud USB kaudu MacBookiga | [Päriskaamerate kontroll](measurements.md#jaama-kohalik-kaamerakontroll-05122026) |
| Telefon, mobiilivõrk | Operaatori IP ja mask jäid fikseerimata | Mobiilsideoperaator; telefonil oli Wi-Fi väljas | [Telefoni katse](wireguard/README.md#telefoni-vpn-katse-05122026) |
| Droplet, avalik `eth0` | `159.65.207.196/20`, `narva2.roboarena.org` | Pilveteenuse aadress; mask 05.12 dropleti `ip -br -4 address` väljundist | [Avalik siht](routing.md#teekondade-ennustus-ja-mõõtmine) |
| Dropleti WireGuard | `10.77.31.1/32` | Meeskond määras WireGuardi profiilis; endpoint `narva2.roboarena.org:51820/udp` | [WireGuardi aadressid](wireguard/README.md#tunneli-lõpp-punkti-valik) |
| ASUS-e WireGuard | `10.77.31.2/32` | Meeskond määras VPN Fusioni profiilis | [WireGuardi aadressid](wireguard/README.md#tunneli-lõpp-punkti-valik) |
| Telefoni WireGuard | `10.77.31.3/32` | Meeskond määras telefoni WireGuardi profiilis | [Telefoni katse](wireguard/README.md#telefoni-vpn-katse-05122026) |

Privaatne tee on **telefon → droplet → ASUS → MacBook**
(`192.168.1.20:8443`). Avalik tee **Atom → ASUS → laborivõrk → HTTPS-postkontor**
näitab väljaminevat pollingut. Teenuste piirid on kirjas
[WireGuardi juhendis](wireguard/README.md#ligipääs-ja-tulemüür).

![Lab 3 võrguühendused 05.12.2026](network.svg)

[Muudetav draw.io fail](network.drawio). MG400 staatilise aadressi säilitamise
põhjus on [roboti katses](#mg400-asus-e-lan-is).

## ASUS RT-BE58U katseplaan

ASUS-e seadistuse tõenditeks on juba **System Log → Routing Table**
(LAN/WAN, mask ja WAN-i lüüs) ning **VPN Fusion** (profiil `Connected`).
WAN-i DHCP, SSID-d ja administraatori parooli vahetus on
[04.12 seadistuse kirjes](#asus-e-seadistus-04122026). Sama vaadet ei ole
vaja uuesti jäädvustada. XIAO kasutatud USB-ühendus ei vaja plaanitud
IP-kaamera reservatsiooni `192.168.1.22`.

## ASUS-e seadistuse tõendid 06.12.2026

Kasutaja lisas viis ASUS RT-BE58U haldusvaadet. Ruuter töötas režiimis
`Wireless router` ja kuvatud püsivara oli `3.0.0.6.102_40338`.
DHCP-reservatsioonide tegelikud üürid on kirjas varasemates [MacBooki](#salvestatud-reservatsioon)
ja [AtomS3R-i](#atoms3r-asus-e-võrgus-05122026) katsetes.

| Haldusvaade | Nähtud seadistus | Tõend |
|---|---|---|
| LAN → DHCP Server | DHCP-server `Yes`, aadressivahemik `192.168.1.20–192.168.1.199`, üüriaeg `86400 s` (24 h). Vaikelüüsi, DNS 1/2 ja WINS-i väljad olid tühjad. Ruuteri IP reklaamimine DNS-ina oli `Yes`. | [DHCP seaded](evidence/asus-2026-12-06/01-dhcp-seaded.png) |
| LAN → Manual Assignment | `Yes`. `Station` (`1A:D0:6A:3D:44:73`) → `192.168.1.20`, `AtomS3R` (`B4:3A:45:BC:B1:34`) → `192.168.1.21`. Mõlema DNS oli `Default`. | [DHCP-reservatsioonid](evidence/asus-2026-12-06/02-dhcp-reservatsioonid.png) |
| Firewall → General | `Enable Firewall: Yes`, `Enable DoS protection: No`, `Logged packets type: None`. `Respond ICMP Echo (ping) Request from WAN: No`. `Enable IPv4 inbound firewall rules: No`, reeglite tabel tühi. | [Tulemüür ja WAN ICMP](evidence/asus-2026-12-06/03-tulemuur-ipv4.png) |
| IPv6 Firewall | `Enable IPv6 Firewall: Yes`, sissetulevate reeglite tabel tühi. | [IPv6 tulemüür](evidence/asus-2026-12-06/04-tulemuur-ipv6.png) |
| WAN → Virtual Server / Port Forwarding | `Enable Port Forwarding: OFF`, pordisuunamiste loend tühi. | [Pordisuunamine](evidence/asus-2026-12-06/05-pordisuunamine.png) |

Pildid tõendavad haldusvaadetes kuvatud seadeid. Tegelikku välisligipääsu
käsitlevad [varasemad VPN-katsed](wireguard/README.md#telefoni-vpn-katse-05122026).
Paberjoonis valmib kodus. MG400 ühendus ASUS-e LAN-i kinnitatakse pärast
stendi kokkupanekut.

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
