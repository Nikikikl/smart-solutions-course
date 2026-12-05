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

ASUS-e haldusvaates oli WAN `172.26.0.66`, samuti privaatne aadress.
Atomi kohalik ja dropleti nähtud lähteaadress kinnitavad vähemalt üht
lähteaadressi teisendust. Topoloogia põhjal on eeldatavad kohad ASUS-e
LAN–WAN piir ja labori võrgu väljumine internetti. Selle päringu
aadressi ASUS-e WAN-liiklusest eraldi ei mõõdetud, seega jääb
teisenduste täpne arv kinnitamata. NAT-i ühendusolek seob välise
TCP-ühenduse Atomi sisemise aadressi ja pordiga ning võimaldab vastuse
tagasi suunata. [LAN- ja WAN-aadressid](network_plan.md#atoms3r-asus-e-võrgus-05122026).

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

- Ohutu katseplaan ja taastamisplaan: TODO
- Muudetav marsruut: TODO
- Ennustus enne muudatust: kui telefonilt eemaldada ainult `192.168.1.20/32`, kaob telefoni VPN-i tee jaamani. Jaama kohaliku võrgutee eeldused MG400-ni, dropleti avalik HTTPS ja tavainternet jäävad samaks.
- Tegelik tulemus: TODO
- Taastamise kontroll: TODO

Katse kandidaat on telefoni jaama /32 marsruut. Tee katse seisva ja
keelatud robotiga ning eraldi haldusühendusega. Varunda telefoni profiil,
eemalda sellelt ainult jaama /32 ning ennusta, et jaama leht kaob, aga
avalik HTTPS ja kohalik jaam jäävad kättesaadavaks. Kontrolli tulemusi,
taasta sama /32 ja korda positiivset ning VPN-ita negatiivset testi.
Kui haldus või planeerimata teenus katkeb, taasta varundatud profiil ja
peata katse. Tegelikud ajatemplid, teekond ja tulemus on TODO.
