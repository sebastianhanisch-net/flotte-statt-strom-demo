"""Szene der Draufsicht: ordnet das Protokoll eines Laufs (Bereitzeit, Abfahrt, Ankunft, Start und Ende der Bedienung je Besuch eines Fahrzeugs am Knoten) zu einer JSON-Struktur,
die `fss_draufsicht.html` abspielt.

Die Szene rechnet nichts Neues. Sie liest nur die Zeitstempel des Laufs und rundet sie auf Ticks zu je einer Zehntel Bedienzeit (`tick = floor(10 t + 0.5)`; nur Multiplikation,
Addition und Abrunden, kein pow, exp oder log, daher auf jeder Plattform dieselbe Szene). Daraus leitet sie ab, was sich folgern lässt: den Bediener, an dem ein Fahrzeug
bedient wird (der niedrigste freie), und je Tick die Zahl der Fahrzeuge am Tor, auf der Tour, in der Schlange und in Bedienung. Der Kern (`fss_algorithm.py`) bleibt unverändert.

Ein *Besuch* ist ein Kreislauf eines Fahrzeugs: bereit (am Ende der vorigen Bedienung, beim ersten Besuch zum Start), am Tor bis zur Abfahrt, Tour bis zur Ankunft, Schlange bis
zum Start der Bedienung, Bedienung bis zum Ende. Das Ende des Besuchs ist die Bereitzeit des nächsten. Ohne Abfahrtsfenster ist Abfahrt gleich Bereitzeit.

Der Ausschnitt ist [von, bis) in Ticks mit bis = von + dauer; gezeigt werden die Stände am Ende der Ticks von − 1 (Anfangsstand, alle Zähler 0) bis bis − 1. Ereignisse ab `bis`
stehen nicht in der Szene (None), damit sie nicht von der Länge des Laufs abhängt: eine Szene aus einem kurzen Lauf ist dieselbe wie die aus dem langen Lauf. Einzige Ausnahme ist
die Ankunft eines Fahrzeugs, das am Ende des Ausschnitts noch auf Tour ist: sie steht in der Szene (auch wenn sie nach `bis` liegt), damit die Draufsicht den Fortschritt der
Tour zeigen kann; sie hängt nur von den gezogenen Tourdauern ab. Das Format steht in ANIMATION.md. Modellannahmen, keine Branchendaten."""

import hashlib
import json
import math
from pathlib import Path

import fss_algorithm as A
import fss_messung as M

VORLAGE = Path(__file__).resolve().parent / "fss_draufsicht.html"
FORMAT = 1
TICKS_JE_ZEIT = 10           # Ticks je Bedienzeit
SZENE_DAUER = 400            # Ticks des Ausschnitts der App (40 Bedienzeiten); bei Morgenwelle und Fenster länger (siehe dauer_welle, dauer_fenster)
DAUER_MAX = 1500             # längster Ausschnitt (150 Bedienzeiten)
WELLE_TOUREN = 2             # Die Morgenwelle zeigt so viele Tourdauern plus Nachlauf
WELLE_NACHLAUF = 10          # Bedienzeiten Nachlauf
FENSTER_FAKTOR = 3           # Der Fensterausschnitt zeigt mindestens so viele Fensterlängen
UNENDLICH = 1000000000       # Tick "nie" für die Zuordnung der Bediener

ARTEN = ("dauer", "welle", "fenster")
TITEL = {
    "dauer": ("Flotte: die Fahrzeuge fahren im Kreis", "Offen: Poisson-Quelle mit gleichem Durchsatz"),
    "welle": ("Alle starten zugleich (Morgenwelle)", "Verteilter Start"),
    "fenster": ("Mit Abfahrtsfenster", "Sofortstart, Tour auf gleichen Durchsatz abgestimmt"),
}


def tick(t: float) -> int:
    """Tick einer Zeit in Bedienzeiten: auf Zehntel gerundet (Halbes nach oben)."""
    return int(math.floor(t * TICKS_JE_ZEIT + 0.5))


def _bis(x, bis: int):
    return x if x < bis else None


def _ticks_in(x, von: int, bis: int) -> bool:
    return x is not None and von <= x < bis


