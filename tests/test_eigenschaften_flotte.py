"""Eigenschaftstests (ORACLE-PLAYBOOK §5.2): Aussagen, die für Flotte und Knoten gelten müssen, ohne dass man das richtige Ergebnis kennt.

Jede Eigenschaft: feste Seeds, kleine Instanzen, unter 10 s. Gilt eine Eigenschaft nur im Mittel über Seeds, steht das im Test (Einzelläufe streuen)."""

import numpy as np
import pytest

import fss_algorithm as A
import fss_messung as M
from conftest import feste_flotte

SEEDS12 = M.SEEDS[:12]


def _mittel(V, c=2, rho=0.9, kt=4, ks=2, seeds=SEEDS12, **kw):
    return M.flotte(V, c, rho, kt, ks, seeds, **kw)


def test_durchsatz_nie_ueber_dem_nominalen_und_nicht_fallend_in_v():
    d = [_mittel(V)["durchsatz"][0] for V in (6, 12, 24, 48)]
    assert all(x < 0.9 * 2 for x in d)
    assert all(b > a for a, b in zip(d, d[1:]))


def test_wartezeit_der_flotte_steigt_mit_v_bei_gleicher_last():
    w = [_mittel(V)["wait"][0] for V in (6, 12, 24, 48)]
    assert all(b > a for a, b in zip(w, w[1:]))


def test_verhaeltnis_offen_zu_flotte_ist_ueber_eins_und_faellt_in_v():
    q = [M.vergleich_offen(V, 2, 0.9, 4, 2, SEEDS12)["verhaeltnis"][0] for V in (6, 12, 24, 48)]
    assert all(x > 1 for x in q)
    assert all(b < a for a, b in zip(q, q[1:]))


def test_gleicher_seed_gleiches_ergebnis_anderer_seed_anderes():
    a = A.simuliere(A.ziehe_flotte(12, 5.0, 4, 2, 60, 14200, False), 2)
    b = A.simuliere(A.ziehe_flotte(12, 5.0, 4, 2, 60, 14200, False), 2)
    c = A.simuliere(A.ziehe_flotte(12, 5.0, 4, 2, 60, 14201, False), 2)
    assert np.array_equal(a.wait, b.wait) and np.array_equal(a.ank, b.ank)
    assert not np.array_equal(a.wait, c.wait)


def test_der_lauf_haengt_nicht_an_der_reihenfolge_unabhaengiger_laeufe():
    f = lambda s: M.flotte(8, 2, 0.9, 4, 2, (s,))["wait"][0]  # noqa: E731
    vor = [f(s) for s in (14200, 14201, 14202)]
    rueck = [f(s) for s in (14202, 14201, 14200)][::-1]
    assert vor == rueck


@pytest.mark.parametrize("V,c", [(1, 1), (1, 2), (2, 2), (3, 5), (4, 4)])
def test_eine_flotte_mit_hoechstens_c_fahrzeugen_wartet_nie(V, c):
    """V ≤ c: jedes Fahrzeug hat einen eigenen Bediener, die Wartezeit ist exakt 0 (nicht nur klein)."""
    for s in SEEDS12[:5]:
        assert A.simuliere(A.ziehe_flotte(V, 3.0, 2, 2, 40, s, False), c).wait.max() == 0.0


def test_ein_bediener_mehr_senkt_die_wartezeit_im_mittel():
    tm = A.tour_mittel_aus_last(12, 2, 0.9)  # dieselbe Tourdauer für alle c
    w = [M.flotte(12, c, 0.9, 4, 2, SEEDS12, tour_mittel=tm)["wait"][0] for c in (1, 2, 3)]
    assert w[0] > w[1] > w[2]


def test_alle_zeiten_mit_faktor_multipliziert_skaliert_die_wartezeiten():
    """Skalierung: Touren, Bedienzeiten, Starts und Fenster mit a > 0 multipliziert: Wartezeiten und Ankünfte mit a (Fließkomma: relative Toleranz)."""
    zug = A.ziehe_flotte(10, 6.0, 4, 2, 50, 14253, False)
    a = 2.5
    gross = A.Zug(zug.tour * a, zug.bed * a, zug.start * a)
    for W in (0.0, 4.0):
        l1, l2 = A.simuliere(zug, 2, W), A.simuliere(gross, 2, W * a)
        assert np.allclose(l2.wait, a * l1.wait, rtol=1e-9, atol=1e-9) and np.allclose(l2.ank, a * l1.ank, rtol=1e-9)


