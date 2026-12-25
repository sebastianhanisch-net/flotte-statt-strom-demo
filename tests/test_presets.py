"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink-Begrenzung."""

import fss_constants as C
import fss_evaluation as ev
import fss_presets as P


def test_every_preset_has_help_and_only_known_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_standard_preset_nennt_jeden_regler():
    assert set(C.PRESETS["Standardfall (Voreinstellung)"]) == set(P.PRESET_KEYS)


def test_preset_values_are_inside_the_slider_bounds_and_choices():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert spec.lo <= value <= spec.hi, (name, key)
            if spec.choices is not None:
                assert value in spec.choices, (name, key)


def test_default_preset_equals_the_default_settings():
    preset = C.PRESETS["Standardfall (Voreinstellung)"]
    assert ev.Settings(**preset) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_jedes_preset_ist_rechenbar_und_die_tour_ist_positiv():
    for name, preset in C.PRESETS.items():
        s = ev.Settings(**{**ev.Settings().__dict__, **preset})
        assert s.tour_mittel > 0, name


def test_exponentielles_preset_ist_der_engset_fall():
    s = ev.Settings(**{**ev.Settings().__dict__, **C.PRESETS["Exponentiell (exakt lösbar)"]})
    assert (s.kt, s.ks) == (1, 1)


def test_begrenzen_klemmt_werte_und_rastet_auswahlregler_ein():
    spec = P.SETTING_SPECS["v_slider"]
    assert P.begrenzen(spec, 10 ** 6) == C.V_MAX and P.begrenzen(spec, -5) == C.V_MIN
    kt = P.SETTING_SPECS["kt_slider"]
    assert P.begrenzen(kt, 5) in C.KT_STEPS and P.begrenzen(kt, 1000) == 64 and P.begrenzen(kt, 0) == 1
    assert P.begrenzen(P.SETTING_SPECS["ks_slider"], 3) in C.KS_STEPS
