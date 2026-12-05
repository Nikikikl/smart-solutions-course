# Lab 3 ruutimine ja NAT

Kinnitamata marsruudid ja mõõtmised on märgitud **TODO**.

## Jaama ruutimistabel

- Käsk ja kuupäev: TODO
- Toorväljund või tõendi fail: TODO

| Marsruut | Liides / järgmine lüüs | Selgitus oma sõnadega |
|---|---|---|
| TODO | TODO | TODO |

## Ruuteri ruutimistabel

- Ruuteri mudel ja püsivara: TODO
- Vaate/ekspordi kuupäev: TODO
- Toorväljund või tõendi fail: TODO

| Marsruut | Liides / järgmine lüüs | Selgitus oma sõnadega |
|---|---|---|
| TODO | TODO | TODO |

## Teekondade ennustus ja mõõtmine

Ennustus kirjutatakse enne mõõtmiskäsu käivitamist.

| Teekond | Ennustatud hüpped | Tegelik mõõdetud teekond | Erinevuse selgitus |
|---|---|---|---|
| Jaam → MG400 | TODO | TODO | TODO |
| Jaam → droplet | TODO | TODO | TODO |
| Jaam → internet | TODO | TODO | TODO |

Iga teekonna juurde lisatakse enne mõõtmist ennustuse kuupäev ning pärast
mõõtmist sihtaadress, käsk/tööriist, kuupäev ja toorväljundi failiviide.
Vastamata hüpet ei esitata tõendatud ruuterina. Ühtegi ping'i,
traceroute'i tulemust ega ekraanipilti selles etapis ei looda.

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
- Ennustus enne muudatust: TODO
- Tegelik tulemus: TODO
- Taastamise kontroll: TODO

Katse kandidaat on telefoni jaama /32 marsruut. Tee katse seisva ja
keelatud robotiga ning eraldi haldusühendusega. Varunda telefoni profiil,
eemalda sellelt ainult jaama /32 ning ennusta, et jaama leht kaob, aga
avalik HTTPS ja kohalik jaam jäävad kättesaadavaks. Kontrolli tulemusi,
taasta sama /32 ja korda positiivset ning VPN-ita negatiivset testi.
Kui haldus või planeerimata teenus katkeb, taasta varundatud profiil ja
peata katse. Tegelikud ajatemplid, teekond ja tulemus on TODO.
