"""Szene der Draufsicht (`fss_szene.py`): Format, Determinismus, ein kurzer Lauf liefert dieselbe Szene wie ein langer, die Zähler der Szene stimmen mit den Zählern des Laufs
überein (unabhängig am Rohprotokoll gezählt, mit denselben Rundungen), jedes Fahrzeug steht zu jedem Tick an genau einem Ort, und die Szene benutzt nur Rechenarten, die auf
jeder Plattform dasselbe liefern."""

import ast
import json
from pathlib import Path

import numpy as np
import pytest

import fss_algorithm as A
import fss_messung as M
import fss_szene as Z

ROOT = Path(__file__).resolve().parent.parent
FAELLE = [
    dict(v=24, c=2, rho0=0.9, kt=4, ks=2, seed=14200),
    dict(v=6, c=1, rho0=0.5, kt=1, ks=1, seed=14201),
    dict(v=12, c=3, rho0=0.95, kt=16, ks=4, seed=14202),
    dict(v=48, c=2, rho0=0.8, kt=64, ks=2, seed=14203),
]


def _tm(f):
    return A.tour_mittel_aus_last(f["v"], f["c"], f["rho0"])


def _felder(art, f, **kw):
    return Z.felder_live(art, f["v"], f["c"], _tm(f), f["kt"], f["ks"], f["seed"], **kw)


def _roh_flotte(f, synchron, fenster, tour_mittel=None, zyklen=120):
    """Unabhängige Rohzeiten: nur numpy-Felder und `tick`, nichts aus der Szene. Gibt je Besuch (fz, k, bereit, ab, an, st, en) in Ticks."""
    tm = _tm(f) if tour_mittel is None else tour_mittel
    zug = A.ziehe_flotte(f["v"], tm, f["kt"], f["ks"], zyklen, f["seed"], synchron)
    lauf = A.simuliere(zug, f["c"], fenster)
    aus = []
    for v in range(f["v"]):
        for k in range(zyklen):
            bereit = zug.start[v] if k == 0 else lauf.ende[v, k - 1]
            aus.append((v, k, Z.tick(bereit), Z.tick(lauf.abfahrt[v, k]), Z.tick(lauf.ank[v, k]), Z.tick(lauf.ank[v, k] + lauf.wait[v, k]), Z.tick(lauf.ende[v, k])))
    return aus, lauf


def _zaehle(besuche, von, dauer):
    """Zähler und Verläufe aus den Rohbesuchen (ohne die Szene): Phasen Tor [bereit, ab) (beim ersten Besuch ab Beginn), Tour [ab, an), Schlange [an, st), Bedienung [st, en)."""
    bis = von + dauer
    an = np.array([b[4] for b in besuche]); st = np.array([b[5] for b in besuche]); en = np.array([b[6] for b in besuche])
    ab = np.array([b[3] for b in besuche]); bereit = np.array([b[2] for b in besuche]); k = np.array([b[1] for b in besuche])
    z = {
        "angekommen": int(((an >= von) & (an < bis)).sum()), "gestartet": int(((st >= von) & (st < bis)).sum()), "abgefertigt": int(((en >= von) & (en < bis)).sum()),
        "abgefahren": int(((ab >= von) & (ab < bis)).sum()), "warte_ticks": int((st - an)[(st >= von) & (st < bis)].sum()), "tor_ticks": int((ab - bereit)[(ab >= von) & (ab < bis)].sum()),
    }
    ticks = range(von - 1, bis)
    aktiv = lambda t: ((bereit <= t) | (k == 0)) & (en > t)
    schlange = [int((aktiv(t) & (an <= t) & (st > t)).sum()) for t in ticks]
    belegt = [int((aktiv(t) & (st <= t)).sum()) for t in ticks]
    tour = [int((aktiv(t) & (ab <= t) & (an > t)).sum()) for t in ticks]
    tor = [int((aktiv(t) & (ab > t)).sum()) for t in ticks]
    return z, schlange, belegt, tour, tor


