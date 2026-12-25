"""Kennzahlen, Verdikt-Logik und Live-Läufe der Demo. Alle Zeiten in mittleren Bedienzeiten.

Die Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`, `tests/test_verdicts.py` prüft Schwellen
und jede Zahl im Text an handgesetzten Werten."""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import fss_algorithm as A
import fss_constants as C
import fss_messung as M

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"
ZYKLEN_GERECHNET, ZYKLEN_ANGEZEIGT = 40, 12


@dataclass(frozen=True)
class Settings:
    v: int = C.DEFAULT_V
    c: int = C.DEFAULT_C
    rho: int = C.DEFAULT_RHO       # nominale Last ohne Warten in Prozent
    kt: int = C.DEFAULT_KT
    ks: int = C.DEFAULT_KS
    seed: int = C.DEFAULT_SEED     # nur für den Einzellauf (Zeitverlauf der Schlange); die Kennzahlen mitteln über feste Seeds

    @property
    def rho0(self) -> float:
        return self.rho / 100.0

    @property
    def tour_mittel(self) -> float:
        return A.tour_mittel_aus_last(self.v, self.c, self.rho0)


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    nominal: float                          # Durchsatz ohne Warten: ρ0 · c
    durchsatz: tuple[float, float]          # erreicht, Mittel ± Standardfehler
    auslastung: float                       # erreichter Durchsatz je Bediener
    wait_flotte: tuple[float, float]
    wait_offen: tuple[float, float]         # Poisson mit demselben erreichten Durchsatz
    verhaeltnis: tuple[float, float]        # offen / Flotte; (nan, nan), wenn die Flotte nie wartet
    engset: tuple[float, float] | None      # (Wartezeit, Durchsatz) exakt, nur bei exponentieller Tour und Bedienzeit
    n_seeds: int


def live_seeds(n: int = C.LIVE_ANZAHL) -> tuple[int, ...]:
    return M.SEEDS[:n]


def analyse(settings: Settings) -> Analysis:
    seeds = live_seeds()
    r = M.vergleich_offen(settings.v, settings.c, settings.rho0, settings.kt, settings.ks, seeds)
    ex = A.engset(settings.v, settings.tour_mittel, settings.c) if settings.kt == 1 and settings.ks == 1 else None
    return Analysis(settings, r["nominal"], r["durchsatz"], r["auslastung"], r["wait_flotte"], r["wait_offen"], r["verhaeltnis"], ex, len(seeds))


def einzellauf(settings: Settings, rate: float) -> dict:
    """Ein Lauf mit dem Seed der Seitenleiste: wartende Fahrzeuge im Knoten über die Zeit, Flotte und offenes Modell mit der Rate `rate`."""
    s = settings
    lauf = A.simuliere(A.ziehe_flotte(s.v, s.tour_mittel, s.kt, s.ks, M.ZYKLEN, s.seed, False), s.c)
    t_lo = float(lauf.ank[:, M.WARM].max())
    t_hi = min(float(lauf.ank[:, -1].min()), t_lo + C.ZEITFENSTER_ANZEIGE)
    zeiten = np.linspace(t_lo, t_hi, 400)
    a, w = A.offen_lauf(rate, M.N_OFFEN, s.c, s.ks, s.seed)
    # für das offene Modell denselben Abstand zum Anfang: ab der 300. Ankunft
    o_lo = float(a[M.WARM_OFFEN])
    o_zeiten = np.linspace(o_lo, o_lo + (t_hi - t_lo), 400)
    return {"t": zeiten - t_lo, "flotte": A.schlange_verlauf(lauf.ank, lauf.wait, zeiten), "offen": A.schlange_verlauf(a, w, o_zeiten)}


def morgenwelle(settings: Settings) -> dict:
    """Wartezeit je Zyklus bei gleichzeitigem Start gegen verteilten Start und gegen den Dauerwert (Mittel über feste Seeds)."""
    s = settings
    seeds = M.SEEDS[: C.LIVE_SYNC_ANZAHL]
    # 40 Zyklen gerechnet, die ersten 12 gezeigt: in den letzten Zyklen eines kurzen Laufs schrumpft die Flotte (Rechtszensierung), die Wartezeit je Zyklus fiele dort ab
    sync = M.zyklus_verlauf(s.v, s.c, s.rho0, s.kt, s.ks, ZYKLEN_GERECHNET, seeds, True)[:ZYKLEN_ANGEZEIGT]
    verteilt = M.zyklus_verlauf(s.v, s.c, s.rho0, s.kt, s.ks, ZYKLEN_GERECHNET, seeds, False)[:ZYKLEN_ANGEZEIGT]
    dauer = M.mittel_se(A.fenster_auswertung(A.simuliere(A.ziehe_flotte(s.v, s.tour_mittel, s.kt, s.ks, M.SYNC_ZYKLEN, sd, False), s.c), M.SYNC_WARM)[0]
                        for sd in seeds)
    return {"sync": sync, "verteilt": verteilt, "dauer": dauer, "n_seeds": len(seeds)}


