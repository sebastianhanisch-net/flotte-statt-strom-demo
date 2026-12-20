# ANIMATION.md: Draufsicht der Flotte (Schnittstelle und Format)

Diese Datei beschreibt die Draufsicht von „Flotte statt Strom“: Die Fahrzeuge fahren im Kreis (Tour), kommen am Knoten an, warten in der Schlange, werden von einem der c Bediener bedient und fahren zurück auf die Tour; jedes Fahrzeug ist ein Punkt. Bauart und Regeln folgen der Referenz im Hub (`drehkreuz-ringsorter-demo`, `ANIMATION.md`) und den Schwesterdemos der Netz-Linie (`quellen-am-knoten-demo`, `verspaetung-am-fahrplan-demo`); das Format der Szene ist das der Schwesterdemos (Kopf, Ausschnitt, Fahrzeuge, Verläufe, Summen, Ende), hier erweitert um Tor und Tour. Modellannahmen, keine Branchendaten.

## 1. Was die Komponente ist

Drei Dateien, ohne Bibliothek und ohne Netzzugriff:

| Datei | Aufgabe |
|---|---|
| `fss_szene.py` | baut aus dem Protokoll eines Laufs (Bereitzeit, Abfahrt, Ankunft, Start und Ende der Bedienung je Besuch eines Fahrzeugs) eine Szene als JSON-Struktur und bettet sie in die Seite ein (`seite`). Rechnet nichts Neues. |
| `fss_draufsicht.html` | selbstgenügende Seite (HTML, CSS, zwei Skripte plus Datenblock): Block `daten` (die Szenen), Block `kern` (Auswertung und Zeichnen, ohne DOM benutzbar, für Tests), Block `ui` (Regler, Tasten, Zeitschleife). |
| `tests/draufsicht_pruefen.js` | prüft die Seite mit Node ohne Browser (Auswertung gegen eine unabhängige Zählung, Zeichnen gegen einen Ersatz-Zeichenkontext, Bedienung gegen ein nachgebautes `document`/`window`). Wird übersprungen, wenn `node` fehlt. |

Die App ruft `fss_szene.felder_live(...)` und `fss_szene.seite(...)` und zeigt das Ergebnis mit `st.iframe(html, height="content")` (Streamlit 1.64 oder neuer; die Seite meldet ihre Höhe selbst mit der Nachricht `streamlit:iframe:setSize`). Hell und Dunkel: `seite(felder, dunkel)` mit `fss_layout.dunkles_design()`. Zwei Felder stehen nebeneinander und teilen sich einen Zeitregler. Die App zeigt drei Draufsichten: **Flotte gegen offenes Modell** (unter der Kernfrage), **Morgenwelle** (im gleichnamigen Reiter) und **Abfahrtsfenster** (im gleichnamigen Reiter, nur bei W > 0).

## 2. Funktionen von `fss_szene.py`

