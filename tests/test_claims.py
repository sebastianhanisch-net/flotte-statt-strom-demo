"""Jede Zahl der README: nachgerechnet oder gegen `precomputed.json` geprüft (DEMO-PLAYBOOK §11a).

Zwei Wege, ehrlich getrennt:
* **Neu gerechnet** (Seeds 14200 bis 14239, gleiche Funktionen wie die App): die Tabelle der Flottengrößen (alle 6 Zeilen), die Engset-Gegenprobe (3), die Zyklenauswertung, der Synchronstart (3), der Zyklenverlauf (3),
  die Bedienstreuung (3) und vier der 20 Zellen des Abfahrtsfensters (drei aus Raster A, eine aus Raster B). Abweichung höchstens 1e-6 relativ (Plattform: Summationsreihenfolge).
* **Nur gegen `precomputed.json`:** die übrigen 16 Zellen des Abfahrtsfensters. Für sie prüft der Test, dass die Urteile aus den gespeicherten Zahlen neu berechnet dieselben sind.
Zusätzlich: jede Tabellenzeile der README steht wörtlich so in `precomputed.json`, und jeder Satz mit Zahl wird aus denselben Daten neu gebildet."""

import json
import math
import sys
from pathlib import Path

import pytest

import fss_algorithm as A
import fss_messung as M

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import readme_tabellen as R  # noqa: E402

