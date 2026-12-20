"""Kern gegen Handrechnung: Mini-Instanzen ohne Zufall, jede Zahl von Hand hergeleitet (PLAN-03 und PLAN-04)."""

import math

import numpy as np
import pytest

import fss_algorithm as A
import fss_zufall as z
from conftest import feste_flotte


def test_mini_instanz_v2_c1_wartezeiten_von_hand(mini):
    """Beide kommen bei 1 an: erstes wird 1–2 bedient, zweites wartet 1 (2–3). Zyklus 2: Ankünfte bei 3 und 4, kein Warten; ebenso alle weiteren."""
    lauf = A.simuliere(mini, 1)
    assert lauf.wait[:, 0].tolist() == [0.0, 1.0]
    assert lauf.wait[:, 1:].sum() == 0.0
    assert lauf.ank[:, :3].tolist() == [[1.0, 3.0, 5.0], [1.0, 4.0, 6.0]]
    assert lauf.wait[:, 0].mean() == 0.5  # Mittel im ersten Zyklus 0,5, danach 0


def test_mini_instanz_durchsatz_ist_eins_je_bedienzeit(mini):
    """2 Fahrzeuge je 2 Zeiteinheiten: ρ = 1 für c = 1, ein offenes Modell mit diesem Durchsatz wäre instabil, die Flotte wartet nie (ab Zyklus 2)."""
    lauf = A.simuliere(mini, 1)
    ank = np.sort(lauf.ank[:, 1:].ravel())
    assert np.diff(ank).tolist() == [1.0] * (len(ank) - 1)  # abwechselnd 3, 4, 5, 6, ...: eine Ankunft je Zeiteinheit
    with pytest.raises(ValueError, match="instabil"):
        A.offen_lauf(1.0, 100, 1, 1, 1)


def test_fenster_w4_mini_instanz_von_hand():
    """PLAN-04: c = 1, Bedienzeit 1, Tour 1, V = 2, W = 4. Beide kommen bei 1 an (0 und 1 Wartezeit, fertig bei 2 und 3), starten erst bei 4, kommen bei 5 an: wieder 0 und 1."""
    lauf = A.simuliere(feste_flotte(2, 5, 1.0, 1.0), 1, fenster=4.0)
    assert lauf.wait[0].tolist() == [0.0] * 5 and lauf.wait[1].tolist() == [1.0] * 5
    assert lauf.ank[0].tolist() == [1.0, 5.0, 9.0, 13.0, 17.0]
    assert lauf.abfahrt[0].tolist() == [0.0, 4.0, 8.0, 12.0, 16.0]
    assert lauf.wait.mean() == 0.5
    # Durchsatz 0,5: zwei Fahrzeuge je 4 Zeiteinheiten; im Zeitfenster Zyklen w..Z-1 zählen N = 2 (Z - w) Ankünfte über 4 (Z - 1 - w) Zeiteinheiten, Durchsatz (N - 1) / Länge
    w, d, n = A.fenster_auswertung(A.simuliere(feste_flotte(2, 40, 1.0, 1.0), 1, fenster=4.0), 10)
    assert (w, n) == (0.5, 60) and d == pytest.approx(59 / 116)
    assert d == pytest.approx(0.5, abs=0.01)


def test_sofortstart_mit_tour_3_bei_gleichem_durchsatz_wartet_im_dauerzustand_nie():
    """PLAN-04: Sofortstart mit Tour 3 (Durchsatz 0,5): beide kommen bei 3 an (0 und 1), danach bei 7 und 8, nie wieder Warten. Das Fenster erneuert die Pulks, der Sofortstart löst sie auf."""
    lauf = A.simuliere(feste_flotte(2, 5, 3.0, 1.0), 1)
    assert lauf.wait[:, 0].tolist() == [0.0, 1.0] and lauf.wait[:, 1:].sum() == 0.0
    assert lauf.ank[:, 1].tolist() == [7.0, 8.0]


def test_zwei_bediener_bei_zwei_fahrzeugen_warten_nie():
    assert A.simuliere(feste_flotte(2, 5, 1.0, 1.0), 2).wait.sum() == 0.0