# ---------------------------------------------------------------- Zähler gegen unabhängige Zählung
@pytest.mark.parametrize("f", FAELLE, ids=[str(f["seed"]) for f in FAELLE])
def test_zaehler_der_flottenszene_gleich_der_rohzaehlung(f):
    sz = _felder("dauer", f, rate=0.5 * f["rho0"] * f["c"])[0][1]
    besuche, _ = _roh_flotte(f, False, 0.0)
    z, s, b, t, tor = _zaehle(besuche, sz["von"], sz["bis"] - sz["von"])
    assert {k: sz["summe"][k] for k in z} == z
    assert sz["schlange"] == s and sz["belegt"] == b and sz["unterwegs"] == t and sz["tor"] == tor
    assert sz["summe"]["schlange_max"] == max(s[1:])
    assert sz["ende"] == {"schlange": s[-1], "belegt": b[-1], "tor": tor[-1], "unterwegs": t[-1]}
    assert max(b) <= f["c"]


@pytest.mark.parametrize("synchron", [True, False])
def test_zaehler_der_morgenwelle_gleich_der_rohzaehlung(synchron):
    f = FAELLE[0]
    sz = _felder("welle", f)[0 if synchron else 1][1]
    besuche, _ = _roh_flotte(f, synchron, 0.0)
    z, s, b, t, tor = _zaehle(besuche, sz["von"], sz["bis"] - sz["von"])
    assert sz["von"] == 1 and {k: sz["summe"][k] for k in z} == z
    assert sz["schlange"] == s and sz["belegt"] == b and sz["unterwegs"] == t and sz["tor"] == tor


def test_zaehler_der_fensterszene_gleich_der_rohzaehlung():
    f = FAELLE[0]
    tm = _tm(f)
    for nr, (fenster, tour) in enumerate([(0.5 * tm, tm), (0.0, 15.4)]):
        sz = _felder("fenster", f, w_tour=0.5, tour_sofort=15.4)[nr][1]
        besuche, _ = _roh_flotte(f, True, fenster, tour_mittel=tour)
        z, s, b, t, tor = _zaehle(besuche, sz["von"], sz["bis"] - sz["von"])
        assert {k: sz["summe"][k] for k in z} == z
        assert sz["schlange"] == s and sz["belegt"] == b and sz["unterwegs"] == t and sz["tor"] == tor
    mit = _felder("fenster", f, w_tour=0.5, tour_sofort=15.4)[0][1]
    assert mit["summe"]["abgefahren"] > 0 and mit["summe"]["tor_ticks"] > 0 and max(mit["tor"]) > 0      # das Tor wird gebraucht
    ohne = _felder("fenster", f, w_tour=0.5, tour_sofort=15.4)[1][1]
    assert ohne["summe"]["tor_ticks"] == 0 and max(ohne["tor"]) == 0                                        # ohne Fenster nie


def test_zaehler_der_offenen_szene_gleich_der_rohzaehlung():
    f = FAELLE[0]
    rate = 1.68
    sz = _felder("dauer", f, rate=rate)[1][1]
    a, w = A.offen_lauf(rate, 3000, f["c"], f["ks"], f["seed"])
    s = A.erlang(f["seed"], A.Z_BEDIEN, 3000, 1.0, f["ks"])
    von, bis = sz["von"], sz["bis"]
    an = np.array([Z.tick(x) for x in a]); st = np.array([Z.tick(x) for x in a + w]); en = np.array([Z.tick(x) for x in a + w + s])
    assert von == Z.tick(a[M.WARM_OFFEN])
    assert sz["summe"]["angekommen"] == int(((an >= von) & (an < bis)).sum())
    assert sz["summe"]["gestartet"] == int(((st >= von) & (st < bis)).sum()) and sz["summe"]["abgefertigt"] == int(((en >= von) & (en < bis)).sum())
    assert sz["schlange"] == [int(((an <= t) & (st > t)).sum()) for t in range(von - 1, bis)]
    assert sz["belegt"] == [int(((st <= t) & (en > t)).sum()) for t in range(von - 1, bis)]
    assert set(sz["tor"]) == {0} and set(sz["unterwegs"]) == {0} and sz["summe"]["abgefahren"] == 0 and sz["kopf"]["rate_milli"] == 1680


