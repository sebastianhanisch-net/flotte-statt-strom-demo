"""Verdikte (reine Funktionen): Schwellen und jede Zahl im Text an handgesetzten Werten (DEMO-PLAYBOOK §12)."""

import numpy as np

import fss_evaluation as ev


def _analyse(wait_f=(0.95, 0.01), wait_o=(1.82, 0.05), q=(1.92, 0.05), v=24, c=2, durchsatz=1.68, nominal=1.8):
    s = ev.Settings(v=v, c=c)
    return ev.Analysis(s, nominal, (durchsatz, 0.001), durchsatz / c, wait_f, wait_o, q, None, 12)


def test_kernfrage_deutliche_ueberschaetzung():
    kind, text = ev.verdict_kernfrage(_analyse())
    assert kind == "success"
    for zahl in ("1,92-Fache", "1,82", "0,95", "1,68", "1,80", "12 Seeds", "± 0,05"):
        assert zahl in text, (zahl, text)


def test_kernfrage_kleine_aber_nachweisbare_ueberschaetzung_ist_info():
    kind, text = ev.verdict_kernfrage(_analyse(wait_f=(2.0, 0.01), wait_o=(2.6, 0.05), q=(1.30, 0.05)))
    assert kind == "info" and "1,30-Fache" in text


def test_kernfrage_kein_nachweisbarer_unterschied_ist_warnung_ohne_fache():
    kind, text = ev.verdict_kernfrage(_analyse(q=(1.05, 0.05)))
    assert kind == "warning" and "Fache" not in text and "1,05" in text


def test_kernfrage_flotte_die_nie_wartet():
    kind, text = ev.verdict_kernfrage(_analyse(wait_f=(0.0, 0.0), q=(float("nan"), float("nan")), v=2, c=2))
    assert kind == "info" and "wartet nie" in text and "V = 2" in text and "c = 2" in text and "1,82" in text


def test_tabelle_fallend_und_ueber_eins():
    rows = [{"V": 6, "verhaeltnis": (3.78, 0.09)}, {"V": 24, "verhaeltnis": (1.89, 0.05)}, {"V": 192, "verhaeltnis": (1.27, 0.05)}]
    kind, text = ev.verdict_tabelle(rows)
    assert kind == "success" and "bei V = 6 bei 3,78" in text and "V = 192 bei 1,27" in text and "fällt mit V" in text


def test_tabelle_nicht_fallend_ist_warnung():
    rows = [{"V": 6, "verhaeltnis": (1.5, 0.01)}, {"V": 24, "verhaeltnis": (2.5, 0.01)}]
    kind, text = ev.verdict_tabelle(rows)
    assert kind == "warning" and "**nicht**" in text


def test_tabelle_mit_flotte_ohne_wartezeit_ist_warnung():
    kind, text = ev.verdict_tabelle([{"V": 2, "verhaeltnis": (float("nan"), float("nan"))}])
    assert kind == "warning" and "nie wartet" in text


def test_engset_besteht_bis_drei_standardfehler_und_faellt_darueber():
    ok = [{"V": 6, "abstand_wait": 0.1, "abstand_durchsatz": 2.9}]
    bad = [{"V": 6, "abstand_wait": 0.1, "abstand_durchsatz": 3.1}]
    assert ev.verdict_engset(ok)[0] == "success" and "2,9" in ev.verdict_engset(ok)[1]
    kind, text = ev.verdict_engset(bad)
    assert kind == "error" and "3,1" in text


def test_zensur_erwarteter_unterschied_und_ausbleibender():
    z = {"exakt": 1.168, "zyklen": (1.109, 0.011), "fenster": (1.168, 0.012), "abstand_zyklen": -5.2, "abstand_fenster": 0.0}
    kind, text = ev.verdict_zensur(z)
    assert kind == "success" and "-5,2" in text and "1,109" in text and "1,168" in text
    assert ev.verdict_zensur({**z, "abstand_zyklen": -1.0})[0] == "warning"
    assert ev.verdict_zensur({**z, "abstand_fenster": 3.5})[0] == "warning"


def test_morgenwelle_stufen():
    sync = np.array([2.7, 0.85, 0.7])
    assert ev.verdict_morgenwelle(sync, 0.63)[0] == "success" and "4,3-Fache" in ev.verdict_morgenwelle(sync, 0.63)[1]
    assert ev.verdict_morgenwelle(np.array([1.0, 0.7]), 0.63)[0] == "info"
    kind, text = ev.verdict_morgenwelle(np.array([0.4, 0.4]), 0.68)
    assert kind == "warning" and "Keine Welle" in text and "0,59-Fache" in text
    assert ev.verdict_morgenwelle(np.array([0.0, 0.0]), 0.0)[0] == "info"


def _zelle(wirkung, u=0.2, rel=0.5):
    return {"W": 10.0, "r": 4.0, "durchsatz_fenster": (1.2, 0.0), "wait_fenster": (0.5, 0.0), "wait_sofort": (0.3, 0.0), "U": u, "U_rel": rel, "U_se": 0.01, "wirkung": wirkung, "n_seeds": 8}


def test_fenster_wirkung_und_keine_wirkung_und_null():
    kind, text = ev.verdict_fenster(_zelle(True))
    assert kind == "warning" and "+0,20" in text and "+50 %" in text and "4,0 σ" in text and "8 Seeds" in text
    kind, text = ev.verdict_fenster(_zelle(False, u=0.004, rel=0.01))
    assert kind == "info" and "Kein nachweisbarer Unterschied" in text and "+0,00" in text
    kind, text = ev.verdict_fenster({"W": 0.0})
    assert kind == "info" and "Sofortstart" in text