def _verlauf(intervalle, von: int, dauer: int) -> list:
    """Anzahl der Intervalle [a, b) (b = None: offen), die am Ende des Ticks von − 1 + j gelten, j = 0 … dauer (Differenzfeld, ein Durchlauf)."""
    n = dauer + 1
    diff = [0] * (n + 1)
    for a, b in intervalle:
        if a is None:
            continue
        lo = max(a, von - 1) - (von - 1)
        hi = n if b is None else min(b, von + dauer) - (von - 1)
        if hi > lo:
            diff[lo] += 1
            diff[hi] -= 1
    aus, lauf = [], 0
    for j in range(n):
        lauf += diff[j]
        aus.append(lauf)
    return aus


def _bediener(besuche: list, c: int):
    """Bediener je Besuch in der Reihenfolge von (Start, Nummer): der niedrigste Bediener, der zum Start frei ist."""
    belegt_bis = [-UNENDLICH] * c            # Endtick der laufenden Bedienung je Bediener (UNENDLICH: belegt über den Ausschnitt hinaus)
    for f in sorted((f for f in besuche if f["st"] is not None), key=lambda f: (f["st"], f["nr"])):
        for j in range(c):
            if belegt_bis[j] <= f["st"]:
                f["bed"] = j
                belegt_bis[j] = f["en"] if f["en"] is not None else UNENDLICH
                break
        else:
            raise ValueError("mehr als %d Fahrzeuge zugleich in Bedienung bei Tick %d" % (c, f["st"]))


def _fertig(c: int, besuche: list, von: int, dauer: int, kopf: dict, kopf_art: str) -> dict:
    bis = von + dauer
    _bediener(besuche, c)
    # Beim ersten Besuch (k = 0) steht ein Fahrzeug, das noch nicht gestartet ist, ab Beginn des Ausschnitts am Tor (verteilter Start: es wartet im Depot)
    tor = _verlauf([(-UNENDLICH if f["k"] == 0 else f["bereit"], f["ab"]) for f in besuche if f["bereit"] is not None], von, dauer)
    unterwegs = _verlauf([(f["ab"], f["an"]) for f in besuche if f["ab"] is not None], von, dauer)
    schlange = _verlauf([(f["an"], f["st"]) for f in besuche if f["an"] is not None and f["an"] < bis], von, dauer)
    belegt = _verlauf([(f["st"], f["en"]) for f in besuche], von, dauer)
    gestartet = [f for f in besuche if _ticks_in(f["st"], von, bis)]
    abgefahren = [f for f in besuche if f["bereit"] is not None and _ticks_in(f["ab"], von, bis)]
    summe = {"angekommen": sum(1 for f in besuche if _ticks_in(f["an"], von, bis)), "gestartet": len(gestartet),
             "abgefertigt": sum(1 for f in besuche if _ticks_in(f["en"], von, bis)), "abgefahren": len(abgefahren),
             "warte_ticks": sum(f["st"] - f["an"] for f in gestartet), "tor_ticks": sum(f["ab"] - f["bereit"] for f in abgefahren),
             "schlange_max": max(schlange[1:]) if dauer > 0 else 0}
    kopf_aus = {"art": kopf_art, "c": c, "ticks_je_zeit": TICKS_JE_ZEIT}
    kopf_aus.update(kopf or {})
    return {"format": FORMAT, "kopf": kopf_aus, "von": von, "bis": bis, "fahrzeuge": besuche, "schlange": schlange, "belegt": belegt, "tor": tor, "unterwegs": unterwegs,
            "summe": summe, "ende": {"schlange": schlange[-1], "belegt": belegt[-1], "tor": tor[-1], "unterwegs": unterwegs[-1]}}