# ---------------------------------------------------------------- Erhaltung und Reihenfolge
@pytest.mark.parametrize("art", ["dauer", "welle", "fenster"])
@pytest.mark.parametrize("f", FAELLE[:3], ids=[str(f["seed"]) for f in FAELLE[:3]])
def test_jedes_fahrzeug_steht_zu_jedem_tick_an_genau_einem_ort(f, art):
    kw = {"dauer": dict(rate=0.5 * f["rho0"] * f["c"]), "welle": {}, "fenster": dict(w_tour=1.0, tour_sofort=20.0)}[art]
    for titel, sz in _felder(art, f, **kw):
        if sz["kopf"]["art"] == "offen":
            continue
        for j in range(sz["bis"] - sz["von"] + 1):
            assert sz["schlange"][j] + sz["belegt"][j] + sz["tor"][j] + sz["unterwegs"][j] == f["v"], (titel, j)


def test_phasen_jedes_besuchs_sind_geordnet_und_die_nummern_eindeutig():
    f = FAELLE[0]
    for art, kw in [("dauer", dict(rate=1.68)), ("welle", {}), ("fenster", dict(w_tour=1.5, tour_sofort=18.0))]:
        for titel, sz in _felder(art, f, **kw):
            nummern = [b["nr"] for b in sz["fahrzeuge"]]
            assert nummern == sorted(nummern) and len(set(nummern)) == len(nummern)
            for b in sz["fahrzeuge"]:
                assert set(b) == {"nr", "fz", "bereit", "ab", "an", "st", "en", "bed", "k"}
                if sz["kopf"]["art"] == "offen":
                    assert b["fz"] is None and b["bereit"] is None and b["ab"] is None and b["k"] is None and b["an"] < sz["bis"]
                    continue
                assert 0 <= b["fz"] < f["v"] and b["bereit"] < sz["bis"] and (b["en"] is None or b["en"] >= sz["von"])
                kette = [b[x] for x in ("bereit", "ab", "an", "st", "en") if b[x] is not None]
                assert kette == sorted(kette), (titel, b)
                if b["ab"] is None:
                    assert b["an"] is None and b["st"] is None and b["en"] is None     # ab `bis` steht nichts in der Szene
                if b["st"] is not None:
                    assert b["an"] < sz["bis"] and 0 <= b["bed"] < f["c"] and b["st"] < sz["bis"]
                if b["en"] is not None:
                    assert b["en"] >= sz["von"] and b["en"] < sz["bis"]


def test_nur_die_ankunft_der_laufenden_tour_darf_nach_dem_ausschnitt_liegen():
    f = FAELLE[0]
    sz = _felder("dauer", f, rate=1.68)[0][1]
    spaeter = [b for b in sz["fahrzeuge"] if b["an"] is not None and b["an"] >= sz["bis"]]
    assert spaeter and all(b["ab"] is not None and b["ab"] < sz["bis"] and b["st"] is None and b["en"] is None for b in spaeter)
    assert all(b["ab"] is None or b["an"] is not None for b in sz["fahrzeuge"])


def test_bediener_nie_doppelt_belegt():
    for f in FAELLE:
        for titel, sz in _felder("dauer", f, rate=0.5 * f["rho0"] * f["c"]):
            je_bed = {}
            for b in sz["fahrzeuge"]:
                if b["st"] is not None:
                    je_bed.setdefault(b["bed"], []).append((b["st"], b["en"] if b["en"] is not None else 10 ** 9))
            for liste in je_bed.values():
                liste.sort()
                for (s1, e1), (s2, e2) in zip(liste, liste[1:]):
                    assert e1 <= s2, (titel, e1, s2)