| Funktion | Zweck |
|---|---|
| `tick(t)` | Tick einer Zeit in Bedienzeiten: `floor(10 · t + 0,5)`, Halbes nach oben. |
| `szene_flotte(c, lauf, start, von, dauer, kopf=None)` | Szene der Flotte für den Ausschnitt `[von, von + dauer)` aus einem `fss_algorithm.Lauf` und den Startzeiten (`Zug.start`). Wirft `ValueError`, wenn der Lauf zu kurz ist (ein Fahrzeug hat seine letzte Ankunft vor dem Ende des Ausschnitts) oder das Protokoll sich widerspricht (mehr als `c` Besuche zugleich in Bedienung). |
| `szene_offen(c, a, w, s, von, dauer, kopf=None)` | Szene des offenen Modells aus Ankunftszeiten `a`, Wartezeiten `w` und Bedienzeiten `s`; dasselbe Format, ohne Tor und Tour. |
| `flotte_live(v, c, tour_mittel, kt, ks, seed, synchron, fenster, dauer, von=None, kopf=None, zyklen=None)` | rechnet den Lauf so weit, dass jedes Fahrzeug über den Ausschnitt hinaus fährt (Zyklen verdoppeln, bis es reicht), und ruft `szene_flotte`. `von=None`: Beginn des Messfensters (Zeit, zu der das letzte Fahrzeug seinen Zyklus `WARM` erreicht). `zyklen` erzwingt die Zahl der Zyklen (nur für Tests: jeder ausreichend lange Lauf liefert dieselbe Szene). |
| `offen_live(rate, c, ks, seed, dauer, n=None, kopf=None)` | derselbe Lauf wie `fss_algorithm.offen_lauf` (Poisson-Quelle mit Rate `rate`), Ausschnitt ab der Ankunft `WARM_OFFEN`; `n` erzwingt die Zahl der Ankünfte (nur für Tests). |
| `felder_live(art, v, c, tour_mittel, kt, ks, seed, rate=None, w_tour=0, tour_sofort=None)` | die zwei Felder `(Titel, Szene)` einer Draufsicht: `dauer` (Flotte neben offenem Modell mit der Rate `rate`, dem erreichten Durchsatz der Flotte), `welle` (alle starten bei 0 neben verteiltem Start, ab Tick 1), `fenster` (Flotte mit Fenster `w_tour · tour_mittel` neben Sofortstart mit der abgestimmten Tourdauer `tour_sofort`; beide starten bei 0 wie in der Messung). |
| `dauer_welle(tour_mittel)`, `dauer_fenster(fenster)` | Länge des Ausschnitts (Ticks): Morgenwelle zwei Tourdauern plus zehn Bedienzeiten, Fenster mindestens 400 Ticks und drei Fensterlängen; höchstens 1 500. |
| `seite(felder, dunkel)` | HTML mit eingebetteten Szenen; `felder` ist eine Liste von `(Titel, Szene)`, ein oder zwei Felder. |
| `szene_text(sz)`, `szene_hash(sz)` | kanonische Textform (Schlüssel sortiert, ohne Leerzeichen) und ihr SHA-256. |
| Konstanten `SZENE_DAUER`, `TICKS_JE_ZEIT`, `DAUER_MAX` | Ausschnitt der Flotte gegen offen: 400 Ticks, zehn Ticks je Bedienzeit (40 Bedienzeiten). |

Alles ist ganzzahlig oder gerundet (nur Multiplikation, Addition, `floor`; kein `**`, kein pow, exp oder log): dieselbe Szene auf jeder Plattform. Ein Test prüft das am Syntaxbaum. Der Kern (`fss_algorithm.py`, `fss_messung.py`) bleibt unverändert; die Szene liest nur seine Ergebnisse. Die Zufallszahlen sind die der Messung (SplitMix64, `fss_zufall.py`): Die Szene mit Zufalls-Seed 14200 zeigt dieselben Touren und Bedienzeiten wie der Einzellauf der App.

## 3. Format der Szene (`format` = 1)

Alle Ticks sind Ticks des Laufs, nicht auf den Beginn des Ausschnitts bezogen. Gezeigt werden die Stände **am Ende** der Ticks `von − 1` (Anfangsstand, alle Zähler 0) bis `bis − 1`. `null` heißt: nie oder erst ab `bis` (Ereignisse ab `bis` stehen nicht in der Szene, damit sie nicht von der Länge des Laufs abhängt). **Eine Ausnahme:** Die Ankunft `an` eines Fahrzeugs, das am Ende des Ausschnitts noch auf Tour ist, steht in der Szene, auch wenn sie nach `bis` liegt; die Seite braucht sie für den Fortschritt der Tour. Sie hängt nur von den gezogenen Tourdauern ab, nicht von der Länge des Laufs.

