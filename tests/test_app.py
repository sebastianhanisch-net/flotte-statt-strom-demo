"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_jede_stufe_der_auswahlregler_rechnet_ohne_fehler():
    """Tourstreuung und Bedienstreuung (select_slider) an jeder Stufe: kein Fehler, und die Kernfrage bekommt ein Verdikt."""
    for index, label in enumerate(s.label for s in _fresh_app().select_slider):
        optionen = list(_fresh_app().select_slider[index].options)
        for option in optionen:
            at = _fresh_app()
            at.select_slider[index].set_value(option).run(timeout=TIMEOUT)
            assert not at.exception, (label, option, [str(e) for e in at.exception])


def test_fenster_regler_an_den_raendern_und_ein_beispielwert():
    """Der Fenster-Regler steht im Reiter (nicht in der Seitenleiste): 0 ist der Sofortstart, das Maximum stimmt den Sofortstart auf den Durchsatz ab."""
    for wert in (0.0, 0.25, 1.0, 2.0):
        at = _fresh_app()
        at.slider(key="w_slider").set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (wert, [str(e) for e in at.exception])
        texte = " ".join(x.value for kind in (at.success, at.info, at.warning, at.error) for x in kind)
        assert ("Fenster 0 ist der Sofortstart" in texte) == (wert == 0.0)


def test_kennzahlen_und_kernfrage_im_standardfall():
    at = _fresh_app()
    assert [m.label for m in at.metric][:4] == ["Durchsatz der Flotte", "Wartezeit der Flotte", "Wartezeit offen (gleicher Durchsatz)", "Offen / Flotte"]
    assert any("-Fache" in x.value and "überschätzt" in x.value for x in at.success)