# ---------------------------------------------------------------- Kurzer und langer Lauf, Determinismus
@pytest.mark.parametrize("f", FAELLE[:3], ids=[str(f["seed"]) for f in FAELLE[:3]])
def test_kurzer_lauf_liefert_dieselbe_szene_wie_ein_langer_flotte(f):
    tm = _tm(f)
    kopf = {"kt": f["kt"], "ks": f["ks"], "seed": f["seed"], "tour_ticks": Z.tick(tm), "szene": "dauer", "fenster_ticks": 0, "tor": False, "start": "verteilt"}
    kurz = Z.flotte_live(f["v"], f["c"], tm, f["kt"], f["ks"], f["seed"], False, 0.0, Z.SZENE_DAUER, None, kopf)                 # rechnet nur so weit wie nötig
    lang = Z.flotte_live(f["v"], f["c"], tm, f["kt"], f["ks"], f["seed"], False, 0.0, Z.SZENE_DAUER, None, kopf, zyklen=M.ZYKLEN)  # voller Lauf der Messung
    sehr_lang = Z.flotte_live(f["v"], f["c"], tm, f["kt"], f["ks"], f["seed"], False, 0.0, Z.SZENE_DAUER, None, kopf, zyklen=700)
    assert Z.szene_text(kurz) == Z.szene_text(lang) == Z.szene_text(sehr_lang)
    assert Z.szene_hash(kurz) == Z.szene_hash(lang)


@pytest.mark.parametrize("synchron,fenster", [(True, 0.0), (False, 0.0), (True, 7.0)])
def test_kurzer_lauf_liefert_dieselbe_szene_wie_ein_langer_start_und_fenster(synchron, fenster):
    f = FAELLE[0]
    tm = _tm(f)
    von = 1 if fenster == 0.0 else None
    kurz = Z.flotte_live(f["v"], f["c"], tm, f["kt"], f["ks"], f["seed"], synchron, fenster, 400, von)
    lang = Z.flotte_live(f["v"], f["c"], tm, f["kt"], f["ks"], f["seed"], synchron, fenster, 400, von, zyklen=250)
    assert Z.szene_text(kurz) == Z.szene_text(lang)


def test_kurzer_lauf_liefert_dieselbe_szene_wie_ein_langer_offen():
    f = FAELLE[0]
    kurz = Z.offen_live(1.68, f["c"], f["ks"], f["seed"], Z.SZENE_DAUER, n=1500)
    lang = Z.offen_live(1.68, f["c"], f["ks"], f["seed"], Z.SZENE_DAUER)
    sehr_lang = Z.offen_live(1.68, f["c"], f["ks"], f["seed"], Z.SZENE_DAUER, n=20000)
    assert Z.szene_text(kurz) == Z.szene_text(lang) == Z.szene_text(sehr_lang)


def test_zu_kurzer_lauf_wird_abgelehnt():
    f = FAELLE[0]
    with pytest.raises(ValueError):
        Z.flotte_live(f["v"], f["c"], _tm(f), f["kt"], f["ks"], f["seed"], False, 0.0, 400, None, zyklen=M.WARM + 2)
    with pytest.raises(ValueError):
        Z.offen_live(1.68, f["c"], f["ks"], f["seed"], 400, n=M.WARM_OFFEN + 5)


def test_deterministisch_und_vom_seed_abhaengig():
    f = FAELLE[0]
    a1, a2 = _felder("dauer", f, rate=1.68), _felder("dauer", f, rate=1.68)
    assert [Z.szene_text(s) for _, s in a1] == [Z.szene_text(s) for _, s in a2]
    b = _felder("dauer", dict(f, seed=14201), rate=1.68)
    assert Z.szene_hash(a1[0][1]) != Z.szene_hash(b[0][1]) and Z.szene_hash(a1[1][1]) != Z.szene_hash(b[1][1])
    assert json.loads(Z.szene_text(a1[0][1])) == a1[0][1]                           # reine JSON-Typen, verlustfrei


