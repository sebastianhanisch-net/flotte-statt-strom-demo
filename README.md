# Flotte statt Strom – wenn der Knoten seine eigene Quelle bremst – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-flotte-statt-strom-demo.streamlit.app/)**

Stück der Reihe **netz** („Quelle aus Touren“) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“: Ein Knoten mit c Bedienern hat nicht nur
eine Ankunftsrate, sondern eine **Quelle**; hier ist die Quelle eine **Flotte** aus V Fahrzeugen, die Touren fahren und zurückkehren. Wartet ein Fahrzeug, fehlt es am Ende der nächsten Tour.
Die Demo zeigt, wie falsch ein offenes Modell (Poisson-Ankünfte) mit **demselben erreichten Durchsatz** die Wartezeit schätzt, in Abhängigkeit von V, und enthält zwei Reiter:
**Morgenwelle** (alle Fahrzeuge starten zugleich) und **Abfahrtsfenster** (Start nur zu Vielfachen eines Fensters W).
Dazu kommt eine **abspielbare Draufsicht** (Abschnitt „🗺️ Draufsicht“ und je eine in den beiden Reitern): Die Fahrzeuge fahren als Punkte im Kreis, warten in der Schlange und werden bedient; daneben steht dasselbe System als offenes Modell mit
Poisson-Quelle, bei der einem Knoten nie die Quelle ausgeht. Die Draufsicht rechnet nichts Neues, sie spielt das Protokoll eines Einzellaufs ab (Format und Regeln in [ANIMATION.md](ANIMATION.md)).

**Alle Anlagenwerte sind angenommen** (V, c, Tourdauern, Streuungen, Last): Die Demo zeigt ein Prinzip in einer Modellwelt, nicht die Zahlen einer bestimmten Anlage. Alle Zeiten stehen in mittleren Bedienzeiten.

