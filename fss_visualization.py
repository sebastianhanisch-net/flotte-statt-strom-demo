"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import fss_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_schlange(ver: dict):
    """Wartende Fahrzeuge im Knoten über die Zeit: Flotte gegen offenes Modell mit demselben Durchsatz (Einzellauf)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ver["t"], y=ver["offen"], mode="lines", line=dict(color=C.COLOR_OFFEN, width=2, shape="hv"), name="Offenes Modell (Poisson, gleicher Durchsatz)",
                             hovertemplate="t = %{x:.0f}: %{y} wartend<extra></extra>"))
    fig.add_trace(go.Scatter(x=ver["t"], y=ver["flotte"], mode="lines", line=dict(color=C.COLOR_FLOTTE, width=2.5, shape="hv"), name="Flotte",
                             hovertemplate="t = %{x:.0f}: %{y} wartend<extra></extra>"))
    fig.update_xaxes(title_text="Zeit (Bedienzeiten)")
    fig.update_yaxes(title_text="Wartende Fahrzeuge", rangemode="tozero")
    return _base(fig)


def build_verhaeltnis(rows: list[dict], live: tuple[int, float] | None = None):
    """Verhältnis offen / Flotte über die Flottengröße V (vorgerechnet, 40 Seeds); live: (V, Verhältnis) der aktuellen Einstellung, falls vergleichbar."""
    xs = [r["V"] for r in rows]
    q = [r["verhaeltnis"][0] for r in rows]
    se = [r["verhaeltnis"][1] for r in rows]
    fig = go.Figure()
    fig.add_hline(y=1, line=dict(color=C.COLOR_GRAU, dash="dash"), annotation_text="offenes Modell stimmt", annotation_position="bottom right")
    fig.add_trace(go.Scatter(x=xs, y=q, error_y=dict(type="data", array=[2 * s for s in se], visible=True), mode="lines+markers", line=dict(color=C.COLOR_FLOTTE, width=3),
                             name="vorgerechnet (c = 2, 40 Seeds, ±2 Standardfehler)", hovertemplate="V = %{x}: %{y:.2f}<extra></extra>"))
    if live is not None:
        fig.add_trace(go.Scatter(x=[live[0]], y=[live[1]], mode="markers", marker=dict(color=C.COLOR_OFFEN, size=13, symbol="diamond"), name="aktuelle Einstellung (12 Seeds)",
                                 hovertemplate="V = %{x}: %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Fahrzeuge V (logarithmisch)", type="log", tickvals=xs, ticktext=[str(x) for x in xs])
    fig.update_yaxes(title_text="Wartezeit offen / Flotte", rangemode="tozero")
    return _base(fig)


def build_durchsatz(rows: list[dict]):
    """Erreichter Durchsatz gegen den nominalen (ohne Warten) über V: Der Knoten bremst seine Quelle."""
    xs = [r["V"] for r in rows]
    fig = go.Figure()
    fig.add_hline(y=rows[0]["nominal"], line=dict(color=C.COLOR_GRAU, dash="dash"), annotation_text="nominal (ohne Warten)", annotation_position="top right")
    fig.add_trace(go.Scatter(x=xs, y=[r["durchsatz"][0] for r in rows], mode="lines+markers", line=dict(color=C.COLOR_FLOTTE, width=3), name="erreicht",
                             hovertemplate="V = %{x}: %{y:.3f}<extra></extra>"))
    fig.update_xaxes(title_text="Fahrzeuge V (logarithmisch)", type="log", tickvals=xs, ticktext=[str(x) for x in xs])
    fig.update_yaxes(title_text="Durchsatz (Fahrzeuge je Bedienzeit)", rangemode="tozero")
    return _base(fig)


def build_morgenwelle(ver: dict):
    """Mittlere Wartezeit je Zyklus: gleichzeitiger Start gegen verteilten Start, dazu der Dauerwert."""
    n = len(ver["sync"])
    xs = list(range(1, n + 1))
    fig = go.Figure()
    fig.add_hline(y=ver["dauer"][0], line=dict(color=C.COLOR_GRAU, dash="dash"), annotation_text="Dauerwert", annotation_position="top right")
    fig.add_trace(go.Scatter(x=xs, y=list(ver["verteilt"]), mode="lines+markers", line=dict(color=C.COLOR_EXAKT, width=2), name="Start über eine Tourdauer verteilt",
                             hovertemplate="Zyklus %{x}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=list(ver["sync"]), mode="lines+markers", line=dict(color=C.COLOR_FLOTTE, width=3), name="alle zugleich gestartet",
                             hovertemplate="Zyklus %{x}: %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Zyklus", dtick=1)
    fig.update_yaxes(title_text="Mittlere Wartezeit", rangemode="tozero")
    return _base(fig)


def build_fenster_kurve(zellen: list[dict], live: dict | None = None):
    """Unterschied zum Sofortstart bei gleichem Durchsatz (in %) über r = W / σ der Tourdauer, je Tourstreuung (vorgerechnet); live: aktuelle Einstellung."""
    farben = {4: C.COLOR_FLOTTE, 16: C.COLOR_EXAKT, 64: C.COLOR_OFFEN}
    fig = go.Figure()
    fig.add_hline(y=10, line=dict(color=C.COLOR_GRAU, dash="dash"), annotation_text="+10 % (Schwelle „Wirkung“)", annotation_position="top left")
    for kt in sorted({z["kt"] for z in zellen}):
        zs = sorted((z for z in zellen if z["kt"] == kt), key=lambda z: z["r"])
        fig.add_trace(go.Scatter(x=[z["r"] for z in zs], y=[100 * z["U_rel"] for z in zs], mode="lines+markers", line=dict(color=farben.get(kt), width=2.5), name=f"Tour Erlang-{kt}",
                                 hovertemplate="W = %{x} σ: %{y:+.0f} %<extra></extra>"))
    if live is not None and live["W"] > 0:
        fig.add_trace(go.Scatter(x=[live["r"]], y=[100 * live["U_rel"]], mode="markers", marker=dict(color="#222", size=13, symbol="diamond"), name="aktuelle Einstellung (8 Seeds)",
                                 hovertemplate="W = %{x:.1f} σ: %{y:+.0f} %<extra></extra>"))
    fig.update_xaxes(title_text="Fenster W in Standardabweichungen der Tourdauer (logarithmisch)", type="log", tickvals=[0.5, 1, 2, 4, 8], ticktext=["0,5", "1", "2", "4", "8"])
    fig.update_yaxes(title_text="Wartezeit Fenster gegen Sofortstart (%)")
    return _base(fig, height=380)