def test_gleiche_touren_und_bedienzeiten_in_beiden_feldern_der_welle():
    """Beide Felder der Morgenwelle ziehen dieselben Touren und Bedienzeiten (gleicher Seed); nur der Start unterscheidet sich."""
    f = FAELLE[0]
    zug_s = A.ziehe_flotte(f["v"], _tm(f), f["kt"], f["ks"], 60, f["seed"], True)
    zug_v = A.ziehe_flotte(f["v"], _tm(f), f["kt"], f["ks"], 60, f["seed"], False)
    assert np.array_equal(zug_s.tour, zug_v.tour) and np.array_equal(zug_s.bed, zug_v.bed) and not np.array_equal(zug_s.start, zug_v.start)
    sync, verteilt = (s for _, s in _felder("welle", f))
    assert sync["kopf"]["start"] == "zugleich" and verteilt["kopf"]["start"] == "verteilt" and sync["kopf"]["tor"] is False and verteilt["kopf"]["tor"] is True
    assert sync["von"] == verteilt["von"] == 1 and sync["bis"] == verteilt["bis"]


# ---------------------------------------------------------------- Format und Handbeispiele
def test_format_und_felder():
    f = FAELLE[0]
    fl, of = (s for _, s in _felder("dauer", f, rate=1.68))
    for sz in (fl, of):
        assert set(sz) == {"format", "kopf", "von", "bis", "fahrzeuge", "schlange", "belegt", "tor", "unterwegs", "summe", "ende"}
        assert sz["format"] == Z.FORMAT == 1 and sz["bis"] - sz["von"] == Z.SZENE_DAUER == 400
        assert all(len(sz[k]) == Z.SZENE_DAUER + 1 for k in ("schlange", "belegt", "tor", "unterwegs"))
        assert set(sz["summe"]) == {"angekommen", "gestartet", "abgefertigt", "abgefahren", "warte_ticks", "tor_ticks", "schlange_max"}
        assert sz["kopf"]["c"] == 2 and sz["kopf"]["ticks_je_zeit"] == Z.TICKS_JE_ZEIT == 10 and sz["kopf"]["seed"] == 14200
    assert fl["kopf"]["art"] == "flotte" and fl["kopf"]["v"] == 24 and fl["kopf"]["tor"] is False and fl["kopf"]["fenster_ticks"] == 0
    assert of["kopf"]["art"] == "offen" and of["kopf"]["v"] is None
    assert fl["von"] == Z.tick(float(A.simuliere(A.ziehe_flotte(24, _tm(f), 4, 2, 60, 14200, False), 2).ank[:, M.WARM].max()))


def test_titel_und_arten():
    f = FAELLE[0]
    assert tuple(t for t, _ in _felder("dauer", f, rate=1.0)) == Z.TITEL["dauer"]
    assert tuple(t for t, _ in _felder("welle", f)) == Z.TITEL["welle"]
    assert tuple(t for t, _ in _felder("fenster", f, w_tour=0.5, tour_sofort=15.0)) == Z.TITEL["fenster"]
    with pytest.raises(ValueError):
        _felder("unbekannt", f)
    with pytest.raises(ValueError):
        _felder("dauer", f)                                             # ohne Rate
    with pytest.raises(ValueError):
        _felder("fenster", f, w_tour=0.0, tour_sofort=15.0)
    with pytest.raises(ValueError):
        _felder("fenster", f, w_tour=0.5)


def test_ausschnittslaengen():
    assert Z.dauer_welle(12.33) == 10 * (2 * 13 + 10) == 360
    assert Z.dauer_welle(500.0) == Z.DAUER_MAX
    assert Z.dauer_fenster(6.0) == Z.SZENE_DAUER and Z.dauer_fenster(30.0) == 900 and Z.dauer_fenster(1000.0) == Z.DAUER_MAX
    f = FAELLE[0]
    assert [s["bis"] - s["von"] for _, s in _felder("welle", f)] == [360, 360]
    assert [s["bis"] - s["von"] for _, s in _felder("fenster", f, w_tour=1.0, tour_sofort=20.0)] == [Z.dauer_fenster(_tm(f))] * 2


