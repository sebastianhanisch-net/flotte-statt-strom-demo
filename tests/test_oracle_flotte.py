"""Orakel-Tests (DEMO-PLAYBOOK §12): Der Kern gegen einen ANDEREN Rechenweg.

1. Engset (Geburts-Sterbe-Kette) gegen die Simulation bei exponentieller Tour und Bedienzeit, V = 6, 12, 24, Wartezeit und Durchsatz innerhalb 3 Standardfehler
   (Seeds 14200 bis 14239, im Zeitfenster). Das ist zugleich der Test gegen die Rechtszensierung: nach fester Zyklenzahl ausgewertet fällt er durch.
2. Zweiter exakter Rechenweg für dieselbe Kette: Mean Value Analysis (lastabhängig) und exakte Brüche.
3. Offenes Modell (Poisson, exponentielle Bedienung) gegen Erlang C und die M/M/1-Formel.
4. Zweitsimulation: eine zweite, bewusst einfache Ereignissimulation (lineare Suche statt Halde) liefert bitgleiche Ergebnisse.
"""

import math
from fractions import Fraction

import numpy as np
import pytest

import fss_algorithm as A
import fss_messung as M


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 1. Engset gegen Simulation
# ---------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("V", [6, 12, 24])
def test_simulation_trifft_engset_im_zeitfenster(V):
    r = M.engset_probe(V)
    assert r["abstand_wait"] <= 3 and r["abstand_durchsatz"] <= 3, r


def test_rechtszensierung_faellt_beim_orakel_durch_und_das_zeitfenster_nicht():
    """Dieselben Läufe: nach fester Zyklenzahl ausgewertet liegt die Wartezeit mindestens 3 Standardfehler unter der exakten Lösung, im Zeitfenster innerhalb 3."""
    r = M.zensur_probe(V=24)
    assert r["abstand_zyklen"] <= -3, r
    assert abs(r["abstand_fenster"]) <= 3, r


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 2. Zweite Rechenwege für die exakte Lösung
# ---------------------------------------------------------------------------------------------------------------------------------------------

def mva(V: int, tour: float, c: int, mu: float = 1.0) -> tuple[float, float]:
    """Lastabhängige Mean Value Analysis: Verzögerungsstation (Tour) + Bedienstation mit Rate min(j, c)·mu. Gibt (Wartezeit, Durchsatz)."""
    p_prev = {0: 1.0}  # p(j | n−1) für n−1 = 0
    X = R = 0.0
    for n in range(1, V + 1):
        R = sum(j / (min(j, c) * mu) * p_prev.get(j - 1, 0.0) for j in range(1, n + 1))
        X = n / (tour + R)
        p = {j: X / (min(j, c) * mu) * p_prev.get(j - 1, 0.0) for j in range(1, n + 1)}
        p[0] = 1.0 - sum(p.values())
        p_prev = p
    return R - 1.0 / mu, X


@pytest.mark.parametrize("V,tour,c", [(2, 1.0, 1), (6, 2.33, 2), (12, 5.67, 2), (24, 12.33, 2), (30, 9.0, 3), (5, 0.5, 1), (4, 3.0, 4)])
def test_engset_gegen_mean_value_analysis(V, tour, c):
    w1, d1 = A.engset(V, tour, c)
    w2, d2 = mva(V, tour, c)
    assert w1 == pytest.approx(w2, rel=1e-9, abs=1e-12)
    assert d1 == pytest.approx(d2, rel=1e-9)


def engset_exakt(V: int, tour: Fraction, c: int):
    """Geburts-Sterbe-Kette in exakten Brüchen (mu = 1)."""
    g = 1 / tour
    p = [Fraction(1)]
    for n in range(V):
        p.append(p[-1] * (V - n) * g / min(n + 1, c))
    s = sum(p)
    p = [x / s for x in p]
    L = sum(n * x for n, x in enumerate(p))
    X = sum((V - n) * g * x for n, x in enumerate(p))
    return L / X - 1, X


@pytest.mark.parametrize("V,tour,c", [(2, Fraction(1), 1), (6, Fraction(7, 3), 2), (12, Fraction(17, 3), 2), (9, Fraction(4), 3)])
def test_engset_gegen_exakte_brueche(V, tour, c):
    w_ex, d_ex = engset_exakt(V, tour, c)
    w, d = A.engset(V, float(tour), c)
    assert w == pytest.approx(float(w_ex), rel=1e-9, abs=1e-12) and d == pytest.approx(float(d_ex), rel=1e-9)


def test_littles_gesetz_in_der_exakten_loesung():
    """V = Durchsatz · (Tour + 1 + Wartezeit) (Bedienzeit 1)."""
    for V, tour, c in [(6, 2.33, 2), (24, 12.33, 2), (30, 9.0, 3)]:
        w, d = A.engset(V, tour, c)
        assert V == pytest.approx(d * (tour + 1.0 + w), rel=1e-9)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 3. Offenes Modell gegen Erlang C
# ---------------------------------------------------------------------------------------------------------------------------------------------