def szene_flotte(c: int, lauf: A.Lauf, start, von: int, dauer: int, kopf: dict | None = None) -> dict:
    """Szene der Flotte für den Ausschnitt [von, von + dauer) aus dem Lauf `lauf` (Abfahrt, Ankunft, Wartezeit, Ende je Fahrzeug und Zyklus) und den Startzeiten `start`.
    Der Lauf muss so lang sein, dass jedes Fahrzeug im Ausschnitt noch einen Besuch hat, der nach dem Ausschnitt ankommt; sonst ValueError. Wirft ebenfalls ValueError, wenn das
    Protokoll sich widerspricht (mehr als c Fahrzeuge zugleich in Bedienung)."""
    V, Z = lauf.ank.shape
    bis = von + dauer
    ank, abf, wait, ende, start = lauf.ank.tolist(), lauf.abfahrt.tolist(), lauf.wait.tolist(), lauf.ende.tolist(), [float(x) for x in start]
    for v in range(V):
        if tick(ank[v][Z - 1]) < bis:
            raise ValueError("Lauf zu kurz: Fahrzeug %d hat seine letzte Ankunft vor dem Ende des Ausschnitts (Tick %d)" % (v, bis))
    alle = []
    for v in range(V):
        for k in range(Z):
            bereit = start[v] if k == 0 else ende[v][k - 1]
            if tick(bereit) >= bis:
                break
            alle.append((ank[v][k], v, k, bereit))
    alle.sort(key=lambda x: (x[0], x[1]))                       # Nummer = Rang nach (Ankunftszeit, Fahrzeug) unter allen Besuchen, die bis `bis` bereit sind
    besuche = []
    for nr, (a, v, k, bereit) in enumerate(alle):
        en = tick(ende[v][k])
        if en < von:
            continue
        ab = tick(abf[v][k])
        an = tick(a)
        st = tick(a + wait[v][k])
        ab_, an_ = _bis(ab, bis), (an if ab < bis else None)
        besuche.append({"nr": nr, "fz": v, "bereit": tick(bereit), "ab": ab_, "an": an_, "st": _bis(st, bis), "en": _bis(en, bis), "bed": None, "k": k})
    return _fertig(c, besuche, von, dauer, dict({"v": V}, **(kopf or {})), "flotte")


def szene_offen(c: int, a, w, s, von: int, dauer: int, kopf: dict | None = None) -> dict:
    """Szene des offenen Modells: Ankunftszeiten `a` (aufsteigend), Wartezeiten `w`, Bedienzeiten `s` (alle in Bedienzeiten), Ausschnitt [von, von + dauer).
    Die Felder dürfen länger sein als der Ausschnitt. Dasselbe Format wie die Flotte, ohne Tor und Tour (bereit, ab, k = None, fz = None)."""
    bis = von + dauer
    besuche = []
    for nr in range(len(a)):
        an = tick(float(a[nr]))
        if an >= bis:
            break
        st = tick(float(a[nr]) + float(w[nr]))
        en = tick(float(a[nr]) + float(w[nr]) + float(s[nr]))
        if en < von:
            continue                      # schon vor dem Ausschnitt abgefertigt
        besuche.append({"nr": nr, "fz": None, "bereit": None, "ab": None, "an": an, "st": _bis(st, bis), "en": _bis(en, bis), "bed": None, "k": None})
    return _fertig(c, besuche, von, dauer, dict({"v": None}, **(kopf or {})), "offen")


def dauer_welle(tour_mittel: float) -> int:
    """Ausschnitt der Morgenwelle: WELLE_TOUREN Tourdauern und Bedienzeit je Tour plus Nachlauf, höchstens DAUER_MAX."""
    bedienzeiten = WELLE_TOUREN * int(math.floor(tour_mittel + 1)) + WELLE_NACHLAUF
    return min(DAUER_MAX, TICKS_JE_ZEIT * bedienzeiten)


def dauer_fenster(fenster: float) -> int:
    """Ausschnitt beim Abfahrtsfenster: mindestens SZENE_DAUER und FENSTER_FAKTOR Fensterlängen, höchstens DAUER_MAX."""
    return min(DAUER_MAX, max(SZENE_DAUER, FENSTER_FAKTOR * tick(fenster)))


def flotte_live(v: int, c: int, tour_mittel: float, kt: int, ks: int, seed: int, synchron: bool, fenster: float, dauer: int, von: int | None = None,
                kopf: dict | None = None, zyklen: int | None = None) -> dict:
    """Rechnet den Lauf der Flotte so weit, dass jedes Fahrzeug über den Ausschnitt hinaus fährt (Zyklen verdoppeln, bis es reicht), und baut die Szene.
    `von` None: Beginn des Messfensters (Zeit, zu der das letzte Fahrzeug seinen Zyklus WARM erreicht); sonst der angegebene Tick. `zyklen` erzwingt die Zahl der Zyklen
    (nur für Tests: jeder ausreichend lange Lauf liefert dieselbe Szene)."""
    z = zyklen if zyklen is not None else M.WARM + 10
    while True:
        zug = A.ziehe_flotte(v, tour_mittel, kt, ks, z, seed, synchron)
        lauf = A.simuliere(zug, c, fenster)
        ab = tick(float(lauf.ank[:, M.WARM].max())) if von is None else von
        if zyklen is not None or tick(float(lauf.ank[:, -1].min())) >= ab + dauer:
            break
        z *= 2
    return szene_flotte(c, lauf, zug.start, ab, dauer, kopf)