def test_handbeispiel_zwei_fahrzeuge_ein_bediener():
    """V = 2, c = 1, Tour 3,0, Bedienzeit 1,0, Start bei 0: beide kommen bei 3,0 an. Fahrzeug 0 wird von 3,0 bis 4,0 bedient, Fahrzeug 1 wartet bis 4,0 und wird bis 5,0 bedient.
    Nächste Ankünfte: 7,0 (Fz 0) und 8,0 (Fz 1)."""
    zug = A.Zug(np.full((2, 3), 3.0), np.ones((2, 3)), np.zeros(2))
    lauf = A.simuliere(zug, 1)
    sz = Z.szene_flotte(1, lauf, zug.start, von=1, dauer=70)       # Ausschnitt Tick 1 bis 70
    k0 = [b for b in sz["fahrzeuge"] if b["k"] == 0]
    assert [(b["fz"], b["bereit"], b["ab"], b["an"], b["st"], b["en"], b["bed"]) for b in k0] == [(0, 0, 0, 30, 30, 40, 0), (1, 0, 0, 30, 40, 50, 0)]
    k1 = [b for b in sz["fahrzeuge"] if b["k"] == 1]
    assert [(b["fz"], b["bereit"], b["ab"], b["an"], b["st"], b["en"]) for b in k1] == [(0, 40, 40, 70, 70, None), (1, 50, 50, 80, None, None)]    # 80 > bis: nur die laufende Tour zeigt ihre Ankunft
    j = lambda t: t - (sz["von"] - 1)
    assert sz["unterwegs"][j(0)] == 2 and sz["unterwegs"][j(29)] == 2 and sz["unterwegs"][j(30)] == 0
    assert sz["schlange"][j(30)] == 1 and sz["schlange"][j(39)] == 1 and sz["schlange"][j(40)] == 0
    assert sz["belegt"][j(30)] == 1 and sz["belegt"][j(49)] == 1 and sz["belegt"][j(50)] == 0
    assert sz["unterwegs"][j(40)] == 1 and sz["unterwegs"][j(50)] == 2 and sz["tor"] == [0] * 71
    assert sz["summe"]["gestartet"] == 3 and sz["summe"]["abgefertigt"] == 2 and sz["summe"]["warte_ticks"] == 10


def test_handbeispiel_fenster_vier():
    """V = 2, c = 1, Tour 3,0, Bedienzeit 1,0, Fenster W = 4,0: Start bei 0 wartet bis 0 (Vielfaches), Ankünfte bei 3,0. Fz 0 fertig bei 4,0 und fährt sofort (4 ist ein Vielfaches),
    Fz 1 ist bei 5,0 fertig und steht am Tor bis 8,0."""
    zug = A.Zug(np.full((2, 3), 3.0), np.ones((2, 3)), np.zeros(2))
    lauf = A.simuliere(zug, 1, 4.0)
    sz = Z.szene_flotte(1, lauf, zug.start, von=1, dauer=100)
    k1 = {b["fz"]: b for b in sz["fahrzeuge"] if b["k"] == 1}
    assert (k1[0]["bereit"], k1[0]["ab"], k1[0]["an"]) == (40, 40, 70)
    assert (k1[1]["bereit"], k1[1]["ab"], k1[1]["an"]) == (50, 80, 110)
    j = lambda t: t - (sz["von"] - 1)
    assert sz["tor"][j(49)] == 0 and sz["tor"][j(50)] == 1 and sz["tor"][j(79)] == 1 and sz["tor"][j(80)] == 0
    assert sz["summe"]["tor_ticks"] == 30 and sz["summe"]["abgefahren"] == 3        # Abfahrten bei 4,0 (Fz 0), 8,0 (Fz 1) und 8,0 (Fz 0, zweiter Zyklus)


def test_widerspruechliches_protokoll_wird_abgelehnt():
    """Drei Besuche zugleich in Bedienung bei c = 2 gehen nicht; die Szene wirft statt etwas Falsches zu zeigen."""
    a = np.array([1.0, 1.0, 1.0])
    w = np.zeros(3)
    s = np.array([2.0, 2.0, 2.0])
    with pytest.raises(ValueError):
        Z.szene_offen(2, a, w, s, von=5, dauer=50)
    ok = Z.szene_offen(3, a, w, s, von=5, dauer=50)
    assert ok["belegt"][10 - 4] == 3 and ok["summe"]["abgefertigt"] == 3          # Tick 10: alle drei in Bedienung