def test_fahrzeuge_umnummerieren_aendert_die_gesamtstatistik_nicht():
    """Gilt ohne Gleichstände bei den Ankünften (stetige Verteilungen): dieselben Zufallszahlen auf andere Fahrzeugnummern gelegt, dieselbe Wartezeitverteilung."""
    zug = A.ziehe_flotte(9, 4.0, 4, 2, 40, 14254, False)
    perm = np.random.default_rng(3).permutation(9)
    l1 = A.simuliere(zug, 2)
    l2 = A.simuliere(A.Zug(zug.tour[perm], zug.bed[perm], zug.start[perm]), 2)
    assert np.array_equal(np.sort(l1.wait.ravel()), np.sort(l2.wait.ravel()))
    assert np.array_equal(l1.wait[perm], l2.wait)


def test_abfahrt_nie_vor_der_rueckkehr_und_jede_abfahrt_ein_vielfaches_von_w():
    for W in (0.5, 3.0, 7.25):
        zug = A.ziehe_flotte(10, 5.0, 4, 2, 40, 14255, True)
        lauf = A.simuliere(zug, 2, W)
        assert (lauf.abfahrt[:, 1:] >= lauf.ende[:, :-1]).all()                     # nie vor der Rückkehr (Ende der Bedienung)
        assert (lauf.abfahrt[:, 1:] - lauf.ende[:, :-1] < W + 1e-9).all()          # und höchstens ein Fenster später
        k = lauf.abfahrt / W
        assert np.allclose(k, np.round(k), atol=1e-9)                              # Vielfaches von W


def test_der_durchsatz_mit_fenster_ist_nicht_steigend_in_w():
    d = [M.flotte(24, 2, 0.9, 4, 2, SEEDS12[:6], synchron=True, fenster=W)["durchsatz"][0] for W in (0, 1, 2, 4, 8, 16)]
    assert all(b <= a * 1.01 for a, b in zip(d, d[1:]))


def test_fenster_gegen_null_ist_der_sofortstart():
    zug = A.ziehe_flotte(10, 5.0, 4, 2, 40, 14256, True)
    l0, l1 = A.simuliere(zug, 2, 0.0), A.simuliere(zug, 2, 1e-9)
    assert np.allclose(l0.wait, l1.wait, atol=1e-6) and np.allclose(l0.ank, l1.ank, atol=1e-6)


def test_ein_fenster_fuehrt_ein_fahrzeug_nie_vor_seine_eigene_ankunft_und_ankuenfte_bleiben_geordnet():
    lauf = A.simuliere(A.ziehe_flotte(7, 5.0, 4, 2, 30, 14257, False), 2, 2.0)
    assert (np.diff(lauf.ank, axis=1) > 0).all()  # jedes Fahrzeug kommt in jedem Zyklus später an


# --- Zweig-Tests: jede Variante weicht auf mindestens einer Instanz von der Nachbarvariante ab ---------------------------------------------------

def test_flotte_und_offenes_modell_weichen_voneinander_ab():
    r = M.vergleich_offen(12, 2, 0.9, 4, 2, SEEDS12)
    assert abs(r["wait_flotte"][0] - r["wait_offen"][0]) > 3 * (r["wait_flotte"][1] + r["wait_offen"][1])


def test_synchroner_und_unsynchroner_start_weichen_im_zyklus_1_ab():
    a = M.zyklus_verlauf(24, 2, 0.8, 64, 2, 3, SEEDS12[:6], True)
    b = M.zyklus_verlauf(24, 2, 0.8, 64, 2, 3, SEEDS12[:6], False)
    assert a[0] > 2 * b[0]


def test_fenster_und_sofortstart_weichen_bei_grossem_w_ab_bei_kleinem_nicht():
    gross = M.fenster_vergleich(24, 2, 0.9, 4, 2, 16.0, SEEDS12[:8], M.ABSTIMM_SEEDS[:4], schritte=10)
    klein = M.fenster_vergleich(24, 2, 0.9, 4, 2, 1.0, SEEDS12[:8], M.ABSTIMM_SEEDS[:4], schritte=10)
    assert gross["U"] > 3 * gross["U_se"] and gross["U_rel"] >= 0.10  # 8 Seeds: Wirkung im Sinn der Messreihe
    assert abs(klein["U_rel"]) < 0.10 and abs(klein["U"]) < 3 * klein["U_se"]


def test_abstimmung_trifft_den_durchsatz_auf_ein_prozent():
    z = M.fenster_vergleich(24, 2, 0.9, 4, 2, 8.0, SEEDS12[:8], M.ABSTIMM_SEEDS[:4], schritte=10)
    assert abs(z["durchsatz_sofort"][0] / z["durchsatz_fenster"][0] - 1) < 0.01
    assert z["tour_sofort"] > A.tour_mittel_aus_last(24, 2, 0.9)  # das Fenster bremst: der Sofortstart braucht eine längere Tour für denselben Durchsatz
