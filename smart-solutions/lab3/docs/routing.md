# Lab 3 ruutimine ja NAT

Kinnitamata marsruudid ja mõõtmised on märgitud **TODO**.

## Jaama ruutimistabel

MacBooki IPv4-tabel käsust `netstat -rn -f inet`, 05.12.2026 kell
18:18:50 EET. Jaama aadress on `192.168.1.20/24`.
[Aadressiplaan](network_plan.md#salvestatud-reservatsioon).

| Marsruut | Liides / järgmine lüüs | Selgitus |
|---|---|---|
| `default` (`0.0.0.0/0`) | `en0` → `192.168.1.1` | Täpsema marsruudita IPv4-liiklus läheb ASUS-ele. |
| `127.0.0.0/8` | `lo0` → `127.0.0.1` | Loopback-võrgu liiklus jääb MacBooki. |
| `127.0.0.1/32` | `lo0` → `127.0.0.1` | Selle kohaliku hosti aadress on kättesaadav loopback-liidesel. |
| `169.254.0.0/16` | `en0`, `link#11` | IPv4 link-local-liiklus saadetakse kohalikule lingile. |
| `192.168.1.0/24` | `en0`, `link#11` | Jaam saadab LAN-i paketi otse sihtseadmele. |
| `192.168.1.1/32` | `en0`, `link#11` | Vaikelüüsini jõuab jaam otse oma Wi-Fi liideselt. |
| `192.168.1.1` | `en0` → `10:7c:61:c6:d2:c0` | Naabrikirje seob ASUS-e IP tema LAN-i MAC-iga. |
| `192.168.1.20/32` | `en0`, `link#11` | Hostikirje seob jaama enda IPv4-aadressi võrguliidesega. |
| `192.168.1.20` | `lo0` → `1a:d0:6a:3d:44:73` | Jaama enda aadressile mõeldud liiklus jääb kohalikuks. |
| `192.168.1.21` | `en0` → `b4:3a:45:bc:b1:34` | Naabrikirje seob Atomi IP tema Wi-Fi MAC-iga. |
| `224.0.0.0/4` | `en0`, `link#11` | IPv4 multiedastus kasutab kohalikku võrguliidest. |
| `224.0.0.251` | `en0` → `01:00:5e:00:00:fb` | mDNS-i multiedastusaadressil on kindel Etherneti rühmaaadress. |
| `255.255.255.255/32` | `en0`, `link#11` | Piiratud leviedastus jääb kohalikku võrku. |

Varasem `route -n get` aadressidele `10.77.31.1` ja `10.77.31.3` valis
jaamas `en0` ning lüüsi `192.168.1.1`. Need on sihivaliku tulemused.

## Ruuteri ruutimistabel

ASUS RT-BE58U, püsivara `3.0.0.6.102_40338`. Kuus IPv4-rida on
05.12.2026 kell 18:19:31 EET jäädvustatud haldusvaatest
**System Log → Routing Table**.

| Marsruut | Liides / järgmine lüüs | Selgitus |
|---|---|---|
| `default` (`0.0.0.0/0`) | `WAN0 eth0` → `172.26.0.1` | Täpsema marsruudita liiklus läheb laborivõrgu lüüsi. |
| `172.17.0.34/32` | `WAN0 eth0` → `172.26.0.1` | Sellele üksikule privaatsele sihtkohale on määratud WAN-i hostimarsruut. |
| `172.26.0.0/23` | `WAN0 eth0`, otseühendus | ASUS-e WAN on selles ülesvoolu võrgus otse ühendatud. |
| `172.26.0.1/32` | `WAN0 eth0`, otseühendus | WAN-i vaikelüüs ise asub otseühendusega võrgus. |
| `192.168.1.0/24` | `LAN br0`, otseühendus | Ruuteri LAN-sild ühendab labori kohaliku alamvõrgu. |
| `193.40.5.99/32` | `WAN0 eth0` → `172.26.0.1`, meetrika 1 | Selle ühele avalikule IP-le viiv hostimarsruut kasutab labori lüüsi. |

VPN Fusioni eraldi kinnitatud `AllowedIPs` olid `10.77.31.1/32` ja
`10.77.31.3/32`. Telefonist jaamani jõudnud liiklus kinnitas VPN-i töötee.
[Tõend](wireguard/README.md#telefoni-vpn-katse-05122026).

## Teekondade ennustus ja mõõtmine

Ennustus kirjutati 05.12.2026 enne mõõtmist. Samal päeval käivitati
MacBooki `en0` liidesel kummagi avaliku sihi jaoks üks IPv4 jälitus
käsuga `traceroute -n -I -i en0 -q 1 -w 2 -m 20 <siht>`.

| Teekond | Ennustus | Mõõdetud tulemus ja võrdlus |
|---|---|---|
| Jaam → MG400 `192.168.1.6` (kandidaat) | Sama LAN, eeldatavalt 0 vaheruuterit. | Roboti sihtaadressi ja otsetee mõõtmine on TODO. |
| Jaam → avalik droplet `narva2.roboarena.org` | Esimesed kaks hüpet ASUS `192.168.1.1` ja WAN-i lüüs `172.26.0.1`. | Kell 18:22:45 EET vastasid mõlemad oodatud lüüsid. Siht `159.65.207.196` vastas TTL 13 juures. TTL 10–12 ei vastanud. |
| Jaam → internet `example.com` | Esimesed kaks hüpet ASUS `192.168.1.1` ja WAN-i lüüs `172.26.0.1`. | Kell 18:22:46 EET vastasid mõlemad oodatud lüüsid. Siht `172.66.147.243` vastas TTL 6 juures. |

| TTL | Dropleti jälitus | `example.com` jälitus |
|---|---|---|
| 1 | 192.168.1.1 | 192.168.1.1 |
| 2 | 172.26.0.1 | 172.26.0.1 |
| 3 | 193.40.211.65 | 193.40.211.65 |
| 4 | 193.40.133.101 | 193.40.133.101 |
| 5 | 216.66.93.141 | 213.184.52.32 |
| 6 | 184.105.80.36 | 172.66.147.243 |
| 7 | 184.104.198.146 | — |
| 8 | 184.104.198.56 | — |
| 9 | 185.1.240.126 | — |
| 10 | * | — |
| 11 | * | — |
| 12 | * | — |
| 13 | 159.65.207.196 | — |

`*` tähistab vastuseta proovi. `—` tähistab TTL-i, mida pärast sihi
vastust enam ei proovitud. Mõlema jälituse kolm esimest vastanud hüpet
olid samad. Varasemad [SSH ja HTTPS-i](wireguard/README.md#jaama-icmp-katse-05122026)
ning [internetile ligipääsu](wireguard/README.md#asus-e-ja-dropleti-ühenduse-kontroll-04122026)
kontrollid jäävad eraldi ühenduvustõenditeks.

## NAT

05.12.2026 saatis Atom `atom-34b1bc453ab4` aadressilt `192.168.1.21`
HTTPS POST-päringuid aadressile `narva2.roboarena.org/api/atom/poll`.
Dropletis seoti Caddy edastatud `X-Forwarded-For` ja Atomi tunnus sama
TCP-ühenduse järgi. Gunicorni logi ja postkontori heartbeat kinnitasid
eduka pollingu.

| Caddy vaatlus (UTC) | Väline lähteaadress | Postkontori HTTP-vastus |
|---|---|---|
| `16:12:52.172` | `193.40.211.66` | `200` |
| `16:12:57.172` | `193.40.211.66` | `200` |

Sama Atomi viimane heartbeat mõõteaknas oli `16:12:57.173829` UTC ja
seadistatud pollingintervall 5000 ms. Caddy suhtleb Gunicorniga
loopback'i kaudu, mistõttu Gunicorni kliendiaadress oli `127.0.0.1`.
Avaliku aadressi vahemik `193.40.211.64–193.40.211.95` on RIPE NCC
registris Tartu Ülikooli võrk `UT-211-64`.
[RIPE RDAP kirje](https://rdap.db.ripe.net/ip/193.40.211.66).

05.12.2026 oli ASUS-e haldusvaates WAN-i privaatne aadress `172.26.0.66`.
Selle päeva vaatlus fikseeris avaliku lähteaadressi dropletis.
[LAN- ja WAN-aadressid](network_plan.md#atoms3r-asus-e-võrgus-05122026).

### ASUS-e ühendustabel 06.12.2026

Kell 13:55 EET näitas ASUS-e vaate „System Log → Connections“
tekstiväljavõte Atomi TCP-ühendusi dropleti aadressile `159.65.207.196:443`.
Ühendus lähtepordiga `55402` oli olekus `ESTABLISHED`, pordid `55400` ja
`55401` olekus `CLOSE`. Veerus `NATed Address` kuvati Atomi LAN-aadress
`192.168.1.21` koos algse lähtepordiga. Väljavõttes puudusid WAN-is
kasutatud lähteaadress ja port ning vastassuuna aadressi- ja pordipaarid.
Allpool olev hilisem conntrack-kirje pärineb teisest TCP-ühendusest.

### ASUS-e conntrack 06.12.2026

Umbes kell 15:41 EET luges kasutaja ASUS RT-BE58U conntrack-tabelit
ajutise, ainult LAN-ist lubatud SSH kaudu (TCP 2222).
Pärast õnnestunud katset lülitas kasutaja ASUS-es SSH käsitsi välja.

```
grep 'src=192.168.1.21 dst=159.65.207.196' /proc/net/nf_conntrack
```

[Conntrack-kirje originaal](evidence/asus-2026-12-06/06-nf-conntrack.txt).

| Conntracki suund | Lähteaadress ja port | Sihtaadress ja port |
|---|---|---|
| Algne suund | `192.168.1.21:51074` | `159.65.207.196:443` |
| Vastassuund enne ASUS-e pöördteisendust | `159.65.207.196:443` | `172.26.0.66:51074` |

**ASUS-es mõõdetud lähte-NAT.** Vastassuuna siht on ASUS-e WAN-aadress.
See kinnitab, et ASUS teisendas Atomi lähteaadressi
`192.168.1.21 → 172.26.0.66`. TCP lähteport `51074` jäi selles
ühenduses samaks.

**Kahekordse NAT-i järeldus.** 05.12 nägi dropleti Caddy Atomi
HTTPS-pollingu lähteks avalikku `193.40.211.66`. Koos 06.12 ASUS-e
kirjega toetab see sama teekonna kaheastmelist seletust
`192.168.1.21 → 172.26.0.66 → 193.40.211.66`. Esimene teisendus on
ASUS-e tabelis mõõdetud. Teine on järeldus, sest ASUS-e WAN-aadress
on privaatne ja dropletini jõudis avalik aadress. Ülesvoolu NAT-seadet,
selle pordiseost ja võimalikke vahesamme ei vaadeldud. Mõõtmised
pärinevad eri päevade eri TCP-ühendustest.

**Vastuse tagasitee.** Ülesvoolu NAT kasutab loodud ühenduse olekut, et
suunata avalikule IP-le ja pordile saadetud vastus tagasi ASUS-e
WAN-aadressile ja vastavale pordile. ASUS leiab oma tabelist vastassuuna
kirje ning taastab vastuse sihiks Atomi LAN-aadressi ja algse pordi.
06.12 kirje puhul on ASUS-e pöördteisendus
`172.26.0.66:51074 → 192.168.1.21:51074`. Selleks ei ole vaja
pordisuunamise reeglit.

## Kandidaatmarsruudid ja kontroll

| Teekond | Ennustus enne mõõtmist | Tõend hiljem |
|---|---|---|
| Jaam → MG400 | Sama LAN-i otsetee. Jaam lahendab roboti MAC-i, lüüsi pole vaja. | Jaama route lookup, ARP ja kontrollitud vastus ilma liikumiskäsuta. |
| Jaam → avalik droplet | ASUS-e vaikimisi lüüs, WAN ja ülesvoolu võrk. HTTPS-postkontor jääb väljaminevale teele. | Kohalik marsruut, teekonna vaatlus ja lubatud serverilogi lähteaadress. |
| Jaam → internet | ASUS-e vaikimisi lüüs. Tavalist liiklust ei suunata WireGuardi. | Valitud ohutu sihi lookup ja teekond. Vastamata hüpe jääb teadmata. |
| Telefon → jaam | Telefoni `AllowedIPs` jaama /32-le, droplet suunab ASUS-e peer'ile ja ASUS edastab LAN-i. | Kontrollitud teenuse vastus ja marsruudi/kahesuunalise liikluse vaatlus igas piiris. |

ASUS-e WAN NAT puudutab väljaminevat LAN/WAN liiklust. WireGuardi
jaamale suunatud raja jaoks eelista marsruutimist ilma lähte-NAT-ita, et
jaam näeks telefoni tunneliaadressi. Kui ASUS seda ei toeta, ära laienda
ligipääsu. Kontrolli jaama-põhist varianti. Võrdle ASUS-e WAN aadressi
dropleti logis nähtud Atomi lähteaadressiga ning märgi ainult tõendatud
teisendused. [VPN Fusioni eeltingimused](wireguard/README.md).

## Tahtlikult katkine marsruut

**Ennustus 06.12.2026 enne marsruudi muutmist.** Katse tehakse jaama
simulatsioonis. Android kasutab mobiilset andmesidet (Wi-Fi väljas) ja
WireGuard on sisse lülitatud. Muudetav kirje on ainult Androidi peer'i
`AllowedIPs` siht `192.168.1.20/32`.

- **Jaam ja robot.** Kirje eemaldamisel ei avane telefonis privaatne
  jaam `https://192.168.1.20:8443/`. Jaama kohaliku LAN-i tee MG400-ni
  jääb samaks. Pärisroboti juhtimine on kogu katse ajal blokeeritud.
- **Avalik droplet ja internet.** `narva2.roboarena.org` avalik HTTPS ja
  tavainternet jäävad mobiilside kaudu kättesaadavaks.
- **Taastamine.** Enne muudatust säilita profiili algseis privaatselt.
  Taasta täpselt sama `/32` kirje. Ootus on, et sama jaamaleht avaneb
  uuesti üle WireGuardi, kasutades sama kliendisertifikaati. Ootamatu
  mõju korral taasta kohe algseis.

### Katse ja taastamine 06.12.2026

Android kasutas 5G mobiilset andmesidet, Wi-Fi oli väljas ja WireGuard
jäi katse ajal sisse. Jaam töötas simulatsioonis. Pärast algkontrolli
eemaldati ainult telefoni peer'i `AllowedIPs`-ist `192.168.1.20/32`.
ASUS-e ja dropleti seadistus jäid samaks. Pärisrobotit ei juhitud.

| Kell (EET) | Vaatlus | Tõend |
|---|---|---|
| 13:17 | Privaatne jaam `https://192.168.1.20:8443/` avanes. | [Jaam enne muudatust](evidence/broken-route-2026-12-06/01-jaam-enne.png) |
| 13:20 | Avatud jaamaleht näitas `hub unreachable`. | [Jaam pärast marsruudi eemaldamist](evidence/broken-route-2026-12-06/02-jaam-kattesaamatu.png) |
| 13:20 | `example.com` avanes. | [Tavainternet](evidence/broken-route-2026-12-06/03-internet.png) |
| 13:20 | Avalik Postkontor `https://narva2.roboarena.org/health` tagastas `ok: true`. | [Postkontori vastus](evidence/broken-route-2026-12-06/04-postkontor-health.png) |
| 13:21 | Brauser näitas jaama aadressil viga `ERR_CONNECTION_ABORTED`. | [Brauseri veateade](evidence/broken-route-2026-12-06/05-brauseri-viga.png) |
| 13:22 | Pärast sama `/32` taastamist avanes jaam uuesti. Hub näitas `SIM · ENABLED`. | [Jaam pärast taastamist](evidence/broken-route-2026-12-06/06-jaam-taastatud.png) |

Ennustus pidas paika: jaama privaatne tee kadus, avalik Postkontor ja
mobiilne internet jäid kättesaadavaks. Sama kirje taastamine taastas
jaamaühenduse. Katsejaam peatati pärast katset, kui aktiivseid ühendusi
enam ei olnud.
