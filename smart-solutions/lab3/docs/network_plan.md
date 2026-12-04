# Lab 3 võrguaadresside plaan

Ettevalmistusmall: meeskond täidab plaani enne seadistamist ning kinnitab
tegelikud väärtused päris seadmete ja kuupäevaga tõendite järgi.

| Seade või liides | Roll | IP-aadress | Mask / alamvõrk | Lüüs vajaduse korral | Aadressi määramine | Kinnituse allikas ja kuupäev |
|---|---|---|---|---|---|---|
| Ruuteri LAN | Kohaliku võrgu lüüs | `192.168.1.1` | `/24` | — | Ruuteri LAN-i seade | [04.12.2026](#asus-e-seadistus-04122026) |
| Ruuteri WAN | Ühendus labori ülemisse võrku | `172.26.0.69` | TODO | TODO | Ülesvoolu DHCP | [04.12.2026](#asus-e-seadistus-04122026) |
| MG400 | Robot | TODO | TODO | TODO | TODO | TODO |
| Station PC | Kohalik juhtimine ja kaamerad | `192.168.1.20` reserveeritud | `/24` plaanis | `192.168.1.1` plaanis | Etherneti DHCP-reservatsioon | [04.12.2026](#jaama-dhcp-reservatsioon-04122026), jaam ühendamata |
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
- DHCP-vahemik ja [jaama reservatsioon](#jaama-dhcp-reservatsioon-04122026) on kinnitatud.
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
| Jaam | `192.168.1.20/24` | [DHCP-reservatsioon kinnitatud](#jaama-dhcp-reservatsioon-04122026), jaam veel ühendamata. |
| AtomS3R | `192.168.1.21/24` | Reserveeri kasutatava STA-liidese MAC-ile. BENCH-i isoleeritud AP ei kasuta seda aadressi. |
| XIAO IP-kaamera, kui kasutame IP-varianti | `192.168.1.22/24` | Reserveeri STA MAC-ile pärast valikut. Lab 2 USB-jada variandil IP-aadressi vaja pole. |
| Lauakaamera | USB jaama | IP-aadressi vaja pole. |
| Droplet / ASUS / telefon | `10.77.31.1/32`, `10.77.31.2/32`, `10.77.31.3/32` | WireGuardi kandidaadid. Avalik endpoint võetakse kinnitatud teenuseandmetest. |

MAC-e ja WAN-i tegelikke andmeid kinnita kohapeal. Vaheta ASUS-e
vaikimisi admin-parool, hoia haldus LAN-is ja jäta WAN-i pordisuunamised
suletuks. Jaama test-HTTPS-i kandidaatport on `8443/tcp`.
[WireGuardi profiilid](wireguard/README.md) · [Marsruudid](routing.md).

![Kavandatud Lab 3 võrguühendused](network.svg)

[Muudetav draw.io fail](network.drawio).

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