def offen_live(rate: float, c: int, ks: int, seed: int, dauer: int, n: int | None = None, kopf: dict | None = None) -> dict:
    """Offenes Modell mit Poisson-Ankünften der Rate `rate` (je Bedienzeit): derselbe Lauf wie `fss_algorithm.offen_lauf`, Ausschnitt ab der Ankunft WARM_OFFEN.
    `n` erzwingt die Zahl der Ankünfte (nur für Tests)."""
    anzahl = n if n is not None else M.N_OFFEN
    a, w = A.offen_lauf(rate, anzahl, c, ks, seed)
    s = A.erlang(seed, A.Z_BEDIEN, anzahl, 1.0, ks)
    von = tick(float(a[M.WARM_OFFEN]))
    if tick(float(a[-1])) < von + dauer:
        raise ValueError("Lauf zu kurz für den Ausschnitt")
    k = {"rate_milli": int(math.floor(rate * 1000 + 0.5))}
    k.update(kopf or {})
    return szene_offen(c, a, w, s, von, dauer, k)


def felder_live(art: str, v: int, c: int, tour_mittel: float, kt: int, ks: int, seed: int, rate: float | None = None, w_tour: float = 0.0,
                tour_sofort: float | None = None) -> list:
    """Die zwei Felder der Draufsicht als Liste von (Titel, Szene).
    * `dauer`: die Flotte im Messfenster (verteilter Start) neben dem offenen Modell mit Rate `rate` (der erreichte Durchsatz der Flotte).
    * `welle`: alle Fahrzeuge starten bei 0 neben verteiltem Start, ab Tick 1, über WELLE_TOUREN Tourdauern.
    * `fenster`: Flotte mit Abfahrtsfenster W = w_tour · tour_mittel neben dem Sofortstart mit Tourdauer `tour_sofort` (beide starten bei 0, wie in der Messung)."""
    if art not in ARTEN:
        raise ValueError("unbekannte Art: " + art)
    gemeinsam = {"kt": kt, "ks": ks, "seed": seed, "tour_ticks": tick(tour_mittel), "szene": art}
    t1, t2 = TITEL[art]
    if art == "dauer":
        if rate is None:
            raise ValueError("Art dauer braucht die Rate des offenen Modells")
        f1 = flotte_live(v, c, tour_mittel, kt, ks, seed, False, 0.0, SZENE_DAUER, None, dict(gemeinsam, fenster_ticks=0, tor=False, start="verteilt"))
        f2 = offen_live(rate, c, ks, seed, SZENE_DAUER, None, dict(gemeinsam))
    elif art == "welle":
        d = dauer_welle(tour_mittel)
        f1 = flotte_live(v, c, tour_mittel, kt, ks, seed, True, 0.0, d, 1, dict(gemeinsam, fenster_ticks=0, tor=False, start="zugleich"))
        f2 = flotte_live(v, c, tour_mittel, kt, ks, seed, False, 0.0, d, 1, dict(gemeinsam, fenster_ticks=0, tor=True, start="verteilt"))
    else:
        if tour_sofort is None or w_tour <= 0:
            raise ValueError("Art fenster braucht ein Fenster größer als 0 und die abgestimmte Tourdauer des Sofortstarts")
        fenster = w_tour * tour_mittel
        d = dauer_fenster(fenster)
        f1 = flotte_live(v, c, tour_mittel, kt, ks, seed, True, fenster, d, None, dict(gemeinsam, fenster_ticks=tick(fenster), tor=True, start="zugleich"))
        f2 = flotte_live(v, c, tour_sofort, kt, ks, seed, True, 0.0, d, None, dict(gemeinsam, fenster_ticks=0, tor=False, start="zugleich", tour_ticks=tick(tour_sofort)))
    return [(t1, f1), (t2, f2)]


def szene_text(sz: dict) -> str:
    """Kanonische Textform der Szene (für Hash und Einbettung): Schlüssel sortiert, keine Leerzeichen."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht. `felder`: Liste von (Titel, Szene), ein oder zwei Felder. Nur selbst erzeugte Daten übergeben. `<` steht im Datenblock als JSON-Escape,
    damit kein Text den Block beenden kann."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
