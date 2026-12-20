"""Kern der Demo (nur numpy/Standardbibliothek): eine Flotte aus V Fahrzeugen, die Touren fahren und zu einem Knoten mit c Bedienern zurückkehren.

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b):
`ziehe_flotte` zieht alle Zufallszahlen, `simuliere` ist die Ereignissimulation ohne Zufall (so rechnen die Handbeispiele und die Zweitsimulation
im Test mit denselben Zahlen), `fenster_auswertung` wertet nur im Zeitfenster aus, in dem ALLE Fahrzeuge noch fahren (sonst Rechtszensierung:
die schnellsten Fahrzeuge hören früher auf, die Flotte schrumpft am Ende, die Wartezeit sinkt), `offen_poisson` ist das offene Vergleichsmodell,
`engset` die exakte Lösung für exponentielle Tour und Bedienzeit.

Alle Zeiten sind in Bedienzeiten (mittlere Bedienzeit je Fahrzeug = 1).
"""

import heapq
import math
from dataclasses import dataclass

import numpy as np

import fss_zufall as z

# Zwecke der Zufallsströme; Strom = (Seed, Zweck, Fahrzeug)
Z_ANKUNFT, Z_BEDIEN, Z_TOUR, Z_START = 1, 2, 3, 5
FAHRZEUGE_MAX = 256  # so viele Fahrzeuge haben je Zweck einen eigenen Strom; in der App höchstens 192


def strom(seed: int, zweck: int, nr: int = 0) -> int:
    """Anfangszustand des Stroms (Seed, Zweck, Fahrzeug nr). Eindeutig für nr < 256 (die Vorlage `tk_zufall.strom_zustand` nur für nr < 16)."""
    if not 0 <= nr < FAHRZEUGE_MAX:
        raise ValueError(f"Fahrzeugnummer {nr} außerhalb von 0 bis {FAHRZEUGE_MAX - 1}")
    return z.splitmix_erste(((seed * 64 + zweck) * FAHRZEUGE_MAX + nr) & z.MASKE)


def gleich(seed: int, zweck: int, n: int, nr: int = 0) -> np.ndarray:
    return z.gleichverteilt(strom(seed, zweck, nr), n)


def expon(seed: int, zweck: int, n: int, mittel: float, nr: int = 0) -> np.ndarray:
    return -mittel * z.ln(1.0 - gleich(seed, zweck, n, nr))


def erlang(seed: int, zweck: int, n: int, mittel: float, k: int, nr: int = 0) -> np.ndarray:
    """n Erlang-k-Werte mit dem Mittel `mittel` (Summe von k Exponentiellen mit Mittel mittel/k); Variationskoeffizient 1/√k."""
    u = gleich(seed, zweck, n * k, nr).reshape(n, k)
    return (-(mittel / k) * z.ln(1.0 - u)).sum(axis=1)


@dataclass(frozen=True)
class Zug:
    """Alle Zufallszahlen eines Laufs: Tourdauern und Bedienzeiten je (Fahrzeug, Zyklus) und die Startzeiten der ersten Tour."""
    tour: np.ndarray   # (V, Zyklen)
    bed: np.ndarray    # (V, Zyklen)
    start: np.ndarray  # (V,)


@dataclass(frozen=True)
class Lauf:
    """Ergebnis einer Simulation, je (Fahrzeug, Zyklus): Abfahrt zur Tour, Ankunft am Knoten, Wartezeit, Ende der Bedienung."""
    abfahrt: np.ndarray
    ank: np.ndarray
    wait: np.ndarray
    ende: np.ndarray


def ziehe_flotte(V: int, tour_mittel: float, kt: int, ks: int, zyklen: int, seed: int, synchron: bool) -> Zug:
    """Tour Erlang-kt mit Mittel `tour_mittel`, Bedienzeit Erlang-ks mit Mittel 1. synchron: alle starten bei 0, sonst gleichverteilt über eine Tourdauer."""
    if not 1 <= V <= FAHRZEUGE_MAX:
        raise ValueError(f"V = {V} außerhalb von 1 bis {FAHRZEUGE_MAX}")
    tour = np.empty((V, zyklen))
    bed = np.empty((V, zyklen))
    for v in range(V):
        tour[v] = erlang(seed, Z_TOUR, zyklen, tour_mittel, kt, v)
        bed[v] = erlang(seed, Z_BEDIEN, zyklen, 1.0, ks, v)
    start = np.zeros(V) if synchron else gleich(seed, Z_START, V) * tour_mittel
    return Zug(tour, bed, start)