def test_handbeispiel_offen_ein_bediener():
    """c = 1, Ankünfte 1,0 / 1,0 / 2,0 mit Bedienzeit je 1,0: Starts 1,0 / 2,0 / 3,0, Enden 2,0 / 3,0 / 4,0; Wartezeiten 0 / 1 / 1."""
    a = np.array([1.0, 1.0, 2.0])
    s = np.array([1.0, 1.0, 1.0])
    w = A.knoten(a, s, 1)
    sz = Z.szene_offen(1, a, w, s, von=0, dauer=60)
    assert [(b["an"], b["st"], b["en"], b["bed"]) for b in sz["fahrzeuge"]] == [(10, 10, 20, 0), (10, 20, 30, 0), (20, 30, 40, 0)]
    assert sz["summe"]["angekommen"] == 3 and sz["summe"]["warte_ticks"] == 20 and sz["summe"]["schlange_max"] == 1
    assert sz["schlange"][10 + 1] == 1 and sz["schlange"][9 + 1] == 0 and sz["schlange"][20 + 1] == 1 and sz["schlange"][30 + 1] == 0


def test_tick_rundet_halbes_nach_oben_und_ist_monoton():
    assert Z.tick(0.0) == 0 and Z.tick(0.04) == 0 and Z.tick(0.05) == 1 and Z.tick(0.149) == 1 and Z.tick(2.5) == 25 and Z.tick(1e-9) == 0
    xs = np.sort(np.random.default_rng(1).uniform(0, 100, 500))
    t = [Z.tick(x) for x in xs]
    assert t == sorted(t)


def test_szene_benutzt_nur_ganzzahl_und_rundungsrechnung():
    """Kein `**`, kein pow, exp, log, sqrt, sin, cos in fss_szene.py; einzige Funktion aus `math` ist floor (dieselbe Szene auf jeder Plattform). Gleitkommazahlen im Quelltext
    sind nur die Rundung 0,5 in `tick` und `offen_live` sowie die Werte 0,0 und 1,0 (Standard „kein Fenster“, Mittel der Bedienzeit)."""
    baum = ast.parse((ROOT / "fss_szene.py").read_text(encoding="utf-8"))
    for knoten in ast.walk(baum):
        assert not (isinstance(knoten, ast.BinOp) and isinstance(knoten.op, ast.Pow))
        if isinstance(knoten, ast.Call):
            f = knoten.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            assert name not in {"pow", "exp", "log", "log2", "log10", "sqrt", "sin", "cos", "tan", "random", "ceil"}, name
        if isinstance(knoten, ast.Attribute) and isinstance(knoten.value, ast.Name) and knoten.value.id == "math":
            assert knoten.attr == "floor", knoten.attr
        if isinstance(knoten, ast.Constant) and isinstance(knoten.value, float):
            assert knoten.value in (0.0, 0.5, 1.0), knoten.value


def test_kern_bleibt_unveraendert_die_szene_liest_nur():
    """Kein Modul des Kerns importiert die Szene."""
    for name in ("fss_algorithm.py", "fss_messung.py", "fss_evaluation.py", "fss_zufall.py", "fss_constants.py"):
        assert "fss_szene" not in (ROOT / name).read_text(encoding="utf-8"), name


def test_referenzszenen_haben_festen_hash():
    f = FAELLE[0]
    assert Z.szene_hash(_felder("dauer", f, rate=1.68)[0][1]) == HASH_FLOTTE
    assert Z.szene_hash(_felder("dauer", f, rate=1.68)[1][1]) == HASH_OFFEN
    assert Z.szene_hash(_felder("fenster", f, w_tour=0.5, tour_sofort=15.4)[0][1]) == HASH_FENSTER


HASH_FLOTTE = "5a054da142cf44b9b25cd1813a230d23e1d2d212c01b6350d96f445c47855ec3"
HASH_OFFEN = "c5c3142e0cb15cd5b9f18626be3ea0f696236058032012716f16ce2964c6dd16"
HASH_FENSTER = "52696a3a1f9a4dc5aadf84d2d5e3caf5e65f36a2299c42fea54b3dda23e94717"