def test_gleichzeitige_ankuenfte_gehen_nach_fahrzeugnummer(mini):
    assert A.simuliere(mini, 1).wait[0, 0] == 0.0  # Fahrzeug 0 zuerst, Fahrzeug 1 wartet


def test_engset_von_hand():
    """V = 2, c = 1, Tour 1, Rate 1: p ∝ [1, 2·1/1, 2·1/1·1/1·...]: p1 = 2, p2 = 2·(2−1)/1 = 2, Summe 5; L = (2 + 2·2)/5 = 1,2; Durchsatz = (2·1·1 + 1·1·2)/5 = 0,8; Wartezeit = 1,2/0,8 − 1 = 0,5."""
    w, d = A.engset(2, 1.0, 1)
    assert w == pytest.approx(0.5) and d == pytest.approx(0.8)


def test_engset_viele_bediener_keine_wartezeit():
    """c ≥ V: jeder hat einen eigenen Bediener, die Wartezeit ist null und der Durchsatz V / (Tour + 1)."""
    w, d = A.engset(4, 3.0, 4)
    assert w == pytest.approx(0.0, abs=1e-12) and d == pytest.approx(4 / 4.0)


def test_tour_mittel_aus_last():
    assert A.tour_mittel_aus_last(24, 2, 0.9) == pytest.approx(24 / 1.8 - 1)
    assert A.tour_mittel_aus_last(6, 2, 0.9) == pytest.approx(6 / 1.8 - 1)
    for V, c, rho in [(1, 2, 0.9), (1, 2, 0.5), (2, 3, 0.9)]:
        with pytest.raises(ValueError, match="zu klein"):
            A.tour_mittel_aus_last(V, c, rho)
    for rho in (0.0, 1.0, 1.5):
        with pytest.raises(ValueError):
            A.tour_mittel_aus_last(24, 2, rho)


def test_nominale_last_bei_der_tour_aus_last():
    """Ohne Warten dauert ein Zyklus Tour + 1; V Fahrzeuge erzeugen V / (Tour + 1) = ρ0 · c."""
    for V, c, rho in [(24, 2, 0.9), (6, 1, 0.7), (48, 3, 0.95)]:
        assert V / (A.tour_mittel_aus_last(V, c, rho) + 1.0) == pytest.approx(rho * c)


def test_stromschluessel_sind_bis_v_192_eindeutig_und_der_alte_kollidierte():
    zustaende = {A.strom(14200, zweck, nr) for zweck in (A.Z_ANKUNFT, A.Z_BEDIEN, A.Z_TOUR, A.Z_START) for nr in range(192)}
    assert len(zustaende) == 4 * 192
    assert z.strom_zustand(14200, A.Z_BEDIEN, 16) == z.strom_zustand(14200, A.Z_TOUR, 0)  # Vorlage: ab Fahrzeug 16 überlappen Bedienzeit- und Tourstrom
    assert A.strom(14200, A.Z_BEDIEN, 16) != A.strom(14200, A.Z_TOUR, 0)
    with pytest.raises(ValueError):
        A.strom(1, 1, 256)


def test_erlang_mittel_und_streuung():
    """Erlang-k mit Mittel m: Mittel m, Varianz m²/k (30000 Werte, Toleranz 4 Standardfehler)."""
    n = 30000
    for k in (1, 2, 16):
        x = A.erlang(14200, A.Z_TOUR, n, 5.0, k, 0)
        assert abs(x.mean() - 5.0) < 4 * (5.0 / math.sqrt(k)) / math.sqrt(n)
        assert abs(x.var() / (25.0 / k) - 1) < 0.06


def test_fenster_auswertung_verlangt_ein_nichtleeres_fenster(mini):
    lauf = A.simuliere(mini, 1)
    with pytest.raises(ValueError, match="warm"):
        A.fenster_auswertung(lauf, 5)
    kurz = A.simuliere(feste_flotte(2, 3, 1.0, 1.0), 1)
    assert A.fenster_auswertung(kurz, 0)[2] > 0


def test_zyklenauswertung_ist_nur_ein_gegenbeispiel_und_rechnet_anders(mini):
    w, _ = A.zyklen_auswertung(A.simuliere(mini, 1), 0)
    assert w == pytest.approx(1 / 12)  # eine Wartezeit 1 unter 12 Ankünften