D = json.loads((ROOT / "precomputed.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ZEILEN = set(README.split("\n"))


def k(x, n=2, vz=False):
    """Eigene Formatierung des Tests (Dezimalkomma, kein „-0,00“), unabhängig von tools/readme_tabellen.py."""
    x = round(x, n)
    x = 0.0 if x == 0 else x
    return f"{x:{'+' if vz else ''}.{n}f}".replace(".", ",")


def nahe(a, b):
    """Rekursiver Vergleich von Zahlen, Listen und Wörterbüchern (relativ 1e-6)."""
    if isinstance(a, dict):
        assert set(a) == set(b), (set(a) ^ set(b))
        for key in a:
            nahe(a[key], b[key])
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            nahe(x, y)
    elif isinstance(a, bool) or isinstance(a, str):
        assert a == b
    else:
        assert a == pytest.approx(b, rel=1e-6, abs=1e-9)


# --------------------------------------------------------------------------------------------------------------------------------------------
# Messreihe: Aufbau, Neuberechnung
# --------------------------------------------------------------------------------------------------------------------------------------------

def test_messreihe_aufbau_stimmt_mit_den_konstanten_ueberein():
    m = D["meta"]
    assert m["seeds"] == [14200, 14239] and (M.SEEDS[0], M.SEEDS[-1], len(M.SEEDS)) == (14200, 14239, 40)
    assert m["abstimm_seeds"] == [14240, 14249] and m["zyklen"] == M.ZYKLEN and m["warm"] == M.WARM and (m["n_offen"], m["warm_offen"]) == (M.N_OFFEN, M.WARM_OFFEN)
    assert (m["c"], m["rho0"], m["kt"], m["ks"]) == (2, 0.9, 4, 2)
    assert M.WARM + 1 == 31 and M.ZYKLEN == 360 and M.SYNC_WARM + 1 == 61 and M.SYNC_ZYKLEN == 260  # Zahlen der Methodik-Absätze


@pytest.mark.parametrize("i", range(6))
def test_haupttabelle_neu_gerechnet(i):
    z = D["tabelle"][i]
    nahe(M.vergleich_offen(z["V"], 2, 0.9, 4, 2), z)


@pytest.mark.parametrize("i", range(3))
def test_gegenprobe_neu_gerechnet(i):
    nahe(M.engset_probe(D["gegenprobe"][i]["V"]), D["gegenprobe"][i])


def test_zensur_neu_gerechnet():
    nahe(M.zensur_probe(), D["zensur"])


@pytest.mark.parametrize("i", range(3))
def test_synchron_neu_gerechnet(i):
    nahe(M.synchron_probe(24, 2, 0.8, D["synchron"][i]["kt"], 2), D["synchron"][i])


@pytest.mark.parametrize("i", range(3))
def test_zyklenverlauf_neu_gerechnet(i):
    w = D["welle_verlauf"][i]
    m, se = M.zyklus_tabelle(24, 2, 0.8, w["kt"], 2, 40, M.SEEDS, True)
    nahe([[float(a), float(b)] for a, b in list(zip(m, se))[:8]], w["zyklus"])


@pytest.mark.parametrize("i", range(3))
def test_bedienstreuung_neu_gerechnet(i):
    b = D["bedienung"][i]
    nahe(M.flotte(24, 2, 0.8, 64, b["ks"], M.SEEDS, zyklen=M.SYNC_ZYKLEN, warm=M.SYNC_WARM)["wait"], b["dauer"])


def _fenster_neu(kt, W):
    return M.fenster_vergleich(24, 2, 0.9, kt, 2, W)


@pytest.mark.parametrize("kt,r", [(4, 4), (64, 2), (16, 8)])
def test_drei_fensterzellen_aus_raster_a_neu_gerechnet(kt, r):
    z = next(x for x in D["fenster_a"] if x["kt"] == kt and x["r"] == r)
    sigma = (24 / (0.9 * 2) - 1.0) / math.sqrt(kt)
    neu = _fenster_neu(kt, r * sigma)
    neu["r"] = r
    nahe(neu, z)


def test_eine_fensterzelle_aus_raster_b_neu_gerechnet():
    nahe(_fenster_neu(4, 16.0), next(x for x in D["fenster_b"] if x["W"] == 16))


def test_urteile_aus_den_gespeicherten_zahlen_neu_berechnet_sind_gleich_den_gespeicherten():
    assert M.urteile(D) == D["urteile"]


# --------------------------------------------------------------------------------------------------------------------------------------------
# README: jede Tabellenzeile steht wörtlich da
# --------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("block", sorted(R.BLOECKE))
def test_jede_tabellenzeile_der_readme_steht_so_in_precomputed(block):
    zeilen = R.BLOECKE[block](D)
    assert zeilen
    fehlt = [z for z in zeilen if z not in ZEILEN]
    assert not fehlt, fehlt


def test_tabellenzeilen_der_readme_haben_eine_unabhaengige_formatierung_fuer_stichproben():
    t6, t192 = D["tabelle"][0], D["tabelle"][-1]
    assert f"| 6 | {k(t6['durchsatz'][0], 3)} | {k(t6['auslastung'])} | {k(t6['wait_flotte'][0])} ± {k(t6['wait_flotte'][1])} |" in README
    assert f"| 192 | {k(t192['durchsatz'][0], 3)} |" in README


# --------------------------------------------------------------------------------------------------------------------------------------------
# README: Sätze mit Zahlen
# --------------------------------------------------------------------------------------------------------------------------------------------

def test_hauptbefund_saetze_und_baender():
    t = D["tabelle"]
    q = [r["verhaeltnis"][0] for r in t]
    assert q[0] > 1 and all(x > 1 for x in q) and all(b < a for a, b in zip(q, q[1:]))     # „bleibt über 1“, „fällt“
    assert 3.3 < q[0] < 4.3 and 1.1 < q[-1] < 1.5                                            # Band, falls neu gemessen wird
    assert f"Das Verhältnis fällt von {k(q[0])} bei V = 6 auf {k(q[-1])} bei V = 192 und bleibt über 1" in README
    nominal = 0.9 * 2
    d = [r["durchsatz"][0] for r in t]
    assert all(x < nominal for x in d) and all(b > a for a, b in zip(d, d[1:])) and k(nominal, 3) == "1,800"
    assert f"von {k(d[0], 3)} bei V = 6 bis {k(d[-1], 3)} bei V = 192" in README and "unter dem nominalen (1,800)" in README
    assert t[0]["V"] == 6 and t[-1]["V"] == 192 and [r["V"] for r in t] == [6, 12, 24, 48, 96, 192]


def test_engset_und_zensur_saetze():
    g = D["gegenprobe"]
    schlimmste = max(max(r["abstand_wait"], r["abstand_durchsatz"]) for r in g)
    assert schlimmste <= 3
    assert f"Der größte Abstand beträgt {k(schlimmste, 1)} Standardfehler (Schwelle vorab: 3)" in README
    z = D["zensur"]
    assert z["abstand_zyklen"] <= -3 and abs(z["abstand_fenster"]) <= 3
    assert f"Abstand zur exakten Wartezeit {k(z['exakt'], 3)} (Standardfehler)" in README
    assert z["exakt"] == pytest.approx(A.engset(24, A.tour_mittel_aus_last(24, 2, 0.9), 2)[0])


def test_nominale_last_offen_ist_stabil_und_wartet_laenger_als_beim_erreichten_durchsatz():
    """README und App: Bei gleicher nominaler Last (1,8 = 0,9 · 2 < c) ist das offene Modell stabil, die Wartezeit aber länger als beim erreichten Durchsatz (Tabelle, V = 24)."""
    nominal = 0.9 * 2
    assert nominal < 2
    w = M.offen(nominal, 2, 2)
    erreicht = D["tabelle"][2]
    assert erreicht["V"] == 24 and w[0] > erreicht["wait_offen"][0]
    assert f"{k(w[0])} ± {k(w[1])} statt {k(erreicht['wait_offen'][0])} ± {k(erreicht['wait_offen'][1])} bei V = 24" in README
    assert f"3,22 statt {k(erreicht['wait_offen'][0])} Bedienzeiten" in (ROOT / "app.py").read_text(encoding="utf-8") and k(w[0]) == "3,22"


def test_synchronprobe_simuliert_genug_zyklen_gegen_rechtszensierung():
    """Bei nur 3 simulierten Zyklen fehlen die späten Ankünfte der schnellen Fahrzeuge: Zyklus 2 bei Erlang-2 fiele zu klein aus. Ab SYNC_PROBE_ZYKLEN ändert sich nichts mehr."""
    assert M.SYNC_PROBE_ZYKLEN == 12 and "aus 12 simulierten Zyklen gelesen" in README       # Zahl in der Methodik der README
    assert "0,40 statt 0,56" in README and k(D["synchron"][0]["z2"][0]) == "0,56"
    tm = A.tour_mittel_aus_last(24, 2, 0.8)
    seeds = M.SEEDS[:12]

    def z2(zyklen):
        return M.mittel_se(float(A.simuliere(A.ziehe_flotte(24, tm, 2, 2, zyklen, s, True), 2).wait[:, 1].mean()) for s in seeds)[0]
    assert z2(3) < z2(M.SYNC_PROBE_ZYKLEN) - 0.02            # zu wenige Zyklen: zu tief (Rechtszensierung)
    assert z2(M.SYNC_PROBE_ZYKLEN) == pytest.approx(z2(40), rel=1e-12)


def test_morgenwelle_saetze():
    s = {x["kt"]: x for x in D["synchron"]}
    v = {x["kt"]: [m for m, _ in x["zyklus"]] for x in D["welle_verlauf"]}
    assert s[64]["r1"] >= 3 and s[64]["r2"] > 1.25 and s[2]["r1"] < 1 and s[2]["r2"] < 1                      # Welle bei fast fester Tour; keine bei Erlang-2
    spaet = v[64][2:]
    assert f"das {k(s[64]['r1'])}-Fache des Dauerwerts, im zweiten noch das {k(s[64]['r2'])}-Fache; ab dem dritten Zyklus liegen die Werte\nbei {k(min(spaet))} bis {k(max(spaet))} (Dauerwert {k(s[64]['dauer'][0])})" in README
    assert abs(max(spaet) / s[64]["dauer"][0] - 1) < 0.15 and abs(min(spaet) / s[64]["dauer"][0] - 1) < 0.20   # „im Bereich des Dauerwerts“ nur mit dieser Breite
    assert f"(das {k(s[2]['r1'])}- und das {k(s[2]['r2'])}-Fache)" in README
    assert s[64]["z2"][0] - s[64]["dauer"][0] > 2 * s[64]["z2"][1]                                            # Zyklus 2 liegt wirklich über dem Dauerwert (mehr als 2 Standardfehler)


def test_bedienstreuung_saetze():
    b = [x["dauer"][0] for x in D["bedienung"]]
    erster, zweiter = 100 * (1 - b[1] / b[0]), 100 * (1 - b[2] / b[1])
    assert erster >= 15 and zweiter < 15                                    # H3e widerlegt: nur der erste Schritt erreicht 15 %
    assert f"um {k(erster, 0)} %, von Erlang-16 auf Erlang-64 nur um {k(zweiter, 0)} %" in README


def test_fenster_saetze():
    a, b = D["fenster_a"], D["fenster_b"]
    assert len(a) == 15 and len(b) == 5
    klein = [z for z in a if z["r"] <= 2]
    assert len(klein) == 9 and not any(z["wirkung"] for z in klein)
    assert f"bei r ≤ 2 in allen 9 Fällen höchstens\n{k(max(abs(z['U_rel']) for z in klein) * 100, 0)} %" in README
    kleinb = [z for z in b if z["W"] <= 8]
    assert not any(z["wirkung"] for z in kleinb) and b[-1]["wirkung"]
    assert f"bei Erlang-4 mit W = 1, 2, 4, 8 höchstens {k(max(abs(z['U_rel']) for z in kleinb) * 100, 0)} %" in README
    assert f"(von {k(b[0]['durchsatz_fenster'][0], 3)} bei W = 1 auf {k(b[-1]['durchsatz_fenster'][0], 3)} bei W = 16)" in README
    r4 = [z for z in a if z["r"] == 4]
    r8 = [z for z in a if z["r"] == 8]
    assert len(r4) == 3 and all(z["wirkung"] for z in r4) and len(r8) == 3 and all(z["wirkung"] for z in r8)
    assert f"+{k(min(z['U_rel'] for z in r4) * 100, 0)} % bis +{k(max(z['U_rel'] for z in r4) * 100, 0)} %" in README
    assert f"+{k(min(z['U_rel'] for z in r8) * 100, 0)} % bis +{k(max(z['U_rel'] for z in r8) * 100, 0)} %" in README
    assert f"schon da (+{k(b[-1]['U_rel'] * 100, 0)} %)" in README and abs(16 / b[-1]["sigma"] - 2.6) < 0.05   # W = 16 ist r = 2,6
    sig = {z["kt"]: z["sigma"] for z in a}
    assert f"(Erlang-4: {k(sig[4])}; Erlang-16: {k(sig[16])}; Erlang-64: {k(sig[64])} Bedienzeiten)" in README
    assert f"Tour Mittel {k(24 / 1.8 - 1)}," in README


def test_urteilszaehlung_in_der_readme():
    u = D["urteile"]
    n, ja = len(u), sum(1 for x in u if x["bestaetigt"])
    namen = ", ".join(x["name"] for x in u if not x["bestaetigt"])
    assert (n, ja) == (14, 11) and namen == "H3d, H3e, H4e-b"
    assert f"{n} Hypothesen, davon {ja} bestätigt und {n - ja} widerlegt ({namen})" in README
    assert {x["name"]: x["bestaetigt"] for x in u}["H4e-e"] is True            # „σ trägt als Skala“ in diesem Raster


def test_readme_nennt_die_pflichtaussagen_und_nachbarn():
    for text in ("Alle Anlagenwerte sind angenommen", "noch nicht deployt", "https://sebastianhanisch-flotte-statt-strom-demo.streamlit.app/",
                 "bunching-demo", "kai-entkopplung-demo", "pull-push-demo", "jackson-network-demo", "Rechtszensierung", "H4e-b widerlegt"):
        assert text in README, text
    assert "TODO" not in README
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    for text in ("Alle Anlagenwerte sind angenommen", "bunching-demo", "kai-entkopplung-demo", "pull-push-demo", "jackson-network-demo"):
        assert text in app, text


def test_readme_links_auf_nachbarn_stehen_so_auch_in_der_app():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    import re
    for url in re.findall(r"https://github\.com/[\w.-]+/[\w.-]+-demo", README):
        assert url in app, url