def erlang_c_wq(lam: float, c: int, mu: float = 1.0) -> float:
    a = lam / mu
    rho = a / c
    kopf = sum(a ** k / math.factorial(k) for k in range(c))
    letzter = a ** c / math.factorial(c) / (1.0 - rho)
    return letzter / (kopf + letzter) / (c * mu - lam)


@pytest.mark.parametrize("c,rho", [(1, 0.6), (1, 0.8), (2, 0.6), (2, 0.8)])
def test_offenes_modell_gegen_erlang_c_und_mm1(c, rho):
    lam = rho * c
    w = [A.offen_poisson(lam, 20000, c, 1, s, 300) for s in M.SEEDS]
    m, se = M.mittel_se(w)
    exakt = rho / (1 - rho) if c == 1 else erlang_c_wq(lam, c)
    assert abs(m - exakt) <= 3 * se, (m, se, exakt)


def test_erlang_c_gegen_mm1_von_hand():
    assert erlang_c_wq(0.5, 1) == pytest.approx(0.5 / (1 - 0.5))  # ρ/(1−ρ) für M/M/1 bei Bedienzeit 1


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 4. Zweitsimulation, bitgleich
# ---------------------------------------------------------------------------------------------------------------------------------------------

def zweitsimulation(zug: A.Zug, c: int, fenster: float):
    """Bewusst einfach: eine Liste der nächsten Ankunft je Fahrzeug, lineare Suche nach der frühesten (bei Gleichstand kleinere Nummer), lineare Suche nach dem frühesten freien Bediener."""
    V, Z = zug.tour.shape

    def frei_ab(fertig):
        return fertig if fenster <= 0 else math.ceil(fertig / fenster) * fenster

    naechste = [frei_ab(float(zug.start[v])) + float(zug.tour[v, 0]) for v in range(V)]
    zyklus = [0] * V
    bediener = [0.0] * c
    wait = np.zeros((V, Z))
    ank = np.zeros((V, Z))
    erledigt = 0
    while erledigt < V * Z:
        v = min((v for v in range(V) if zyklus[v] < Z), key=lambda i: (naechste[i], i))
        k = zyklus[v]
        a = naechste[v]
        b = min(range(c), key=lambda i: bediener[i])
        start = max(a, bediener[b])
        fin = start + float(zug.bed[v, k])
        bediener[b] = fin
        wait[v, k], ank[v, k] = start - a, a
        zyklus[v] += 1
        erledigt += 1
        if zyklus[v] < Z:
            naechste[v] = frei_ab(fin) + float(zug.tour[v, k + 1])
    return wait, ank


@pytest.mark.parametrize("fenster", [0.0, 3.5])
def test_zweitsimulation_ist_bitgleich_auf_zufallsinstanzen(fenster):
    rng = np.random.default_rng(7)  # nur die Wahl der Testinstanzen, nicht Teil der Demo
    for i in range(40):
        V, c = int(rng.integers(1, 13)), int(rng.integers(1, 4))
        kt, ks = int(rng.choice([1, 2, 4, 16])), int(rng.choice([1, 2, 16]))
        tm = float(rng.uniform(0.5, 15.0))
        zug = A.ziehe_flotte(V, tm, kt, ks, 25, 14250 + i, bool(rng.integers(0, 2)))
        lauf = A.simuliere(zug, c, fenster)
        wait2, ank2 = zweitsimulation(zug, c, fenster)
        assert np.array_equal(lauf.wait, wait2) and np.array_equal(lauf.ank, ank2), (i, V, c, kt, ks, tm)


def test_zweitsimulation_trifft_auch_die_mini_instanz(mini):
    assert np.array_equal(zweitsimulation(mini, 1, 0.0)[0], A.simuliere(mini, 1).wait)


def test_kennzahlen_der_app_gegen_unabhaengige_rechnung():
    """Die Wartezeit im Fenster nochmals von Hand aus den Rohdaten: Maske, Mittel, Durchsatz."""
    zug = A.ziehe_flotte(12, 5.0, 4, 2, 120, 14251, False)
    lauf = A.simuliere(zug, 2)
    t_lo = max(lauf.ank[v, 20] for v in range(12))
    t_hi = min(lauf.ank[v, 119] for v in range(12))
    sel = [lauf.wait[v, k] for v in range(12) for k in range(120) if t_lo <= lauf.ank[v, k] <= t_hi]
    w, d, n = A.fenster_auswertung(lauf, 20)
    assert n == len(sel) and w == pytest.approx(sum(sel) / len(sel), rel=1e-12) and d == pytest.approx((len(sel) - 1) / (t_hi - t_lo), rel=1e-12)


def test_schlange_verlauf_gegen_zaehlung():
    lauf = A.simuliere(A.ziehe_flotte(8, 3.0, 2, 2, 60, 14252, False), 1)
    for t in (10.0, 55.5, 120.25):
        zaehl = sum(1 for v in range(8) for k in range(60) if lauf.ank[v, k] <= t < lauf.ank[v, k] + lauf.wait[v, k])
        assert int(A.schlange_verlauf(lauf.ank, lauf.wait, np.array([t]))[0]) == zaehl