def naechste_abfahrt(fertig: float, fenster: float) -> float:
    """Frühester erlaubter Start nach der Rückkehr: sofort (fenster = 0) oder zum nächsten Vielfachen des Fensters."""
    return fertig if fenster <= 0 else math.ceil(fertig / fenster) * fenster


def simuliere(zug: Zug, c: int, fenster: float = 0.0) -> Lauf:
    """FIFO-Knoten mit c gleichen Bedienern; die Fahrzeuge kommen nach (Abfahrt + Tour) an und fahren nach der Bedienung wieder los.

    Ankünfte werden in der Reihenfolge ihrer Zeit bearbeitet (bei gleicher Zeit das kleinere Fahrzeug zuerst); jede Ankunft geht an den Bediener,
    der am frühesten frei wird. fenster > 0: Ein Fahrzeug startet seine nächste Tour erst zum nächsten Vielfachen des Fensters (auch die erste)."""
    V, Z = zug.tour.shape
    if c < 1:
        raise ValueError("c muss mindestens 1 sein")
    tour, bed = zug.tour.tolist(), zug.bed.tolist()
    abf = [[0.0] * Z for _ in range(V)]
    ank = [[0.0] * Z for _ in range(V)]
    wait = [[0.0] * Z for _ in range(V)]
    ende = [[0.0] * Z for _ in range(V)]
    ereignisse = []
    for v in range(V):
        d = naechste_abfahrt(float(zug.start[v]), fenster)
        abf[v][0] = d
        ereignisse.append((d + tour[v][0], v, 0))
    heapq.heapify(ereignisse)
    frei = [0.0] * c
    while ereignisse:
        a, v, k = heapq.heappop(ereignisse)
        f = heapq.heappop(frei)
        st = a if a > f else f
        fin = st + bed[v][k]
        heapq.heappush(frei, fin)
        ank[v][k], wait[v][k], ende[v][k] = a, st - a, fin
        if k + 1 < Z:
            d = naechste_abfahrt(fin, fenster)
            abf[v][k + 1] = d
            heapq.heappush(ereignisse, (d + tour[v][k + 1], v, k + 1))
    return Lauf(np.array(abf), np.array(ank), np.array(wait), np.array(ende))


def fenster_auswertung(lauf: Lauf, warm: int) -> tuple[float, float, int]:
    """(mittlere Wartezeit, Durchsatz, Zahl der Ankünfte) im Zeitfenster, in dem ALLE Fahrzeuge noch fahren.

    Fenster: von dem Zeitpunkt, an dem das letzte Fahrzeug seinen Zyklus `warm` (null-basiert) erreicht, bis zu dem Zeitpunkt, an dem das erste Fahrzeug
    seinen letzten Zyklus erreicht. Der Durchsatz zählt die Intervalle zwischen den Ankünften (N − 1 geteilt durch die Länge), nicht N."""
    Z = lauf.ank.shape[1]
    if not 0 <= warm < Z - 1:
        raise ValueError(f"warm = {warm} passt nicht zu {Z} Zyklen")
    t_lo = float(lauf.ank[:, warm].max())
    t_hi = float(lauf.ank[:, Z - 1].min())
    if t_hi <= t_lo:
        raise ValueError("Zeitfenster ist leer: mehr Zyklen oder weniger Einschwingen wählen")
    maske = (lauf.ank >= t_lo) & (lauf.ank <= t_hi)
    n = int(maske.sum())
    return float(lauf.wait[maske].mean()), (n - 1) / (t_hi - t_lo), n


