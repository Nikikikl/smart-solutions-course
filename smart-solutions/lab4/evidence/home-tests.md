# Kodused katsetõendid · 29.11.2026

Keskkond oli macOS arm64, Python 3.11.7, Mosquitto 2.0.22 ja Paho MQTT 2.1.0. Tulemused pärinevad salvestatud katseväljunditest. [Käivitusjuhis](../README.md#kodune-käivitus)

## MQTT ja töövoog

[MQTT JSON-aruanne](synthetic-report.json) pärineb viimasest `verify` katsest. Kaks sünteetilist tiimi saatsid kokku 500 unikaalset kirjet 501 katsega. Vastuvõtja tuvastas ühe kordustarne. Kadunud võtmeid, üleliigseid ridu ja ootel kandeid oli 0. Kõik 1000 faili läbisid SHA‑256 kontrolli ning kattusid jaama arhiiviga. Jaama püsipuhvrid avati uuesti, kohalik broker käivitati uuesti ja salvestaja MQTT klient asendati. [Katsekood](../server/local.py#L173)

500 tsükli puhul käivitas katse igas iteratsioonis näidistöövoo sammud otse `Scene`-is. `SyntheticCycles` koostas iga tsükli kirje ja failid sünteetilistest väärtustest. Workflow Recorderi HTTP ja ajastatud `WorkflowRunner` käivitused kuulusid eraldi jaamakatsetesse.

`test_twenty_independent_repetitions` läbis 20 ajastatud simulatsiooni sama algseisuga. Salvestatud testibaasis oli 20 tööd olekuga `COMPLETED` ja 200 sammu olekuga `CONFIRMED`. Test kinnitas igal korral sama 10 tegevuse jada, lõppasendi `[100, 0, 50, 0]`, hoidikud `[[2, 3, 4, 5], [1]]` ja vabastatud iminapa. [Test](../tests/test_station.py#L70)

## Regressioon ja püsivara

| Katse | Tulemus | Tõendi alus |
| --- | ---: | --- |
| Lab 4 pytest | 46 läbis | Lõpliku pytest käituse kokkuvõte |
| Lab 3 Station | 8 läbis | Unittest käituse kokkuvõte |
| Lab 3 tunnel monitor | 23 läbis | Unittest käituse kokkuvõte |
| Lab 2 pytest | 910 läbis | Salvestatud pytest logi |
| PlatformIO `native` | 114 läbis | Salvestatud PlatformIO testilogi, sh kaks Lab 4 sündmusejärjekorra testi |
| ESP32 build | 5 õnnestus | Salvestatud koostelogi. `atoms3r`, `atoms3r_normal`, `atoms3r_lab3_bench`, `atoms3r_health` ja `atoms3r_lab4_bench`. |

Koosted tehti ilma Atomi laadimiseta. Testibaasid, mõõtetsüklite toorfailid ja täielikud koostelogid saab taastoota [käivitusjuhise](../README.md#kodune-käivitus) ning [püsivara käskudega](../firmware/README.md).

## MCP

Protokolliklient saatis viimasel `verify` katsel 12 JSON-RPC sõnumit. Neist 8 olid `tools/call` päringud, sh keelatud kutsed. Katse hõlmas kõiki nelja lubatud tööriista. [Protokollikatse](../tests/probe.py)

Eraldi sünteetilises katses tegi Codex CLI ühe `status` kutse ja andis kolm vastust:

1. Täna oli 500 tsüklit. Neist 50 märgendiga `blocked`.
2. Virtuaalses sisendhoidikus oli viis klaasi. Vastus tuli simulaatori olekust.
3. Viimane kirje saabus 29.11.2026 kell 05:08:01.242378 UTC.

Agendi katse kasutas sama ülesehitusega varasemat jooksu. Lisatud JSON-aruanne näitab hilisema jooksu aega.
