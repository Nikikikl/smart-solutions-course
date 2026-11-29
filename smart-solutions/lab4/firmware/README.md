# Atom Lab 4 BENCH

**IMPLEMENTED.** Kasuta [ühist PlatformIO projekti](../../lab2/firmware/platformio.ini). `atoms3r_lab4_bench` pärib Lab 3 BENCH mudeli, vaikimisi BENCH-i NVS kaitse ja 8 MB partitsioonid. Käivitus kasutab `LittleFS.begin(false)`; kui mount ebaõnnestub, jääb tsükli alustamine blokeerituks. Lab 4 sündmusefaile kirjutab ainult eraldi valitud Lab 4 BENCH. Native-katse kasutab mälus olevat storage-adapterit koos veasüstiga.

```sh
cd smart-solutions/lab2/firmware
pio test -e native
pio run -e atoms3r_lab4_bench
```

Lab 4 BENCH võtab simulatsiooni alustamiseks JSON-rida käsuga `lab4_start`, väljadega `team`, `station_id`, `cycle`, kehtiv `boot_id`, `operation_id` ja `ms`. Jaam eraldab tsüklivõtme enne starti. Lõpus avaldab BENCH 8-kohalise püsijärjekorra sündmuse pärast kontrollsummaga talletamist. `lab4_list` loeb ootel sündmused. Jaama `Outbox.accept_atom` tagastab `lab4_ack` pärast tehingu lõppemist. Sama kinnitus võib korduda. Seejärel vabastab BENCH sündmuse koha. Katkine ajutine fail jääb taastamisel kõrvale. Vigane avaldatud fail või täis järjekord takistab järgmist starti.

Taaskäivitus algab uue `boot_id` ja tühja aktiivse toiminguga. Varasem sündmus tuleb järjekorrast, doseerimise toimingut uuesti käivitamata. Katkestus enne püsikirjutust võib kaotada Atomi lõpusündmuse. Jaama alguskirje jääb nähtavaks. Kodune demo annab sama sündmuse jaama adapterile mälust. USB ühendus ja välkmälu toitekatse jäävad ühiseks laborikatseks.