def zyklen_auswertung(lauf: Lauf, warm: int) -> tuple[float, float]:
    """Die FALSCHE Auswertung nach fester Zyklenzahl (Rechtszensierung), nur als Gegenbeispiel: Mittel aller Wartezeiten ab Zyklus `warm`
    und Durchsatz als Zahl dieser Ankünfte durch die Zeit vom frühesten bis zum spätesten von ihnen."""
    w = lauf.wait[:, warm:]
    a = lauf.ank[:, warm:]
    return float(w.mean()), (a.size - 1) / float(a.max() - a.min())


def knoten(ankuenfte: np.ndarray, bedienzeiten: np.ndarray, c: int) -> np.ndarray:
    """FIFO-Knoten mit c Bedienern für eine fest vorgegebene, aufsteigende Ankunftsfolge: gibt die Wartezeiten."""
    frei = [0.0] * c
    w = np.empty(len(ankuenfte))
    for i, (a, s) in enumerate(zip(ankuenfte.tolist(), bedienzeiten.tolist())):
        f = heapq.heappop(frei)
        st = a if a > f else f
        w[i] = st - a
        heapq.heappush(frei, st + s)
    return w


def offen_lauf(rate: float, n: int, c: int, ks: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Offenes Modell: Poisson-Ankünfte mit der Rate `rate` (je Bedienzeit), Bedienzeit Erlang-ks, c Bediener, FIFO. Gibt (Ankunftszeiten, Wartezeiten)."""
    if rate >= c:
        raise ValueError(f"Rate {rate} ≥ c = {c}: das offene Modell ist instabil, die Wartezeit unendlich")
    a = np.cumsum(expon(seed, Z_ANKUNFT, n, 1.0 / rate))
    s = erlang(seed, Z_BEDIEN, n, 1.0, ks)
    return a, knoten(a, s, c)


def offen_poisson(rate: float, n: int, c: int, ks: int, seed: int, warm: int) -> float:
    """Mittlere Wartezeit im offenen Modell (siehe `offen_lauf`); die ersten `warm` Ankünfte zählen nicht."""
    if not 0 <= warm < n:
        raise ValueError(f"warm = {warm} passt nicht zu n = {n}")
    return float(offen_lauf(rate, n, c, ks, seed)[1][warm:].mean())


def engset(V: int, tour_mittel: float, c: int, mu: float = 1.0) -> tuple[float, float]:
    """Exakte Lösung des geschlossenen M/M/c//V als Geburts-Sterbe-Kette: V Fahrzeuge, exponentielle Tour mit Mittel `tour_mittel`,
    exponentielle Bedienzeit mit Rate mu, c Bediener. Gibt (mittlere Wartezeit, Durchsatz) zurück."""
    g = 1.0 / tour_mittel
    p = [1.0]
    for n in range(V):
        p.append(p[-1] * (V - n) * g / (min(n + 1, c) * mu))
    s = sum(p)
    p = [x / s for x in p]
    L = sum(n * x for n, x in enumerate(p))
    durchsatz = sum((V - n) * g * x for n, x in enumerate(p))
    return L / durchsatz - 1.0 / mu, durchsatz


def tour_mittel_aus_last(V: int, c: int, rho0: float) -> float:
    """Tourdauer, bei der die Flotte ohne Warten die nominale Last rho0 (je Bediener) erzeugt: V / (rho0 · c) − 1 (Bedienzeit 1)."""
    if not 0 < rho0 < 1:
        raise ValueError("rho0 muss in (0, 1) liegen")
    t = V / (rho0 * c) - 1.0
    if t <= 0:
        raise ValueError(f"V = {V} ist zu klein für c = {c} und rho0 = {rho0}: die Tour müsste kürzer als null sein")
    return t


def schlange_verlauf(lauf_ank: np.ndarray, lauf_wait: np.ndarray, zeiten: np.ndarray) -> np.ndarray:
    """Zahl der wartenden Fahrzeuge (angekommen, Bedienung noch nicht begonnen) zu den Zeitpunkten `zeiten`."""
    a = np.sort(lauf_ank.ravel())
    s = np.sort((lauf_ank + lauf_wait).ravel())
    return np.searchsorted(a, zeiten, side="right") - np.searchsorted(s, zeiten, side="right")