**Abgrenzung zu den Nachbardemos.** [bunching-demo](https://github.com/sebastian-hanisch/bunching-demo): dort ist ein *Bus* der Bediener auf einer Ringlinie; hier ein Knoten mit c Bedienern, der seine Flotte bremst.
[kai-entkopplung-demo](https://github.com/sebastianhanisch-net/kai-entkopplung-demo): Fahrzeuge je Brücke und Bauart für den Umschlag; hier die allgemeine Frage „offenes Modell oder Flotte“ am generischen Knoten,
ohne Kran- und Brückenlogik. [pull-push-demo](https://github.com/sebastianhanisch-net/pull-push-demo): CONWIP als geschlossenes Netz mit Mean Value Analysis in einer Fertigungslinie; verwandte Methode, andere Frage.
[jackson-network-demo](https://github.com/sebastian-hanisch/jackson-network-demo): offenes Netz; hier ist das Netz geschlossen. Dass eine endliche Quelle anders wartet als eine unendliche (Modell M/M/c//V), steht im Lehrbuch;
**neu im Bestand** ist die Frage als Quelle eines Knotens aus Touren, mit dem Größenbild über V.

## Warum dieses Problem

Warteschlangenmodelle nehmen für Ankünfte gern einen Poisson-Strom an, unabhängig vom Zustand des Knotens. Bei einer Flotte stimmt das nicht: Ein Fahrzeug, das am Knoten wartet, ist nicht unterwegs
und kommt später wieder. Die Kernfrage: **Wie falsch liegt das offene Modell mit demselben Durchsatz, und wie hängt das an der Flottengröße V?**

## Modell

V Fahrzeuge, c gleiche Bediener (FIFO), Tourdauer Erlang-k_t mit Mittel T, Bedienzeit Erlang-k_s mit Mittel 1. Die Tourdauer wird aus der nominalen Last ohne Warten gesetzt: T = V / (ρ0 · c) − 1.
Das Vergleichsmodell ist ein offenes Modell mit Poisson-Ankünften, gleicher Bedienzeit und dem **erreichten** Durchsatz der Flotte (nicht dem nominalen: bei gleicher nominaler Last wäre das offene Modell zwar stabil, weil die nominale Last unter 100 % liegt, ließe aber noch länger warten: 3,22 ± 0,13 statt 1,80 ± 0,05 bei V = 24, nominaler Last 90 % und Bedienzeit Erlang-2, und der Vergleich wäre ein anderer).
Formeln, Symbole und zwei Gegenproben stehen im 📐-Expander der App. Zahlen der Tabellen: c = 2, Tour Erlang-4, Bedienzeit Erlang-2, nominale Last 90 % (nominaler Durchsatz 1,800 Fahrzeuge je Bedienzeit), sofern nichts anderes dasteht.

## Methodik

* **Zufall:** SplitMix64 (zählerbasiert, kein `numpy.random`), Kopie von `kai-gesamt-demo/tk_zufall.py` als `fss_zufall.py` mit Prüfsumme; Logarithmus aus Grundrechenarten. Je (Seed, Zweck, Fahrzeug) ein eigener Strom.
* **Auswertung im Zeitfenster:** Gezählt werden nur Ankünfte zwischen dem Zeitpunkt, an dem das letzte Fahrzeug seinen Zyklus 31 erreicht, und dem Zeitpunkt, an dem das erste Fahrzeug seinen letzten (360.) Zyklus erreicht.
  Wertet man stattdessen nach fester Zyklenzahl je Fahrzeug aus, hören die schnellsten Fahrzeuge früher auf, die Flotte schrumpft am Ende und die Wartezeit sinkt (Rechtszensierung). Dasselbe gilt für Zyklus 1 und 2 beim Synchronstart: Sie werden aus 12 simulierten Zyklen gelesen; bei nur 3 fiel Zyklus 2 bei Erlang-2 zu klein aus (0,40 statt 0,56).
* **Messreihe der README:** 40 Seeds 14200 bis 14239 (Mittel ± Standardfehler des Mittels), `tools/messreihe.py` schreibt `precomputed.json`; die Hypothesen mit Schwellen standen vor dem Lauf mit diesen frischen Seeds fest (`netz-planung/HYPOTHESEN.md` und `HYPOTHESEN-2.md`, Nachtrag für Stück 3); aus einer explorativen Messung mit anderen Seeds war die Widerlegung von H4e-b und H3e schon erwartet, die Hypothesen wurden trotzdem wörtlich festgehalten.
  Offenes Modell: 6000 Ankünfte, die ersten 300 zählen nicht. Live-Läufe der App mitteln über 12 Seeds (14200 bis 14211), die Reiter über 8.
* **Abfahrtsfenster:** Vergleich mit einem Sofortstart, dessen Tourdauer per Bisektion (16 Schritte, 10 andere Seeds 14240 bis 14249) auf **gleichen Durchsatz** abgestimmt wird. „Wirkung“ heißt: mindestens +10 % gegenüber dem Sofortstart **und** mindestens 3 Standardfehler.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen dieser Tabellen stammen aus `precomputed.json` (Seeds 14200 bis 14239, c = 2); `tests/test_claims.py` rechnet die Tabelle der Flottengrößen, die Gegenprobe, die Zyklenauswertung, den Synchronstart, die Bedienstreuung und vier der 20 Zellen des Abfahrtsfensters
neu und prüft, dass jede Zeile hier wörtlich dieselben Zahlen enthält. Die übrigen 16 Zellen des Abfahrtsfensters stehen nur in `precomputed.json` (Tests prüfen sie auf Übereinstimmung mit den Urteilen, nicht durch Neuberechnung).

### 1. Gegenprobe gegen die exakte Lösung (M/M/c//V)

Exponentielle Tour und Bedienzeit, c = 2, nominale Last 90 %, im Zeitfenster ausgewertet (40 Seeds). Abstand in Standardfehlern.

| V | Wartezeit simuliert | Wartezeit exakt | Abstand | Durchsatz simuliert | Durchsatz exakt | Abstand |
|---|---|---|---|---|---|---|
| 6 | 0,455 ± 0,006 | 0,454 | 0,2 | 1,581 ± 0,005 | 1,584 | 0,7 |
| 12 | 0,778 ± 0,008 | 0,777 | 0,2 | 1,610 ± 0,003 | 1,612 | 0,7 |
| 24 | 1,168 ± 0,013 | 1,168 | 0,0 | 1,656 ± 0,002 | 1,655 | 0,5 |

Der größte Abstand beträgt 0,7 Standardfehler (Schwelle vorab: 3).

**Rechtszensierung (V = 24, derselbe Aufbau, dieselben 40 Läufe, zweimal ausgewertet):**

| Auswertung | Wartezeit | Abstand zur exakten Wartezeit 1,168 (Standardfehler) |
|---|---|---|
| im Zeitfenster (richtig) | 1,168 ± 0,013 | +0,0 |
| nach fester Zyklenzahl (Zyklen 31 bis 360, rechtszensiert) | 1,109 ± 0,011 | -5,2 |

Die Auswertung nach fester Zyklenzahl liegt zu tief; im Bau fiel die Gegenprobe zuerst genau daran durch.

### 2. Wie falsch liegt das offene Modell? (Hauptbefund)

Tour Erlang-4, Bedienzeit Erlang-2, nominale Last 90 %, Wartezeiten in Bedienzeiten.

| V | Durchsatz | Auslastung je Bediener | Wartezeit Flotte | Wartezeit offen (gleicher Durchsatz) | offen / Flotte |
|---|---|---|---|---|---|
| 6 | 1,620 | 0,81 | 0,38 ± 0,00 | 1,42 ± 0,03 | 3,78 ± 0,09 |
| 12 | 1,642 | 0,82 | 0,64 ± 0,00 | 1,55 ± 0,04 | 2,41 ± 0,06 |
| 24 | 1,680 | 0,84 | 0,95 ± 0,01 | 1,80 ± 0,05 | 1,89 ± 0,05 |
| 48 | 1,716 | 0,86 | 1,30 ± 0,01 | 2,11 ± 0,07 | 1,62 ± 0,05 |
| 96 | 1,744 | 0,87 | 1,70 ± 0,01 | 2,41 ± 0,09 | 1,41 ± 0,05 |
| 192 | 1,765 | 0,88 | 2,10 ± 0,01 | 2,67 ± 0,10 | 1,27 ± 0,05 |

Das Verhältnis fällt von 3,78 bei V = 6 auf 1,27 bei V = 192 und bleibt über 1: Das offene Modell überschätzt die Wartezeit der Flotte in dieser Messreihe bei jedem V.
Der Durchsatz liegt bei jedem V unter dem nominalen (1,800), von 1,620 bei V = 6 bis 1,765 bei V = 192: Der Knoten bremst seine Quelle.
Die Zahlen gelten für diese Modellwelt (c = 2, diese Streuungen, diese Last); andere c und Lasten sind hier nicht gerechnet.

### 3. Morgenwelle: alle Fahrzeuge starten zugleich (V = 24, c = 2, nominale Last 80 %, Bedienzeit Erlang-2)

| Tour | Zyklus 1 | Zyklus 2 | Dauerwert (verteilter Start, Zyklen 61 bis 260) | Zyklus 1 / Dauerwert | Zyklus 2 / Dauerwert |
|---|---|---|---|---|---|
| Erlang-2 | 0,43 ± 0,04 | 0,56 ± 0,05 | 0,68 ± 0,01 | 0,62 | 0,82 |
| Erlang-16 | 1,28 ± 0,13 | 0,67 ± 0,07 | 0,66 ± 0,01 | 1,94 | 1,01 |
| Erlang-64 | 2,68 ± 0,15 | 0,85 ± 0,10 | 0,63 ± 0,01 | 4,28 | 1,36 |

Mittlere Wartezeit je Zyklus bei gleichzeitigem Start (40 Seeds, je 40 Zyklen gerechnet, die ersten 8 gezeigt; in den letzten Zyklen eines Laufs schrumpft die Flotte, dort fiele die Wartezeit je Zyklus künstlich ab):

| Tour | Z1 | Z2 | Z3 | Z4 | Z5 | Z6 | Z7 | Z8 |
|---|---|---|---|---|---|---|---|---|
| Erlang-2 | 0,43 | 0,56 | 0,74 | 0,71 | 0,74 | 0,73 | 0,75 | 0,75 |
| Erlang-16 | 1,28 | 0,67 | 0,64 | 0,66 | 0,64 | 0,71 | 0,65 | 0,64 |
| Erlang-64 | 2,68 | 0,85 | 0,67 | 0,60 | 0,66 | 0,53 | 0,58 | 0,57 |

Bei fast fester Tour (Erlang-64) wartet die Flotte im ersten Zyklus das 4,28-Fache des Dauerwerts, im zweiten noch das 1,36-Fache; ab dem dritten Zyklus liegen die Werte
bei 0,53 bis 0,67 (Dauerwert 0,63). Bei stark streuender Tour (Erlang-2) gibt es **keine** Welle:
Zyklus 1 und 2 liegen unter dem Dauerwert (das 0,62- und das 0,82-Fache). Die Vorab-Erwartung „ab dem zweiten Zyklus wieder im Dauerwert“ (H3d) hat sich **nicht** bestätigt.

**Bedienstreuung** (V = 24, Tour Erlang-64, nominale Last 80 %): Dauerwert der Wartezeit nach Streuung der Bedienzeit.

| Bedienzeit | Dauerwert |
|---|---|
| Erlang-2 | 0,63 ± 0,01 |
| Erlang-16 | 0,42 ± 0,00 |
| Erlang-64 | 0,39 ± 0,00 |

Der Dauerwert fällt von Erlang-2 auf Erlang-16 um 34 %, von Erlang-16 auf Erlang-64 nur um 6 % (H3e, vorab „beide Schritte mindestens 15 %“: widerlegt).

### 4. Abfahrtsfenster (V = 24, c = 2, Tour Mittel 12,33, nominale Last 90 %, Bedienzeit Erlang-2)

Ein Fahrzeug startet nach der Bedienung erst zum nächsten Vielfachen von W. **Bei gleichem Durchsatz** wird gegen einen Sofortstart verglichen. Fenster W = r · σ, σ = Standardabweichung der Tourdauer
(Erlang-4: 6,17; Erlang-16: 3,08; Erlang-64: 1,54 Bedienzeiten). Spalte „Unterschied“: Wartezeit mit Fenster minus Sofortstart ± Standardfehler (Prozent der Wartezeit des Sofortstarts).

| Tour | r = W / σ | W | Durchsatz | Wartezeit mit Fenster | Wartezeit Sofortstart | Unterschied | Wirkung |
|---|---|---|---|---|---|---|---|
| Erlang-4 | 0,5 | 3,1 | 1,543 | 0,69 | 0,69 | -0,002 ± 0,007 (+0 %) | nein |
| Erlang-4 | 1,0 | 6,2 | 1,418 | 0,52 | 0,51 | +0,005 ± 0,006 (+1 %) | nein |
| Erlang-4 | 2,0 | 12,3 | 1,223 | 0,35 | 0,34 | +0,010 ± 0,004 (+3 %) | nein |
| Erlang-4 | 4,0 | 24,7 | 0,923 | 0,38 | 0,17 | +0,208 ± 0,003 (+121 %) | ja |
| Erlang-4 | 8,0 | 49,3 | 0,486 | 0,40 | 0,04 | +0,360 ± 0,003 (+843 %) | ja |
| Erlang-16 | 0,5 | 1,5 | 1,612 | 0,78 | 0,78 | +0,006 ± 0,009 (+1 %) | nein |
| Erlang-16 | 1,0 | 3,1 | 1,544 | 0,67 | 0,67 | -0,002 ± 0,008 (+0 %) | nein |
| Erlang-16 | 2,0 | 6,2 | 1,419 | 0,51 | 0,51 | +0,000 ± 0,006 (+0 %) | nein |
| Erlang-16 | 4,0 | 12,3 | 1,179 | 0,48 | 0,31 | +0,173 ± 0,004 (+56 %) | ja |
| Erlang-16 | 8,0 | 24,7 | 0,969 | 1,51 | 0,19 | +1,320 ± 0,008 (+683 %) | ja |
| Erlang-64 | 0,5 | 0,8 | 1,652 | 0,81 | 0,80 | +0,011 ± 0,007 (+1 %) | nein |
| Erlang-64 | 1,0 | 1,5 | 1,616 | 0,74 | 0,74 | +0,002 ± 0,007 (+0 %) | nein |
| Erlang-64 | 2,0 | 3,1 | 1,547 | 0,64 | 0,64 | -0,004 ± 0,007 (-1 %) | nein |
| Erlang-64 | 4,0 | 6,2 | 1,399 | 0,55 | 0,47 | +0,085 ± 0,006 (+18 %) | ja |
| Erlang-64 | 8,0 | 12,3 | 1,093 | 1,13 | 0,25 | +0,880 ± 0,007 (+349 %) | ja |

Zusätzlich Erlang-4 mit ganzzahligen Fenstern (vorab festgelegte Wiederholung des ersten Befunds):

| W | Durchsatz | Wartezeit mit Fenster | Wartezeit Sofortstart | Unterschied | Wirkung |
|---|---|---|---|---|---|
| 1 | 1,635 | 0,85 | 0,84 | +0,011 ± 0,009 (+1 %) | nein |
| 2 | 1,591 | 0,75 | 0,76 | -0,007 ± 0,007 (-1 %) | nein |
| 4 | 1,503 | 0,63 | 0,63 | -0,001 ± 0,007 (+0 %) | nein |
| 8 | 1,351 | 0,45 | 0,45 | -0,006 ± 0,005 (-1 %) | nein |
| 16 | 1,140 | 0,33 | 0,28 | +0,052 ± 0,004 (+19 %) | ja |

Bei gleichem Durchsatz ist **kein** Unterschied nachweisbar (die Unsicherheit liegt bei einigen Prozent), solange die Touren streuen und das Fenster nicht viel größer als die Streuung ist: bei r ≤ 2 in allen 9 Fällen höchstens
3 %, bei Erlang-4 mit W = 1, 2, 4, 8 höchstens 1 %. Das Fenster kostet dabei **Durchsatz**
(von 1,635 bei W = 1 auf 1,140 bei W = 16). Eine Wirkung auf die Wartezeit zeigt sich erst bei r = 4 (in allen drei Tourstreuungen, +18 % bis +121 %)
und wächst bei r = 8 auf +349 % bis +843 %; bei Erlang-4 ist sie mit W = 16 (das ist r = 2,6) schon da (+19 %).
**Die vorab erwartete Schwelle „Wirkung beginnt, wenn W größer ist als σ“ hat sich nicht bestätigt (H4e-b widerlegt):** Bei r = 2 (also W doppelt so groß wie σ) gab es in keiner Tourstreuung eine Wirkung. Der Beginn liegt zwischen r = 2 und r = 4;
das Raster ist dort grob, eine genauere Schwelle ist nicht gemessen. Dass σ als Skala für den Beginn trägt (gleiches r* für drei Tourstreuungen, H4e-e), ist in diesem groben Raster nicht widerlegt (der Beginn liegt bei allen drei Tourstreuungen zwischen 2 σ und 4 σ), aber auch nicht schärfer geprüft; die Größe der Wirkung bei r = 4 unterscheidet sich stark (+18 % bis +121 %).

### 5. Urteile gegen die vorab festgelegten Hypothesen

14 Hypothesen, davon 11 bestätigt und 3 widerlegt (H3d, H3e, H4e-b); die Zahlen zu jedem Urteil stehen in `precomputed.json` (`urteile`) und in den Abschnitten oben.

### 6. Befund zum Messkern der Vormessung

Der Messkern der Planung bildete die Zufallsströme mit einem Schlüssel, der ab Fahrzeug 16 mit anderen Strömen überlappte (die Bedienzeiten von Fahrzeug 16 teilten Zufallszahlen mit den Touren von Fahrzeug 0). Das betrifft jede Flottenmessung mit V > 16
in der Planung, unter anderem den Synchronstart (Zyklus 2 / Dauerwert bei Erlang-2: in der Planungsmessung 0,92, Zitat und hier nicht nachgerechnet; mit eindeutigen Strömen 0,82 bei ausreichend vielen simulierten Zyklen; bei nur drei simulierten Zyklen ergab sich fälschlich 0,58, weil die späten Ankünfte der schnellen Fahrzeuge fehlten, siehe Rechtszensierung). Diese Demo benutzt `fss_algorithm.strom` (eindeutig für 256 Fahrzeuge, `tests/test_algorithm.py`).

## Ehrliche Grenzen

* **Alle Anlagenwerte sind angenommen**; die Demo zeigt ein Prinzip, keine Anlage.
* Gemessen ist c = 2 mit Tour Erlang-4 und nominaler Last 90 % (Tabelle über V) sowie die Reiter für V = 24; andere c, andere Lasten und andere Tourformen sind per Regler live, aber **nicht** vorgerechnet und nicht gegen die Hypothesen geprüft.
* Das offene Vergleichsmodell wird simuliert (kein geschlossener Wert für Erlang-Bedienung); die Zahlen streuen mit den Seeds (Standardfehler stehen dabei).
* Für das Abfahrtsfenster gibt es keine geschlossene Lösung; der Vergleich ist eine Simulation mit abgestimmter Tourdauer (Durchsatz auf 1 % gleich, geprüft in `tests/test_eigenschaften_flotte.py` an einer Zelle).
* **Draufsicht: Einzelläufe.** Die Zähler der Draufsicht (Durchsatz, mittlere Wartezeit) gelten nur für den gezeigten Ausschnitt eines Laufs, aus gerundeten Zehntel-Bedienzeiten; sie weichen von den Mittelwerten der App ab. Der Unterschied zwischen Abfahrtsfenster und Sofortstart bei gleichem Durchsatz ist in einem Einzellauf nicht zu sehen (die Mittelwerte zeigen ihn erst ab einem Fenster zwischen 2 σ und 4 σ der Tourdauer). Im Browser-Fenster der App angesehen sind Standardfall (hell und dunkel), Morgenwelle und Abfahrtsfenster; **nicht geprüft** sind Linux, andere Browser und die Lesbarkeit der Palette für Farbblinde (Zahlen, Beschriftungen und Fahrzeugnummern stehen zusätzlich da).
* **Nicht mit echtem Mausklick getestet** sind die Plotly-Diagramme im Browser über AppTest hinaus (siehe Abschnitt Verifikation).

## Literatur

* J. Sztrik, [Basic Queueing Theory](https://irh.inf.unideb.hu/~jsztrik/education/16/SOR_Main_Angol.pdf) (Skript der Universität Debrecen), Abschnitt 3.4 (endliche Quelle mit Warteraum, M/M/r/n/n) und Abschnitt 3.1 (das Verlustsystem ohne Warteraum heißt Engset).
* Lazowska, Zahorjan, Graham und Sevcik, [Quantitative System Performance](https://homes.cs.washington.edu/~lazowska/qsp/) (1984), Kapitel 20.2 (Mean Value Analysis mit lastabhängiger Bedienstation).

Die Formeln sind außerdem im Test durch zwei unabhängige Rechenwege belegt (lastabhängige Mean Value Analysis, exakte Brüche).

## Verifikation

* **Kern:** Handrechnung auf zwei Mini-Instanzen (Flotte V = 2, c = 1, Bedienzeit 1, Tour 1: Wartezeiten 0 und 1 im ersten Zyklus, danach nie; Fenster W = 4: 0 und 1 in jedem Zyklus, Durchsatz 0,5), exakte Lösung von Hand (V = 2: Wartezeit 0,5, Durchsatz 0,8) (`tests/test_algorithm.py`).
* **Orakel** (`tests/test_oracle_flotte.py`): exakte Lösung (M/M/c//V) gegen Simulation (V = 6, 12, 24, Wartezeit und Durchsatz innerhalb 3 Standardfehlern), Mean Value Analysis und exakte Brüche als zweite Rechenwege, Erlang C für das offene Modell, **Zweitsimulation bitgleich** auf 40 Zufallsinstanzen, je ohne und mit Abfahrtsfenster, der Rechtszensierungs-Fehler als Test.
* **Eigenschaften** (`tests/test_eigenschaften_flotte.py`): Durchsatz unter nominal und steigend in V, Verhältnis offen / Flotte über 1 und fallend, gleicher Seed gleiches Ergebnis, V ≤ c wartet nie, Skalierung der Zeiten, Umnummerieren der Fahrzeuge, Abfahrt nie vor der Rückkehr und ein Vielfaches von W, Zweig-Tests.
* **Zufallsquelle:** Prüfsumme der Kopie, bekannter Vektor von SplitMix64 (`tests/test_zufall_kopie.py`).
* **Zahlen dieser README:** `tests/test_claims.py` (Neuberechnung, Zeilenvergleich, Urteile).
* **Draufsicht** (`tests/test_szene.py`, `tests/test_draufsicht.py`, `tests/draufsicht_pruefen.js`): Zähler und Verläufe der Szene gegen eine unabhängige Zählung am Rohprotokoll (Flotte, Morgenwelle, Fenster, offenes Modell), kein Fahrzeug geht verloren (Tor + Tour + Schlange + Bedienung = V zu jedem Tick), Handbeispiele (V = 2, c = 1, mit und ohne Fenster W = 4), kurzer und langer Lauf geben dieselbe Szene, Hash dreier Referenzszenen, nur Rechenarten ohne Plattformabweichung; die Seite wird mit Node ohne Browser geprüft (Auswertung gegen eine zweite Zählung, Zeichnen, Bedienung); sie ist selbstgenügend und einbettbar.
* **Presets, Layout, Oberfläche:** Presets vollständig und innerhalb der Grenzen; Schnellstart oben, aktives Preset hervorgehoben, jede Regleränderung hebt die Markierung auf; AppTest-Rauchtest (jeder Button, jeder Regler am Rand); Footer.
* Keine Mutationstests (seit 2026-10-28 nicht mehr Teil des Ablaufs).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `fss_algorithm.py` | Kern: Zufallsströme, Ereignissimulation der Flotte, Zeitfenster-Auswertung, offenes Modell, exakte Lösung (M/M/c//V) |
| `fss_messung.py` | Messreihen (Mittel ± Standardfehler), Abstimmung des Sofortstarts, Urteile gegen die Hypothesen |
| `fss_zufall.py` | SplitMix64 mit Logarithmus aus Grundrechenarten (Kopie, Prüfsumme) |
| `fss_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `fss_evaluation.py` | Live-Läufe, Verdikte als reine Funktionen |
| `fss_layout.py` | Fester Kopf (Stylesheet) |
| `fss_szene.py` | Szene der Draufsicht aus dem Protokoll eines Laufs (rechnet nichts Neues), `felder_live`, `seite` |
| `fss_draufsicht.html` | selbstgenügende Seite der Draufsicht (Daten, Kern, Bedienung) |
| `ANIMATION.md` | Format der Szene, Funktionen, was die Seite zeigt, Regeln |
| `fss_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `fss_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `precomputed.json` | vorgerechnete Messreihe (Seeds 14200 bis 14239) |
| `tools/messreihe.py` | rechnet `precomputed.json` (einige Minuten) |
| `tools/readme_tabellen.py` | Tabellenzeilen der README aus `precomputed.json` |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Handrechnung, Orakel, Eigenschaften, Randfälle, Verdikte, Zahlen der README, Presets, Layout, AppTest, Footer, Laufzeit-Importe, Szene und Draufsicht (`draufsicht_pruefen.js` braucht Node, sonst übersprungen) |

## Bewusst nicht umgesetzt

* **Live-Läufe über V = 48:** Die Tabelle bis V = 192 ist vorgerechnet (Entscheidung P3-E2).
* **Tourdauer lognormal oder mit schwerem Schwanz:** nur Erlang-k (P3-E4).
* **Gestaffelte Abfahrtsfenster** (je Fahrzeug ein anderes Fenster): nur ein Fenster für alle.
* **Mehrere Knoten, Vorrang, Abbrüche, Netze geschlossener Knoten:** ein Knoten, FIFO.
* **PDF-Export:** nicht gebaut.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

228 Tests; die Skriptprüfung der Draufsicht (`tests/draufsicht_pruefen.js`) läuft nur, wenn `node` installiert ist, und wird sonst übersprungen. Die Draufsicht braucht Streamlit 1.64 oder neuer (`st.iframe`).

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