def fenster_live(settings: Settings, w_tour: float) -> dict:
    """Abfahrtsfenster W = w_tour Tourdauern gegen Sofortstart bei gleichem Durchsatz (wenige Seeds, kurze Bisektion)."""
    s = settings
    w = w_tour * s.tour_mittel
    z = M.fenster_vergleich(s.v, s.c, s.rho0, s.kt, s.ks, w, M.SEEDS[: C.LIVE_SYNC_ANZAHL], M.ABSTIMM_SEEDS[: C.LIVE_ABSTIMM_ANZAHL], schritte=11)
    z["r"] = w / z["sigma"]
    z["n_seeds"] = C.LIVE_SYNC_ANZAHL
    return z


@lru_cache(maxsize=1)
def lade_tabelle() -> dict:
    """Die vorgerechnete Messreihe (Seeds 14200 bis 14239), erzeugt von tools/messreihe.py."""
    return json.loads(PRECOMPUTED.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Verdikte (reine Funktionen)
# ---------------------------------------------------------------------------------------------------------------------------------------------

def k(x: float, stellen: int = 2, vorzeichen: bool = False) -> str:
    """Zahl mit Dezimalkomma (optional mit Vorzeichen) für die Texte."""
    return f"{x:{'+' if vorzeichen else ''}.{stellen}f}".replace(".", ",")


def verdict_kernfrage(a: Analysis) -> tuple[str, str]:
    """Kernfrage: Wie falsch liegt ein offenes Modell mit demselben Durchsatz?"""
    s = a.settings
    n = a.n_seeds
    if a.wait_flotte[0] <= 1e-12:
        return "info", (f"Die Flotte wartet nie: V = {s.v} Fahrzeuge für c = {s.c} Bediener, jedes Fahrzeug findet einen freien Bediener. "
                        f"Ein offenes Modell mit demselben Durchsatz ({k(a.durchsatz[0], 2)} je Bedienzeit) ließe im Mittel über {n} Seeds {k(a.wait_offen[0], 2)} warten.")
    q, qse = a.verhaeltnis
    if q - 1 < 2 * qse:
        return "warning", (f"Hier liegt das offene Modell nicht daneben: Es sagt im Mittel über {n} Seeds {k(a.wait_offen[0], 2)} voraus, die Flotte wartet {k(a.wait_flotte[0], 2)} "
                           f"(Verhältnis {k(q, 2)} ± {k(qse, 2)}).")
    kind = "success" if q >= 1.5 else "info"
    return kind, (f"Das offene Modell mit demselben Durchsatz ({k(a.durchsatz[0], 2)} je Bedienzeit) überschätzt die Wartezeit um das **{k(q, 2)}-Fache**: "
                  f"{k(a.wait_offen[0], 2)} statt {k(a.wait_flotte[0], 2)} Bedienzeiten (Mittel über {n} Seeds, Verhältnis ± {k(qse, 2)}). "
                  f"Der Knoten bremst seine Quelle: Der Durchsatz liegt bei {k(a.durchsatz[0], 2)} statt nominal {k(a.nominal, 2)}.")


def verdict_tabelle(rows: list[dict]) -> tuple[str, str]:
    """Verdikt über die vorgerechnete Tabelle (offen / Flotte nach V)."""
    q = [r["verhaeltnis"][0] for r in rows]
    if any(math.isnan(x) for x in q):
        return "warning", "Die Tabelle enthält eine Flotte, die nie wartet; das Verhältnis ist dort nicht definiert."
    fallend = all(b <= a + 2 * math.hypot(ra["verhaeltnis"][1], rb["verhaeltnis"][1]) for a, b, ra, rb in zip(q, q[1:], rows, rows[1:]))
    text = (f"Das Verhältnis offen / Flotte liegt bei V = {rows[0]['V']} bei {k(q[0], 2)} und bei V = {rows[-1]['V']} bei {k(q[-1], 2)}; es bleibt über 1 und "
            + ("fällt mit V." if fallend else "fällt **nicht** durchgehend mit V."))
    return ("success" if fallend and min(q) > 1 else "warning"), text + " Gemessen für c = 2, Tour Erlang-4, Bedienzeit Erlang-2, nominale Last 90 % (Mittel über 40 Seeds)."


def verdict_engset(rows: list[dict]) -> tuple[str, str]:
    """Verdikt der Gegenprobe gegen die exakte Lösung."""
    worst = max(max(r["abstand_wait"], r["abstand_durchsatz"]) for r in rows)
    if worst <= 3:
        return "success", f"Die Simulation trifft die exakte Lösung (M/M/c//V): größter Abstand {k(worst, 1)} Standardfehler über V = {', '.join(str(r['V']) for r in rows)}, Wartezeit und Durchsatz."
    return "error", f"Die Simulation weicht von der exakten Lösung ab: größter Abstand {k(worst, 1)} Standardfehler (Schwelle 3). Den Zahlen dieser Seite ist nicht zu trauen."


def verdict_zensur(z: dict) -> tuple[str, str]:
    """Verdikt: Auswertung nach fester Zyklenzahl gegen Zeitfenster."""
    if z["abstand_zyklen"] <= -3 and abs(z["abstand_fenster"]) <= 3:
        return "success", (f"Dieselben Läufe gegen die exakte Wartezeit {k(z['exakt'], 3)}: im Zeitfenster ausgewertet {k(z['fenster'][0], 3)} ({k(z['abstand_fenster'], 1, True)} Standardfehler), "
                           f"nach fester Zyklenzahl {k(z['zyklen'][0], 3)} ({k(z['abstand_zyklen'], 1, True)} Standardfehler): Die Zyklenauswertung liegt zu tief.")
    return "warning", f"Der erwartete Unterschied zeigt sich nicht: Zyklenauswertung {k(z['abstand_zyklen'], 1, True)}, Zeitfenster {k(z['abstand_fenster'], 1, True)} Standardfehler."


def verdict_morgenwelle(sync: np.ndarray, dauer: float) -> tuple[str, str]:
    """Verdikt Morgenwelle: Zyklus 1 und 2 gegen den Dauerwert."""
    if dauer <= 0:
        return "info", "Die Flotte wartet im Dauerzustand nie; es gibt keine Welle zu messen."
    r1, r2 = sync[0] / dauer, sync[1] / dauer
    if r1 >= 3:
        return "success", f"Eine Welle: Im ersten Zyklus wartet die Flotte das **{k(r1, 1)}-Fache** des Dauerwerts ({k(sync[0], 2)} gegen {k(dauer, 2)}), im zweiten das {k(r2, 2)}-Fache."
    if r1 >= 1.25:
        return "info", f"Eine kleine Welle: Zyklus 1 wartet das {k(r1, 2)}-Fache des Dauerwerts ({k(sync[0], 2)} gegen {k(dauer, 2)}), Zyklus 2 das {k(r2, 2)}-Fache."
    return "warning", f"Keine Welle zu sehen: Zyklus 1 wartet das {k(r1, 2)}-Fache des Dauerwerts ({k(sync[0], 2)} gegen {k(dauer, 2)}); die Tour streut vermutlich zu stark (bei Last 80 % gemessen) oder die Last ist zu niedrig (nicht gemessen)."


def verdict_fenster(z: dict) -> tuple[str, str]:
    """Verdikt Abfahrtsfenster: Wirkung erst bei einem Fenster von mehreren σ der Tourdauer, in der vorgerechneten Reihe zwischen 2 σ und 4 σ (so gemessen, nicht erklärt)."""
    if z["W"] <= 0:
        return "info", "Fenster 0 ist der Sofortstart: Es gibt nichts zu vergleichen."
    u = z["U"]
    rel = z["U_rel"]
    kopf = (f"Bei gleichem Durchsatz ({k(z['durchsatz_fenster'][0], 2)}) wartet die Flotte mit Fenster {k(z['wait_fenster'][0], 2)}, der Sofortstart {k(z['wait_sofort'][0], 2)} "
            f"(Fenster {k(z['r'], 1)} σ der Tourdauer, Mittel über {z['n_seeds']} Seeds).")
    if z["wirkung"]:
        return "warning", f"{kopf} Das Fenster wirkt: {k(u, 2, True)} Bedienzeiten ({k(rel * 100, 0, True)} %) gegenüber dem Sofortstart (vermutlich, weil die Fahrzeuge nach dem Tor im Pulk ankommen; das ist hier nicht gemessen)."
    return "info", f"{kopf} Kein nachweisbarer Unterschied ({k(u, 2, True)} ± {k(z['U_se'], 2)}, {k(rel * 100, 0, True)} %): Der Durchsatz sinkt, die Wartezeit nicht mehr als beim Sofortstart."
