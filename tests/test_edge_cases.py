"""Randfälle (DEMO-PLAYBOOK §12): V = 1, V = c, V = 2, Gleichstand, Regler an den Rändern, ungültige Eingaben."""

import numpy as np
import pytest

import fss_algorithm as A
import fss_constants as C
import fss_evaluation as ev
import fss_messung as M
from conftest import feste_flotte


def test_ein_fahrzeug_wartet_nie_und_faehrt_im_takt_tour_plus_bedienzeit():
    lauf = A.simuliere(feste_flotte(1, 4, 2.0, 1.0), 1)
    assert lauf.wait.sum() == 0 and lauf.ank[0].tolist() == [2.0, 5.0, 8.0, 11.0]


def test_zwei_fahrzeuge_ein_bediener_n_gleich_2():
    lauf = A.simuliere(feste_flotte(2, 3, 1.0, 1.0), 1)
    assert lauf.wait[:, 0].tolist() == [0.0, 1.0]


def test_ein_zyklus_je_fahrzeug_braucht_kein_fenster_und_das_fenster_verlangt_mehr():
    lauf = A.simuliere(feste_flotte(3, 1, 1.0, 1.0), 1)
    assert lauf.wait.tolist() == [[0.0], [1.0], [2.0]]
    with pytest.raises(ValueError):
        A.fenster_auswertung(lauf, 0)


def test_fahrzeuge_ausserhalb_des_stromraums_und_leere_bediener_werden_abgelehnt():
    with pytest.raises(ValueError):
        A.ziehe_flotte(0, 1.0, 1, 1, 5, 1, True)
    with pytest.raises(ValueError):
        A.ziehe_flotte(257, 1.0, 1, 1, 5, 1, True)
    with pytest.raises(ValueError):
        A.simuliere(feste_flotte(2, 2, 1.0, 1.0), 0)


def test_v_192_hat_eindeutige_stroeme_und_laeuft():
    lauf = A.simuliere(A.ziehe_flotte(192, A.tour_mittel_aus_last(192, 2, 0.9), 4, 2, 40, 14200, False), 2)
    assert lauf.wait.shape == (192, 40) and np.isfinite(lauf.wait).all()


def test_offenes_modell_lehnt_rate_ab_c_ab_und_warm_ab_n_ab():
    with pytest.raises(ValueError, match="instabil"):
        A.offen_poisson(2.0, 100, 2, 2, 1, 10)
    with pytest.raises(ValueError):
        A.offen_poisson(1.0, 100, 2, 2, 1, 100)


def test_verhaeltnis_ohne_wartezeit_der_flotte_ist_nicht_definiert():
    q = M.verhaeltnis((1.0, 0.1), (0.0, 0.0))
    assert q[0] != q[0] and q[1] != q[1]  # NaN


def test_alle_regler_an_den_raendern_rechnen():
    for v in (C.V_MIN, C.V_MAX):
        for c in (C.C_MIN, C.C_MAX):
            for rho in (C.RHO_MIN, C.RHO_MAX):
                s = ev.Settings(v, c, rho, C.KT_STEPS[-1], C.KS_STEPS[0])
                assert s.tour_mittel > 0
                a = ev.analyse(s)
                assert np.isfinite(a.durchsatz[0]) and a.durchsatz[0] <= 1.01 * s.rho0 * c  # Schätzwert aus 12 Läufen: bei V ≤ c (kein Warten) streut er um den nominalen Wert


def test_regler_grenzen_halten_die_tour_immer_positiv():
    assert C.V_MIN > C.C_MAX * C.RHO_MAX / 100


def test_mittel_se_mit_einem_wert_hat_standardfehler_null():
    assert M.mittel_se([2.0]) == (2.0, 0.0)


def test_wirkung_braucht_zehn_prozent_und_drei_standardfehler():
    assert M.ist_wirkung(0.31, 0.1, 0.10) is True
    assert M.ist_wirkung(0.299, 0.1, 0.10) is False   # unter 3 Standardfehlern
    assert M.ist_wirkung(0.31, 0.1, 0.0999) is False  # unter 10 %
    assert M.ist_wirkung(0.30, 0.0, 0.5) is False     # Standardfehler 0: nicht belegt


def test_tour_fuer_durchsatz_meldet_unerreichbares_ziel():
    with pytest.raises(ValueError, match="außerhalb"):
        M.tour_fuer_durchsatz(5.0, 24, 2, 4, 2, M.ABSTIMM_SEEDS[:2], schritte=3)  # mehr als c·1 Fahrzeuge je Bedienzeit gibt es nicht
