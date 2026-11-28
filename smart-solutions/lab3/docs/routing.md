# Lab 3 ruutimine ja NAT

Kõik tabelid, aadressid, hüpped ja tulemused on **TODO**, kuni need on päris
süsteemis ennustatud ja seejärel mõõdetud.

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

- Dropleti nähtud lähteaadress: TODO
- Vaatluse kuupäev ja meetod: TODO
- Miks see ei ole jaama kohalik aadress: TODO
- Mitu aadressiteisendust teel täheldati: TODO
- Dropleti logi järgi nähtud Atomi päringu lähteaadress ja logiviide: TODO
- Avaliku lähteaadressi omanik / ülesvoolu võrgu allikas ja tõend: TODO
- Teisenduskohad, mida tõendid kinnitavad, ning eraldi teadmata kohad: TODO
- Miks vastus jõuab õigele seadmele tagasi: TODO

LAN/WAN piirid on [aadressiplaanis](network_plan.md). Mitme ruuteri olemasolu
ei tõenda iseenesest NAT-ide arvu; kinnitamata teisendused jäävad TODO.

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
