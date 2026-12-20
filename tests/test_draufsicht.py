"""Draufsicht (`fss_draufsicht.html`, gebaut mit `fss_szene.seite`): die Seite ist selbstgenügend (keine Bibliothek, keine Adresse), die Szene lässt sich ohne Fehler im Datenblock
einbetten, das Skript wird mit Node gegen eine unabhängige Zählung aus den Rohfeldern der Szene und gegen ein nachgebautes document/window geprüft (überspringt sich ohne Node),
und die App bettet die Draufsichten (Flotte gegen offen, Morgenwelle, Abfahrtsfenster) mit der Szene zu den Reglern der Seitenleiste ein."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit
from streamlit.testing.v1 import AppTest

import fss_algorithm as A
import fss_constants as C
import fss_evaluation as E
import fss_szene as Z

NODE = shutil.which("node")
DEMO = Path(__file__).resolve().parent.parent
VORLAGE = (DEMO / "fss_draufsicht.html").read_text(encoding="utf-8")
NACHRICHT = "streamlit:iframe:setSize"
APP_PFAD = str(DEMO / "app.py")
PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")
TIMEOUT = 300
TM = A.tour_mittel_aus_last(24, 2, 0.9)


def _felder(art="dauer", **kw):
    args = dict(v=24, c=2, tour_mittel=TM, kt=4, ks=2, seed=14200)
    if art == "dauer":
        kw.setdefault("rate", 1.68)
    if art == "fenster":
        kw.setdefault("w_tour", 0.5)
        kw.setdefault("tour_sofort", 15.4)
    args.update(kw)
    return Z.felder_live(art, **args)


def _block(seite, id_):
    return re.search(r'<script id="%s"[^>]*>(.*?)</script>' % id_, seite, flags=re.S).group(1)


def _node(seite_text, tmp_path):
    seite = tmp_path / "seite.html"
    seite.write_text(seite_text, encoding="utf-8")
    return subprocess.run([NODE, str(PRUEFER), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)


# ---------------------------------------------------------------- Seite
def test_seite_ist_selbstgenuegend_ohne_bibliothek_und_ohne_adresse():
    seite = Z.seite(_felder(), False)
    for text in (VORLAGE, seite):
        assert not re.search(r"https?:|//[a-z]|src\s*=|href\s*=|<link|<img|<iframe|<object|<embed|@import|url\(|import\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(", text, flags=re.I)
        assert text.count("<script") == 3 and text.count("</script>") == 3 and text.count("<style>") == 1
    assert "__DATEN__" not in seite and VORLAGE.count("__DATEN__") == 1


def test_szene_ist_ohne_fehler_im_datenblock_einbettbar():
    """Ein Titel mit `</script>` oder `<!--` beendet den Block nicht: `<` steht als JSON-Escape; der Block liest sich verlustfrei zurück."""
    felder = _felder()
    sz = felder[0][1]
    boeser = '</script><script>alert(1)</script><!-- & "x"  '
    seite = Z.seite([(boeser, sz)], True)
    assert seite.count("</script>") == 3 and "<!--" not in _block(seite, "daten") and "<" not in _block(seite, "daten")
    daten = json.loads(_block(seite, "daten"))
    assert daten["dunkel"] is True and daten["felder"][0]["titel"] == boeser and daten["felder"][0]["szene"] == sz
    zwei = json.loads(_block(Z.seite(felder, False), "daten"))
    assert [f["titel"] for f in zwei["felder"]] == [t for t, _ in felder] and zwei["dunkel"] is False
    assert [f["szene"] for f in zwei["felder"]] == [s for _, s in felder]


def test_seite_meldet_ihre_hoehe_mit_der_nachricht_die_streamlit_versteht():
    assert NACHRICHT in VORLAGE
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def test_hell_und_dunkel_reduzierte_bewegung_und_tastatur_stehen_in_der_seite():
    assert "html.dunkel" in VORLAGE and 'classList.add("dunkel")' in VORLAGE and "prefers-reduced-motion: reduce" in VORLAGE
    for taste in ("ArrowLeft", "ArrowRight", "Home", "End", "Space", "keydown"):
        assert taste in VORLAGE, taste
    for knopf in ("b-anfang", "b-zurueck", "b-spiel", "b-vor", "tempo", "regler", "felder", "legende"):
        assert 'id="%s"' % knopf in VORLAGE, knopf
    assert 'aria-live="off"' in VORLAGE and "sr-only" in VORLAGE and "tabindex" in VORLAGE
    assert not re.search(r"(?<!Zufalls-)Seeds?\b", VORLAGE)
    assert not re.search(r"(trägt|tragen|Saatwert|Schwanz)", VORLAGE, flags=re.I)


def test_nicht_nur_farbe_traegt_die_aussage():
    """Wartezeit steht auch als Zahl, Tour, Tor und Bediener mit Beschriftung und Zahl (Fahrzeuge unterwegs, am Tor, in der Schlange), Fahrzeugnummern bei den Bedienern."""
    for text in ("längste Wartezeit", "Warteschlange: ", "Bediener ", "frei", '"Fz "', "weitere", "gerade da", '"Tour: "', '"Tor: "', " unterwegs", " wartend"):
        assert text in VORLAGE, text
    assert "pal.flash" in VORLAGE and "WARTE_VOLL" in VORLAGE


def test_dunkel_und_hell_haben_dieselben_palettenfelder():
    hell = re.search(r"return dunkel \? \{(.*?)\} : \{(.*?)\};", VORLAGE, flags=re.S)
    felder_d = set(re.findall(r"(\w+):", hell.group(1)))
    felder_h = set(re.findall(r"(\w+):", hell.group(2)))
    assert felder_d == felder_h and {"bg", "kurz", "lang", "flash", "bediener", "frei", "cursor", "tour", "bahn", "torfarbe"} <= felder_d


# ---------------------------------------------------------------- Skript mit Node
SEITEN = [
    ("flotte_gegen_offen", lambda: _felder(), False),
    ("welle_dunkel", lambda: _felder("welle"), True),
    ("fenster", lambda: _felder("fenster"), False),
    ("kleine_flotte_ein_bediener", lambda: _felder("dauer", v=6, c=1, tour_mittel=A.tour_mittel_aus_last(6, 1, 0.5), kt=1, ks=1, seed=14201, rate=0.45), False),
    ("grosse_flotte_drei_bediener", lambda: _felder("fenster", v=48, c=3, tour_mittel=A.tour_mittel_aus_last(48, 3, 0.95), kt=16, ks=4, seed=14202, w_tour=2.0, tour_sofort=60.0), True),
]


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("name,felder,dunkel", SEITEN, ids=[n for n, _, _ in SEITEN])
def test_skript_der_draufsicht(tmp_path, name, felder, dunkel):
    lauf = _node(Z.seite(felder(), dunkel), tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_mit_einem_feld(tmp_path):
    lauf = _node(Z.seite(_felder()[:1], False), tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_eine_verfaelschte_szene(tmp_path):
    """Negativkontrolle: stimmt der Verlauf der Schlangenlänge nicht mit den Besuchen überein, schlägt die JS-Prüfung an (sie prüft also wirklich)."""
    felder = _felder()
    felder[0][1]["schlange"][100] += 1
    lauf = _node(Z.seite(felder, False), tmp_path)
    assert lauf.returncode != 0 and "Verlauf der Szene" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_findet_einen_falschen_zaehler_in_der_summe(tmp_path):
    felder = _felder()
    felder[0][1]["summe"]["gestartet"] += 1
    lauf = _node(Z.seite(felder, False), tmp_path)
    assert lauf.returncode != 0 and "Zähler am Ende" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_findet_ein_verlorenes_fahrzeug(tmp_path):
    """Ein Besuch, der aus der Szene fehlt, lässt die Zahl der Fahrzeuge an einem Tick unter V fallen."""
    felder = _felder()
    sz = felder[0][1]
    ziel = next(b for b in sz["fahrzeuge"] if b["ab"] is not None and b["an"] is not None and b["an"] < sz["bis"])
    sz["fahrzeuge"].remove(ziel)
    lauf = _node(Z.seite(felder, False), tmp_path)
    assert lauf.returncode != 0 and "Fahrzeuge gehen verloren" in lauf.stdout


# ---------------------------------------------------------------- Einbindung in die App
def _rahmen(at):
    return [e for e in at.get("iframe")]


def _daten(rahmen):
    return json.loads(_block(rahmen.proto.srcdoc, "daten"))


def _app(**werte):
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    for key, wert in werte.items():
        (at.select_slider(key=key) if key in ("kt_slider", "ks_slider") else at.slider(key=key)).set_value(wert)
    if werte:
        at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_bettet_drei_draufsichten_mit_dem_lauf_der_seitenleiste_ein():
    at = _app()
    rahmen = _rahmen(at)
    assert len(rahmen) == 3
    s = E.Settings()
    a = E.analyse(s)
    erwartet = [
        Z.felder_live("dauer", s.v, s.c, s.tour_mittel, s.kt, s.ks, s.seed, rate=max(a.durchsatz[0], 1e-6)),
        Z.felder_live("welle", s.v, s.c, s.tour_mittel, s.kt, s.ks, s.seed),
        Z.felder_live("fenster", s.v, s.c, s.tour_mittel, s.kt, s.ks, s.seed, w_tour=C.DEFAULT_W, tour_sofort=E.fenster_live(s, C.DEFAULT_W)["tour_sofort"]),
    ]
    for r, soll in zip(rahmen, erwartet):
        daten = _daten(r)
        assert daten["dunkel"] is False
        assert [f["titel"] for f in daten["felder"]] == [t for t, _ in soll]
        assert [f["szene"] for f in daten["felder"]] == [sz for _, sz in soll]
    assert [_daten(r)["felder"][0]["szene"]["kopf"]["szene"] for r in rahmen] == ["dauer", "welle", "fenster"]
    texte = " ".join(c.value for c in at.caption)
    assert "Die Draufsicht rechnet nichts: Sie spielt das Protokoll des Laufs ab" in texte and "gelten nur für diesen Ausschnitt" in texte
    assert any("Draufsicht" in s.value for s in at.subheader)


def test_app_zeigt_nach_einem_reglerwechsel_den_neuen_lauf_und_nach_w_null_keine_fensterszene():
    at = _app(v_slider=12, c_slider=1, kt_slider=16, w_slider=0.0)
    rahmen = _rahmen(at)
    assert len(rahmen) == 2                                       # ohne Fenster gibt es keinen Sofortstart zum Vergleichen
    for r in rahmen:
        for feld in _daten(r)["felder"]:
            kopf = feld["szene"]["kopf"]
            assert kopf["c"] == 1 and kopf["kt"] == 16 and kopf["seed"] == C.DEFAULT_SEED
            assert kopf["v"] in (12, None)
    assert [_daten(r)["felder"][0]["szene"]["kopf"]["szene"] for r in rahmen] == ["dauer", "welle"]
    assert _daten(rahmen[0])["felder"][0]["szene"]["kopf"]["v"] == 12


def test_requirements_verlangt_die_streamlit_version_mit_st_iframe():
    zeilen = (DEMO / "requirements.txt").read_text(encoding="utf-8").splitlines()
    ver = [z for z in zeilen if z.lower().startswith("streamlit")]
    assert ver and re.fullmatch(r"streamlit>=1\.(6[4-9]|[7-9]\d)", ver[0].strip()), ver
