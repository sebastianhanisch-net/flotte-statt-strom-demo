"""Flotte statt Strom – wenn der Knoten seine eigene Quelle bremst - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Flotte aus V Fahrzeugen fährt Touren und kehrt zu einem Knoten mit c Bedienern zurück. Gezeigt wird, wie falsch ein offenes Modell
(Poisson-Ankünfte mit demselben Durchsatz) die Wartezeit schätzt, dazu die Reiter „Morgenwelle“ und „Abfahrtsfenster“.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import fss_algorithm as A
import fss_constants as C
import fss_messung as M
import fss_szene as SZ
from fss_evaluation import (
    Settings,
    analyse,
    einzellauf,
    fenster_live,
    lade_tabelle,
    morgenwelle,
    verdict_engset,
    verdict_fenster,
    verdict_kernfrage,
    verdict_morgenwelle,
    verdict_tabelle,
    verdict_zensur,
)
from fss_layout import dunkles_design, kopf_css
from fss_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from fss_visualization import build_durchsatz, build_fenster_kurve, build_morgenwelle, build_schlange, build_verhaeltnis

st.set_page_config(page_title="Flotte statt Strom – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return analyse(settings)


@st.cache_data(show_spinner=False)
def _einzellauf(settings, rate):
    return einzellauf(settings, rate)


@st.cache_data(show_spinner=False)
def _morgenwelle(settings):
    return morgenwelle(settings)


@st.cache_data(show_spinner=False)
def _fenster(settings, w_tour):
    return fenster_live(settings, w_tour)


@st.cache_data(show_spinner=False)
def _felder(art, settings, rate=None, w_tour=0.0, tour_sofort=None):
    """Die zwei Felder der Draufsicht (Titel, Szene) für die Einstellungen; die Szene rechnet nichts Neues (fss_szene.py)."""
    return SZ.felder_live(art, settings.v, settings.c, settings.tour_mittel, settings.kt, settings.ks, settings.seed, rate, w_tour, tour_sofort)


def _draufsicht(felder):
    st.iframe(SZ.seite(felder, dunkles_design()), height="content")


DRAUFSICHT_HINWEIS = ("Die Draufsicht rechnet nichts: Sie spielt das Protokoll des Laufs ab, gerundet auf Zehntel Bedienzeiten; ihre Zähler gelten nur für diesen Ausschnitt, "
                      "nicht für die Mittelwerte oben.")


def _komma(x: float, stellen: int = 2) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in fss_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚚 Flotte statt Strom – wenn der Knoten seine eigene Quelle bremst")
st.markdown(
    """
Eine **Flotte** aus V Fahrzeugen fährt Touren und kehrt zu einem **Knoten** mit c Bedienern zurück (Umschlagstelle, Waage, Schleuse, Ladesäule).
Wartet ein Fahrzeug, **fehlt es am Ende seiner nächsten Tour**: Die Quelle des Knotens hängt vom Knoten ab. Ein **offenes Modell** mit Poisson-Ankünften und demselben
**Durchsatz** übersieht das und überschätzt die Wartezeit. Die Demo zeigt, **wie stark** (über die Flottengröße V), und zwei Nebenbefunde in den Reitern
**Morgenwelle** (alle Fahrzeuge starten zugleich) und **Abfahrtsfenster** (Start nur zu festen Zeiten).
**Alle Anlagenwerte sind angenommen**, nicht gemessen: Die Demo zeigt ein Prinzip, nicht die Zahlen einer bestimmten Anlage. Zeiten stehen in mittleren Bedienzeiten.