| Feld | Inhalt |
|---|---|
| `format` | Versionsnummer des Formats |
| `kopf` | `art` (`flotte` oder `offen`), `c`, `ticks_je_zeit`, `v` (Fahrzeuge, `null` beim offenen Modell), dazu die Angaben, die der Aufrufer mitgibt: `szene` (`dauer`, `welle`, `fenster`), `kt`, `ks`, `seed`, `tour_ticks` (mittlere Tour), `fenster_ticks` (Fensterlänge, 0 ohne Fenster), `tor` (hat das Feld ein Tor: Fenster oder verteilter Start), `start` (`zugleich` oder `verteilt`), beim offenen Modell `rate_milli` (Rate mal 1 000, gerundet); nur zur Anzeige |
| `von`, `bis` | Ausschnitt `[von, bis)` |
| `fahrzeuge` | Besuche des Ausschnitts, nach Nummer (Format unten) |
| `schlange` | `schlange[j]` = Besuche, die am Ende des Ticks `von − 1 + j` angekommen und noch nicht gestartet sind, `j = 0 … dauer` |
| `belegt` | Bediener in Bedienung am Ende des Ticks `von − 1 + j` |
| `tor` | Fahrzeuge am Tor (wartend auf die Abfahrt, oder beim verteilten Start noch nicht gestartet) |
| `unterwegs` | Fahrzeuge auf der Tour |
| `summe` | Zähler am Ende des Ausschnitts (nur Ereignisse in `[von, bis)`): `angekommen`, `gestartet`, `abgefertigt`, `abgefahren`, `warte_ticks` (Summe von Start minus Ankunft über die Gestarteten), `tor_ticks` (Summe von Abfahrt minus Bereitzeit über die Abgefahrenen), `schlange_max` |
| `ende` | Stand am Ende des Ausschnitts: `schlange`, `belegt`, `tor`, `unterwegs`; gleich den letzten Einträgen der Verläufe |

Ein Besuch (`fahrzeuge[i]`) ist ein Kreislauf eines Fahrzeugs: bereit, am Tor bis zur Abfahrt, Tour bis zur Ankunft, Schlange bis zum Start der Bedienung, Bedienung bis zum Ende. Das Ende ist die Bereitzeit des nächsten Besuchs.

| Feld | Bedeutung | Herkunft |
|---|---|---|
| `nr` | Nummer: Rang nach (Ankunftszeit, Fahrzeug) unter allen Besuchen, die bis `bis` bereit sind | Lauf |
| `fz` | Fahrzeug (0 …), beim offenen Modell `null` | Lauf |
| `k` | Zyklus des Fahrzeugs (0 = erster Besuch), beim offenen Modell `null` | Lauf |
| `bereit` | Tick, ab dem das Fahrzeug abfahren könnte: Ende der vorigen Bedienung, beim ersten Besuch der Start; beim offenen Modell `null` | `tick(ende[k − 1])`, `tick(start)` |
| `ab` | Abfahrtstick (Vielfaches des Fensters oder gleich `bereit`), sonst `null` | `tick(abfahrt[k])` |
| `an` | Ankunftstick am Knoten, sonst `null` (`null` genau dann, wenn `ab` `null` ist) | `tick(ank[k])` |
| `st` | Starttick der Bedienung, sonst `null` | `tick(ank + wait)` |
| `en` | Endtick der Bedienung, sonst `null` | `tick(ende[k])` |
| `bed` | Bediener (0 …) | abgeleitet: der Besuch mit dem kleinsten `(st, nr)` kommt zuerst, er nimmt den niedrigsten Bediener, der zu `st` frei ist |

Reihenfolge der Ticks eines Besuchs: `bereit ≤ ab ≤ an ≤ st ≤ en`. Ein Besuch gehört zum Ausschnitt, wenn `bereit < bis` und `en ≥ von`. Zu jedem Tick steht jedes Fahrzeug an genau einem Ort: Tor `[bereit, ab)` (beim ersten Besuch ab Beginn des Ausschnitts, damit ein noch nicht gestartetes Fahrzeug im Depot am Tor steht), Tour `[ab, an)`, Schlange `[an, st)`, Bedienung `[st, en)`; die Summe der vier Verläufe ist zu jedem Tick `v`. Wegen der Rundung können zwei Fahrzeuge, die im Lauf knapp nacheinander ankommen, im selben Tick stehen; Reihenfolge und Nummern bleiben erhalten.

## 4. Was die Seite zeigt

* **Tour** (Flotte, links): eine Bahn als offener Kreis, jedes Fahrzeug unterwegs ein Punkt an der Stelle `(t + 1 − ab) / (an − ab)` der Bahn (im Uhrzeigersinn von unten rechts nach oben rechts); das Ende oben rechts führt in die Schlange, der Rückweg unten führt vom Bediener zurück. Beschriftung „Tour: n unterwegs“ und die mittlere Tourdauer.
* **Quelle** (offenes Modell, links): Name der Quelle, „ohne Ende“ und „+n“ für die Fahrzeuge, die in den letzten drei Ticks angekommen sind. Wer wartet, nimmt der Quelle nichts weg.
* **Warteschlange** (Mitte): ein Punkt je wartendes Fahrzeug, dunkler und röter mit der bisherigen Wartezeit (volle Farbe ab fünf Bedienzeiten), gelber Ring in den ersten drei Ticks. Das älteste Fahrzeug steht rechts unten. Passen nicht alle hin, steht „+n weitere“.
* **Tor** (nur mit Fenster oder verteiltem Start, unter der Schlange): ein violetter Punkt je wartendes Fahrzeug, „Tor: n wartend“.
* **Bediener** (rechts): ein Kasten je Bediener mit Fortschrittskreis `(t + 1 − st) / (en − st)` und der Fahrzeugnummer (bei der Flotte `fz + 1`).
* **Verlauf** (unten): die Schlangenlänge über den ganzen Ausschnitt; senkrechte Linie = jetziger Tick.
* **Zähler:** angekommen, gestartet, abgefertigt (seit Beginn des Ausschnitts), Durchsatz je Bedienzeit seit Beginn (abgefertigt durch vergangene Zeit, erst ab fünf Bedienzeiten), Schlange jetzt, unterwegs, am Tor, Bediener belegt, mittlere Wartezeit der bisher Gestarteten, mittlere Wartezeit am Tor (nur mit Fenster) und längste Wartezeit der jetzt Wartenden, jeweils in Bedienzeiten mit Dezimalkomma.
* **Bedienung:** Neustart, −1 Tick, Abspielen/Pause, +1 Tick, Tempo (2 bis 40 Ticks je Sekunde), Zeitregler, Tastatur (Leertaste, Pfeile, Umschalttaste, Pos1/Ende, +/−), Legende als aufklappbarer Abschnitt, Text für Screenreader.

## 5. Regeln

1. **Die Szene rechnet nichts.** Sie rundet Zeitstempel auf Ticks und leitet nur ab, was daraus folgt (Bediener, Verläufe). Der Durchsatz und die mittlere Wartezeit der Draufsicht sind aus gerundeten Ticks gebildet, gelten nur für den gezeigten Ausschnitt und sind **Einzelläufe**: Sie weichen von den Mittelwerten der App (ungerundet, über mehrere Seeds) ab und zeigen insbesondere die Unterschiede nicht, die erst das Mittel über viele Läufe belegt (Abfahrtsfenster bei gleichem Durchsatz).
2. **Kurzer und langer Lauf liefern dieselbe Szene** (Tests mit `zyklen` und `n`).
3. **Zähler der Szene = Zähler des Laufs**, gezählt am Rohprotokoll mit denselben Rundungen (Test), und **kein Fahrzeug geht verloren**: Tor + Tour + Schlange + Bedienung = V zu jedem Tick (Test in Python und in der Skriptprüfung).
4. **Nichts von außen:** keine Adresse, kein Nachladen, kein `eval`; Daten stehen im Block `daten` und enthalten `<` nur als JSON-Escape.
5. **Hell und Dunkel**, Bedienung per Tastatur, bei „weniger Bewegung“ ist das Tempo auf 2 Ticks je Sekunde voreingestellt; die Wiedergabe startet nie von selbst. Farbe trägt nie allein die Aussage: Zahlen für Wartezeit, Schlange, Tor und Tour, Beschriftung der Orte, Fahrzeugnummern bei den Bedienern.

## 6. Stand der Prüfungen

Szene, Format, Determinismus, Gleichheit kurzer und langer Läufe, Zähler gegen unabhängige Zählung, Erhaltung der Fahrzeuge, Handbeispiele (zwei Fahrzeuge, ein Bediener, mit und ohne Fenster) und die Seite (selbstgenügend, Datenblock einbettbar, Höhenmeldung, Node-Prüfung) stehen in `tests/test_szene.py` und `tests/test_draufsicht.py`. Windows: grün. Linux und echter Browser: noch nicht geprüft; im Browser-Fenster der App angesehen wurden der Standardfall (hell und dunkel), die Morgenwelle und das Abfahrtsfenster. Ein Blick im Browser-Fenster ersetzt nur die Sicht, nicht die Tests. Nicht geprüft: Lesbarkeit der Palette für Farbblinde (Fahrzeugnummer, Beschriftungen und Zahlen stehen zusätzlich da).