**Abgrenzung:** Die [bunching-demo](https://github.com/sebastian-hanisch/bunching-demo) fragt nach einem *Bus* als Bediener auf einer Ringlinie; hier bedient der Knoten die Flotte.
[kai-entkopplung-demo](https://github.com/sebastianhanisch-net/kai-entkopplung-demo) fragt nach Fahrzeugen je Brücke und Bauart für den Umschlag; hier geht es allgemein um „offenes Modell oder Flotte“
an einem Knoten ohne Kran- und Brückenlogik. [pull-push-demo](https://github.com/sebastianhanisch-net/pull-push-demo) rechnet geschlossene Netze mit Mean Value Analysis (CONWIP) in einer
Fertigungslinie; verwandte Methode, andere Frage. [jackson-network-demo](https://github.com/sebastian-hanisch/jackson-network-demo) rechnet offene Netze; hier ist das Netz geschlossen.
Dass eine endliche Quelle anders wartet als eine unendliche, steht im Lehrbuch (endliche Quelle, M/M/c//V); **neu** ist hier die Frage als Quelle eines Knotens aus Touren, mit dem Größenbild über V.

Weiter unten: **🗺️ Draufsicht**, **🔬 Experimente**, die Reiter **🌅 Morgenwelle** und **🕐 Abfahrtsfenster**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Flotte am Knoten", expanded=True):
    st.markdown(
        """
1. **Jedes Fahrzeug fährt eine Tour** (Dauer zufällig, Erlang-k-verteilt), kommt am Knoten an und wird von einem der c Bediener bedient (Bedienzeit zufällig, Mittel 1). Es wartet, wenn alle Bediener besetzt sind.
2. **Danach fährt es die nächste Tour.** Ein Fahrzeug, das wartet, fehlt also **später** am Knoten: Der Knoten bremst seine eigene Quelle, der **Durchsatz liegt unter dem nominalen** (Last ohne Warten).
3. **Das offene Modell** (Poisson-Ankünfte, gleiche Bedienzeit, gleicher *erreichter* Durchsatz) kennt diese Rückkopplung nicht und lässt in allen gerechneten Fällen zu lange warten. Wie viel zu lange, hängt vor allem an V, aber auch an Last und Streuung.
4. **Ausgewertet wird im Zeitfenster, in dem alle Fahrzeuge noch fahren.** Nach einer festen Zahl Zyklen je Fahrzeug auszuwerten verzerrt die Wartezeit nach unten (Rechtszensierung): Die schnellsten Fahrzeuge hören früher auf, die Flotte schrumpft am Ende.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Flotte und Knoten**")
    v = st.slider("Fahrzeuge V (Live-Lauf bis 48)", *bounds("v_slider"), key="v_slider",
                  help="Wie viele Fahrzeuge zur Flotte gehören. Größere Flotten (bis 192) zeigt nur die vorgerechnete Tabelle weiter unten.")
    c = st.slider("Bediener c am Knoten", *bounds("c_slider"), key="c_slider", help="Wie viele Fahrzeuge der Knoten gleichzeitig bedienen kann.")
    rho = st.slider("Last ohne Warten (%)", *bounds("rho_slider"), key="rho_slider", step=C.RHO_STEP,
                    help="Die Tourdauer wird so gesetzt, dass die Flotte ohne jedes Warten diese Last je Bediener erzeugte (Tour = V / (Last · c) − 1 Bedienzeiten).")
    st.markdown("**Streuung**")
    kt = st.select_slider("Tour: Erlang-k", C.KT_STEPS, key="kt_slider",
                          help="Streuung der Tourdauer: k = 1 exponentiell (stark), k = 64 fast fest. Variationskoeffizient 1/√k.")
    ks = st.select_slider("Bedienzeit: Erlang-k", C.KS_STEPS, key="ks_slider", help="Streuung der Bedienzeit: k = 1 exponentiell, k = 2 Standard, k = 16 fast fest.")
    st.markdown("**Einzellauf**")
    seed = st.number_input("Zufalls-Seed des Einzellaufs", *bounds("seed_input"), key="seed_input", step=1,
                           help="Gilt nur für den Zeitverlauf der Schlange. Die Kennzahlen mitteln über feste Seeds (14200 bis 14211).")
    st.button("🎲 Neuen Einzellauf würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({"v_slider": int(v), "c_slider": int(c), "rho_slider": int(rho), "kt_slider": int(kt), "ks_slider": int(ks), "seed_input": int(seed)})

settings = Settings(int(v), int(c), int(rho), int(kt), int(ks), int(seed))
with st.spinner("Simuliere die Flotte …"):
    a = _analysis(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption(f"Mittel über {a.n_seeds} feste Seeds (14200 bis {14199 + a.n_seeds}), Zeitfenster-Auswertung; ± ist der Standardfehler des Mittels. Zeiten in Bedienzeiten.")
m1, m2, m3, m4 = st.columns(4)
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
m1.metric("Durchsatz der Flotte", _komma(a.durchsatz[0], 3), delta=f"{a.durchsatz[0] - a.nominal:+.3f} gegen nominal".replace(".", ","), delta_color="inverse")
m2.metric("Wartezeit der Flotte", f"{_komma(a.wait_flotte[0])} ± {_komma(a.wait_flotte[1])}")
m3.metric("Wartezeit offen (gleicher Durchsatz)", f"{_komma(a.wait_offen[0])} ± {_komma(a.wait_offen[1])}")
m4.metric("Offen / Flotte", "–" if a.verhaeltnis[0] != a.verhaeltnis[0] else f"{_komma(a.verhaeltnis[0])} ± {_komma(a.verhaeltnis[1])}")
if a.engset is not None:
    st.info(f"**Exakte Lösung (M/M/c//V)** für exponentielle Tour und Bedienzeit: Wartezeit {_komma(a.engset[0], 3)}, Durchsatz {_komma(a.engset[1], 3)}. "
            f"Die Simulation steht oben ({_komma(a.wait_flotte[0], 3)} und {_komma(a.durchsatz[0], 3)}).")
rate = max(a.durchsatz[0], 1e-6)
ver = _einzellauf(settings, rate)
st.markdown(f"**Zeitverlauf der Schlange im Knoten** (Einzellauf mit Seed {settings.seed}, Ausschnitt von {C.ZEITFENSTER_ANZEIGE} Bedienzeiten nach dem Einschwingen)")
st.plotly_chart(build_schlange(ver), width="stretch", key="schlange_chart")
st.caption("Flotte: Wer wartet, fehlt später; die Schlange bleibt kurz. Offenes Modell: Die Ankünfte kümmern sich nicht um die Schlange, sie läuft in Schüben auf.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie falsch liegt ein offenes Modell mit demselben Durchsatz?")
kind, text = verdict_kernfrage(a)
getattr(st, kind)(text)

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.subheader("🗺️ Draufsicht: die Flotte im Kreis")
st.caption(
    f"Links die {settings.v} Fahrzeuge auf ihrer Tour, in der Mitte die Warteschlange, rechts die {settings.c} Bediener; danach geht es zurück auf die Tour. Daneben dasselbe System als "
    f"offenes Modell mit Poisson-Quelle und dem erreichten Durchsatz der Flotte ({_komma(rate, 2)} je Bedienzeit): Hier läuft der Quelle nie etwas aus, wenn viele warten. "
    f"Zu sehen sind {SZ.SZENE_DAUER} Ticks (je Tick eine Zehntel Bedienzeit, also {SZ.SZENE_DAUER // SZ.TICKS_JE_ZEIT} Bedienzeiten) mit Zufalls-Seed {settings.seed}. {DRAUFSICHT_HINWEIS}"
)
_draufsicht(_felder("dauer", settings, rate))

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

tabelle = lade_tabelle()
st.subheader("🔬 Experiment: Wie groß ist die Täuschung über die Flottengröße V?")
st.caption("Vorgerechnet (Live-Läufe bis V = 48 wären für 192 Fahrzeuge zu langsam): c = 2, Tour Erlang-4, Bedienzeit Erlang-2, Last ohne Warten 90 %, 40 Seeds 14200 bis 14239, "
           "Zeitfenster-Auswertung. Die Raute ist Ihre aktuelle Einstellung (andere Seeds, 12 statt 40), falls sie c = 2, Tour Erlang-4, Bedienzeit Erlang-2 und 90 % entspricht.")
rows = tabelle["tabelle"]
passt = (settings.c, settings.kt, settings.ks, settings.rho) == (2, 4, 2, 90) and a.verhaeltnis[0] == a.verhaeltnis[0]
st.plotly_chart(build_verhaeltnis(rows, (settings.v, a.verhaeltnis[0]) if passt else None), width="stretch", key="verhaeltnis_chart")
kind, text = verdict_tabelle(rows)
getattr(st, kind)(text)
st.dataframe(
    [{"V": r["V"], "Durchsatz": _komma(r["durchsatz"][0], 3), "Auslastung": _komma(r["auslastung"], 2),
      "Wartezeit Flotte": _komma(r["wait_flotte"][0]), "Wartezeit offen (gleicher Durchsatz)": _komma(r["wait_offen"][0]),
      "offen / Flotte": f"{_komma(r['verhaeltnis'][0])} ± {_komma(r['verhaeltnis'][1])}"} for r in rows],
    hide_index=True, width="stretch",
)
st.plotly_chart(build_durchsatz(rows), width="stretch", key="durchsatz_chart")
st.caption(f"Der Knoten bremst: Der erreichte Durchsatz liegt bei jedem V unter dem nominalen ({_komma(rows[0]['nominal'], 2)}), und er nähert sich ihm mit wachsendem V.")

st.subheader("🔬 Experiment: Gegenprobe gegen die exakte Lösung (M/M/c//V) und die Rechtszensierung")
st.markdown(
    "Für exponentielle Tour und Bedienzeit ist das geschlossene System (M/M/c//V) exakt lösbar (Geburts-Sterbe-Kette). Die Simulation muss sie treffen. "
    "Beim Bau fiel diese Gegenprobe zuerst durch, weil nach fester Zyklenzahl ausgewertet wurde: die zweite Tabelle zeigt denselben Fehler an denselben Läufen."
)
kind, text = verdict_engset(tabelle["gegenprobe"])
getattr(st, kind)(text)
st.dataframe(
    [{"V": r["V"], "Wartezeit simuliert": f"{_komma(r['wait'][0], 3)} ± {_komma(r['wait'][1], 3)}", "Wartezeit exakt": _komma(r["wait_exakt"], 3),
      "Durchsatz simuliert": f"{_komma(r['durchsatz'][0], 3)} ± {_komma(r['durchsatz'][1], 3)}", "Durchsatz exakt": _komma(r["durchsatz_exakt"], 3)} for r in tabelle["gegenprobe"]],
    hide_index=True, width="stretch",
)
zp = tabelle["zensur"]
kind, text = verdict_zensur(zp)
getattr(st, kind)(text)

st.markdown("---")

# --- Reiter --------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔭 Zwei Nebenbefunde")
tab_welle, tab_fenster = st.tabs(["🌅 Morgenwelle", "🕐 Abfahrtsfenster"])

with tab_welle:
    st.markdown(
        "Starten **alle Fahrzeuge zugleich** (Morgenwelle), kommen sie im ersten Zyklus im Pulk an. Wie lange die Welle nachwirkt, hängt von der Tourstreuung ab: "
        "bei breit gestreuten Touren ist sie in der vorgerechneten Tabelle (V = 24, Last 80 %) nicht zu sehen, bei fast fester Tour wirkt sie noch im zweiten Zyklus nach. Der Reiter vergleicht gleichzeitigen Start mit verteiltem Start bei Ihren Einstellungen (links)."
    )
    with st.spinner("Simuliere die Morgenwelle …"):
        mw = _morgenwelle(settings)
    st.plotly_chart(build_morgenwelle(mw), width="stretch", key="welle_chart")
    kind, text = verdict_morgenwelle(mw["sync"], mw["dauer"][0])
    getattr(st, kind)(text)
    st.caption(f"Mittel über {mw['n_seeds']} Seeds (14200 bis {14199 + mw['n_seeds']}); der Dauerwert ist die Zeitfenster-Wartezeit bei verteiltem Start (Zyklen 61 bis 260).")
    st.markdown("**Draufsicht der Morgenwelle** (Einzellauf)")
    st.caption(f"Links starten alle {settings.v} Fahrzeuge bei Tick 0 zugleich, rechts verteilt über eine Tourdauer; gleiche Touren und Bedienzeiten (Zufalls-Seed {settings.seed}). "
               f"Gezeigt werden {SZ.dauer_welle(settings.tour_mittel) // SZ.TICKS_JE_ZEIT} Bedienzeiten ab Tick 1. {DRAUFSICHT_HINWEIS}")
    _draufsicht(_felder("welle", settings))
    sy = tabelle["synchron"]
    st.markdown("**Vorgerechnet** (V = 24, c = 2, Last ohne Warten 80 %, Bedienzeit Erlang-2, 40 Seeds):")
    st.dataframe(
        [{"Tour": f"Erlang-{r['kt']}", "Zyklus 1": f"{_komma(r['z1'][0])} ± {_komma(r['z1'][1])}", "Zyklus 2": f"{_komma(r['z2'][0])} ± {_komma(r['z2'][1])}",
          "Dauerwert": f"{_komma(r['dauer'][0])} ± {_komma(r['dauer'][1])}", "Zyklus 1 / Dauerwert": _komma(r["r1"]), "Zyklus 2 / Dauerwert": _komma(r["r2"])} for r in sy],
        hide_index=True, width="stretch",
    )
    be = tabelle["bedienung"]
    st.caption("Bedienstreuung (V = 24, Tour Erlang-64, Last 80 %): Dauerwert der Wartezeit "
               + ", ".join(f"Bedienzeit Erlang-{r['ks']}: {_komma(r['dauer'][0])}" for r in be)
               + ". Weniger Streuung der Bedienzeit senkt die Wartezeit von Erlang-2 auf Erlang-16 deutlich, von Erlang-16 auf Erlang-64 kaum.")

with tab_fenster:
    st.markdown(
        "Ein **Abfahrtsfenster W** erlaubt den Start der nächsten Tour nur zu Vielfachen von W (Fähre, Schichtwechsel, Tourplan). Es **kostet zuerst Durchsatz**. "
        "Die Frage hier: Wartet die Flotte mit Fenster *bei gleichem Durchsatz* länger als ohne? Verglichen wird mit einem **Sofortstart, dessen Tourdauer auf den gleichen "
        "Durchsatz abgestimmt** ist (die Abstimmung ist eine kurze Suche, auf 1 % genau)."
    )
    w_tour = st.slider("Fenster W (in Tourdauern)", C.W_MIN, C.W_MAX, C.DEFAULT_W, step=C.W_STEP, key="w_slider",
                       help="Fenster als Vielfaches der mittleren Tourdauer; 0 ist der Sofortstart. Die Tourdauer folgt aus V, c und der Last in der Seitenleiste.")
    st.caption(f"Das sind {_komma(w_tour * settings.tour_mittel, 1)} Bedienzeiten; die Tourdauer streut mit σ = {_komma(settings.tour_mittel / settings.kt ** 0.5, 1)} Bedienzeiten "
               f"(Mittel {_komma(settings.tour_mittel, 1)}).")
    if w_tour > 0:
        try:
            with st.spinner("Stimme den Sofortstart auf den Durchsatz ab …"):
                fz = _fenster(settings, float(w_tour))
        except ValueError as exc:
            st.warning(f"Für diese Einstellung lässt sich kein Sofortstart mit gleichem Durchsatz abstimmen: {exc}")
        else:
            f1, f2, f3, f4 = st.columns(4)
            f1.metric("Durchsatz mit Fenster", _komma(fz["durchsatz_fenster"][0], 3))
            f2.metric("Wartezeit mit Fenster", f"{_komma(fz['wait_fenster'][0])} ± {_komma(fz['wait_fenster'][1])}")
            f3.metric("Wartezeit Sofortstart (gleicher Durchsatz)", f"{_komma(fz['wait_sofort'][0])} ± {_komma(fz['wait_sofort'][1])}")
            f4.metric("Tourdauer des Sofortstarts", _komma(fz["tour_sofort"], 1), delta=f"{fz['tour_sofort'] - settings.tour_mittel:+.1f} gegen Ihre Tour".replace(".", ","), delta_color="off")
            st.plotly_chart(build_fenster_kurve(tabelle["fenster_a"], fz), width="stretch", key="fenster_chart")
            kind, text = verdict_fenster(fz)
            getattr(st, kind)(text)
            st.markdown("**Draufsicht des Abfahrtsfensters** (Einzellauf)")
            st.caption(f"Links sammeln sich die Fahrzeuge am Tor und fahren zu Vielfachen von W = {_komma(w_tour * settings.tour_mittel, 1)} Bedienzeiten gemeinsam los; rechts der Sofortstart mit der "
                       f"abgestimmten Tour ({_komma(fz['tour_sofort'], 1)} Bedienzeiten), beide mit Zufalls-Seed {settings.seed}. Gezeigt werden "
                       f"{SZ.dauer_fenster(float(w_tour) * settings.tour_mittel) // SZ.TICKS_JE_ZEIT} Bedienzeiten im eingeschwungenen Zustand; die Einzelläufe zeigen den Unterschied nicht, "
                       f"den die Mittelwerte oben messen. {DRAUFSICHT_HINWEIS}")
            _draufsicht(_felder("fenster", settings, None, float(w_tour), float(fz["tour_sofort"])))
    else:
        st.plotly_chart(build_fenster_kurve(tabelle["fenster_a"], None), width="stretch", key="fenster_chart")
        kind, text = verdict_fenster({"W": 0.0})
        getattr(st, kind)(text)
    st.caption("Die Kurve ist vorgerechnet (V = 24, c = 2, Last 90 %, 40 Seeds 14200 bis 14239), Fenster in Standardabweichungen σ der Tourdauer; „Wirkung“ heißt mindestens +10 % und 3 Standardfehler. "
               "Wo sie beginnt, steht in der README: in diesem Raster bei allen drei Tourstreuungen zwischen 2 σ und 4 σ; die Größe der Wirkung hängt an der Tourstreuung.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Alle Anlagenwerte sind angenommen** (V, c, Tourdauer, Streuungen, Last) | Die Zahlen gelten für diese Modellwelt, nicht für eine bestimmte Anlage; das Verhältnis offen / Flotte hängt an V, c und der Last. | eigene Messung der Anlage |
| **Tourdauer Erlang-k** (nicht lognormal, nicht abhängig vom Tag) | Lange Ausreißer-Touren (schwerer Schwanz) sind nicht gemessen. | – |
| **Gleiche Fahrzeuge, ein Knoten, FIFO** | Mehrere Knoten hintereinander, Vorrang oder Abbrüche ändern das Bild; ein Netz geschlossener Knoten ist hier nicht gerechnet. | `pull-push-demo` (Fertigungslinie, CONWIP) |
| **Vergleich bei gleichem erreichten Durchsatz** | Bei gleicher *nominaler* Last wäre das offene Modell stabil, ließe aber noch länger warten (im Standardfall bei V = 24: 3,22 statt 1,80 Bedienzeiten); der Vergleich wäre ein anderer. | – |
| **Abfahrtsfenster für alle Fahrzeuge gleich** | Gestaffelte Fenster sind nicht umgesetzt. | – |
| **Live bis V = 48** | Die Tabelle bis 192 ist vorgerechnet (40 Seeds); die Live-Raute mittelt 12 Seeds und streut mehr. | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben.** $V$ Fahrzeuge, $c$ Bediener (FIFO), Tourdauer $T$ mit Mittel $\bar T$ (Erlang-$k_t$), Bedienzeit $S$ mit Mittel $1$ (Erlang-$k_s$). **Gesucht.** Mittlere Wartezeit $W_q$ und Durchsatz $\Lambda$ der Flotte,
verglichen mit dem offenen Modell $\mathrm{M}/\mathrm{G}/c$ (Poisson-Ankünfte der Rate $\Lambda$).

| Symbol | Bedeutung |
|---|---|
| $V$, $c$ | Zahl der Fahrzeuge, Zahl der Bediener |
| $\bar T$, $k_t$ | mittlere Tourdauer, Form der Tourstreuung (Erlang-$k_t$, Variationskoeffizient $1/\sqrt{k_t}$) |
| $k_s$ | Form der Bedienzeit (Mittel 1) |
| $\rho_0$ | Last ohne Warten: $\rho_0 = V / (c\,(\bar T + 1))$, also $\bar T = V/(\rho_0 c) - 1$ |
| $\Lambda$ | erreichter Durchsatz (Fahrzeuge je Bedienzeit), es gilt $\Lambda \le \rho_0 c$, Gleichheit nur, wenn nie jemand wartet |
| $W_q$ | mittlere Wartezeit vor Bedienbeginn |

**Rückkopplung.** Wartet ein Fahrzeug, verschiebt sich seine nächste Ankunft um diese Wartezeit nach hinten. Im Gleichgewicht gilt das Gesetz von Little für das ganze System: $V = \Lambda\,(\bar T + 1 + W_q)$,
also $\Lambda = V / (\bar T + 1 + W_q)$. Die nominale Last $\rho_0 c = V/(\bar T + 1)$ erreicht die Flotte nur ohne Warten.

**Exakter Fall (endliche Quelle, M/M/c//V).** Bei exponentieller Tour (Rate $g = 1/\bar T$) und Bedienzeit (Rate $\mu = 1$) ist die Zahl der Fahrzeuge im Knoten eine Geburts-Sterbe-Kette mit Zuständen $0, \dots, V$:
$p_n \propto \prod_{j=0}^{n-1} \frac{(V-j)\,g}{\min(j+1, c)\,\mu}$. Dann $L = \sum n\,p_n$, $\Lambda = \sum (V-n)\,g\,p_n$ und $W_q = L/\Lambda - 1/\mu$. (Ohne Warteraum, mit abgewiesenen Kunden, hieße das Modell Engset-Verlustsystem.)

**Zweite Gegenprobe (Mean Value Analysis, im Test gerechnet).** Dasselbe System als geschlossenes Netz mit einer Verzögerungsstation (Tour) und einer Bedienstation mit Rate $\min(j, c)\,\mu$ bei $j$ Fahrzeugen: Für $n = 1,\dots,V$ gilt
$R(n) = \sum_{j=1}^{n} \frac{j}{\min(j,c)\,\mu}\,p(j-1 \mid n-1)$, $X(n) = n/(\bar T + R(n))$, $p(j \mid n) = \frac{X(n)}{\min(j,c)\,\mu}\,p(j-1 \mid n-1)$ für $j \ge 1$, $p(0 \mid n) = 1 - \sum_{j \ge 1} p(j \mid n)$, Start $p(0 \mid 0) = 1$; $W_q = R(V) - 1/\mu$.

**Auswertung im Zeitfenster.** Nur Ankünfte zwischen dem Zeitpunkt, an dem das letzte Fahrzeug den Zyklus $m$ erreicht, und dem Zeitpunkt, an dem das erste Fahrzeug seinen letzten Zyklus erreicht, zählen. Außerhalb schrumpft die Flotte
(Rechtszensierung), die Wartezeit wäre zu klein.

**Abfahrtsfenster.** Nach der Bedienung (Ende $e$) startet das Fahrzeug zu $\lceil e/W \rceil\,W$. Für $W > 0$ gibt es keine geschlossene Lösung; die Demo vergleicht per Simulation mit einem Sofortstart gleichen Durchsatzes.

**Literatur.** J. Sztrik, [Basic Queueing Theory](https://irh.inf.unideb.hu/~jsztrik/education/16/SOR_Main_Angol.pdf) (Skript der Universität Debrecen), Abschnitt 3.4 (endliche Quelle mit Warteraum, M/M/r/n/n) und Abschnitt 3.1 (das Verlustsystem ohne Warteraum heißt Engset); Lazowska, Zahorjan, Graham und Sevcik, [Quantitative System Performance](https://homes.cs.washington.edu/~lazowska/qsp/) (1984), Kapitel 20.2 (Mean Value Analysis mit lastabhängiger Bedienstation). Die Formeln oben sind außerdem im Test gegen die
Simulation und gegen exakte Brüche geprüft.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
