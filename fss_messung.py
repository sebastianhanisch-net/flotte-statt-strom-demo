"""Messreihen der Demo: Mittel ± Standardfehler über feste Seeds, im Zeitfenster ausgewertet (nie nach fester Zyklenzahl).

Dieselben Funktionen rechnen die vorgerechnete Tabelle (`tools/messreihe.py` → `precomputed.json`), die Live-Läufe der App (wenige Seeds)
und die Nachrechnungen in `tests/test_claims.py`. Die Urteile gegen die vorab festgelegten Schwellen stehen in `urteile`.
"""

import math

import numpy as np

import fss_algorithm as A

SEEDS = tuple(range(14200, 14240))        # 40 Seeds der Auswertung (Stück 3: 14200 bis 14239)
ABSTIMM_SEEDS = tuple(range(14240, 14250))  # andere Seeds für die Abstimmung des Sofortstarts
ZYKLEN, WARM = 360, 30                    # Flottenläufe: Zyklen je Fahrzeug, Einschwingen
N_OFFEN, WARM_OFFEN = 6000, 300           # offenes Modell: Ankünfte, Einschwingen
SYNC_ZYKLEN, SYNC_WARM = 260, 60          # Dauerwert beim Synchronstart (ohne Synchronisation gemessen)
SYNC_PROBE_ZYKLEN = 12                    # simulierte Zyklen für Zyklus 1 und 2 beim Synchronstart (bei 3 fehlen die späten Ankünfte der schnellen Fahrzeuge: Rechtszensierung; ab 12 unverändert)
WIRKUNG_REL, WIRKUNG_SE = 0.10, 3.0       # „Wirkung“ des Abfahrtsfensters: mindestens +10 % und 3 Standardfehler


def mittel_se(x) -> tuple[float, float]:
    """Mittelwert und Standardfehler des Mittels (ddof = 1); bei einem einzigen Wert Standardfehler 0."""
    a = np.asarray(list(x), dtype=float)
    se = float(a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else 0.0
    return float(a.mean()), se


def abstand_se(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    """Unterschied a − b und sein Standardfehler (unabhängige Mittel)."""
    return a[0] - b[0], float(math.hypot(a[1], b[1]))


def flotte(V, c, rho0, kt, ks, seeds=SEEDS, synchron=False, fenster=0.0, tour_mittel=None, zyklen=ZYKLEN, warm=WARM) -> dict:
    """Flotte im Zeitfenster: Wartezeit und Durchsatz je Seed, dazu Mittel ± Standardfehler."""
    tm = A.tour_mittel_aus_last(V, c, rho0) if tour_mittel is None else tour_mittel
    waits, durch = [], []
    for s in seeds:
        lauf = A.simuliere(A.ziehe_flotte(V, tm, kt, ks, zyklen, s, synchron), c, fenster)
        w, d, _ = A.fenster_auswertung(lauf, warm)
        waits.append(w)
        durch.append(d)
    return {"wait": mittel_se(waits), "durchsatz": mittel_se(durch), "tour_mittel": tm}


def offen(rate: float, c: int, ks: int, seeds=SEEDS) -> tuple[float, float]:
    """Offenes Poisson-Modell mit der Ankunftsrate `rate`: Wartezeit Mittel ± Standardfehler über die Seeds."""
    return mittel_se(A.offen_poisson(rate, N_OFFEN, c, ks, s, WARM_OFFEN) for s in seeds)


def verhaeltnis(wo: tuple[float, float], wf: tuple[float, float]) -> tuple[float, float]:
    """Wartezeit offen / Wartezeit Flotte mit Standardfehler (Fehlerfortpflanzung der relativen Fehler); wartet die Flotte nie: (nan, nan)."""
    if wf[0] <= 0 or wo[0] <= 0:
        return float("nan"), float("nan")
    q = wo[0] / wf[0]
    return q, q * float(math.hypot(wo[1] / wo[0], wf[1] / wf[0]))


def vergleich_offen(V, c, rho0, kt, ks, seeds=SEEDS) -> dict:
    """Flotte und offenes Modell bei GLEICHEM erreichten Durchsatz (Vergleichsmaß P3-E1)."""
    f = flotte(V, c, rho0, kt, ks, seeds)
    wo = offen(f["durchsatz"][0], c, ks, seeds)
    q = verhaeltnis(wo, f["wait"])
    nominal = rho0 * c
    return {"V": V, "durchsatz": f["durchsatz"], "nominal": nominal, "auslastung": f["durchsatz"][0] / c,
            "wait_flotte": f["wait"], "wait_offen": wo, "verhaeltnis": q}


def engset_probe(V, c=2, rho0=0.9, seeds=SEEDS) -> dict:
    """Exponentielle Tour und Bedienzeit: Simulation im Zeitfenster gegen die Geburts-Sterbe-Kette."""
    f = flotte(V, c, rho0, 1, 1, seeds)
    w_ex, d_ex = A.engset(V, f["tour_mittel"], c)
    return {"V": V, "wait": f["wait"], "wait_exakt": w_ex, "durchsatz": f["durchsatz"], "durchsatz_exakt": d_ex,
            "abstand_wait": abs(f["wait"][0] - w_ex) / f["wait"][1], "abstand_durchsatz": abs(f["durchsatz"][0] - d_ex) / f["durchsatz"][1]}


def zensur_probe(V=24, c=2, rho0=0.9, seeds=SEEDS) -> dict:
    """Dieselben Läufe zweimal ausgewertet: im Zeitfenster (richtig) und nach fester Zyklenzahl, Zyklen 31 bis 360 aller Fahrzeuge (rechtszensiert)."""
    tm = A.tour_mittel_aus_last(V, c, rho0)
    w_ex, d_ex = A.engset(V, tm, c)
    wz, wf = [], []
    for s in seeds:
        lauf = A.simuliere(A.ziehe_flotte(V, tm, 1, 1, ZYKLEN, s, False), c)
        wf.append(A.fenster_auswertung(lauf, WARM)[0])
        wz.append(A.zyklen_auswertung(lauf, WARM)[0])
    zyk, fen = mittel_se(wz), mittel_se(wf)
    return {"V": V, "exakt": w_ex, "zyklen": zyk, "fenster": fen, "abstand_zyklen": (zyk[0] - w_ex) / zyk[1], "abstand_fenster": (fen[0] - w_ex) / fen[1]}


def synchron_probe(V, c, rho0, kt, ks, seeds=SEEDS) -> dict:
    """Morgenwelle: Wartezeit im Zyklus 1 und 2 bei gleichzeitigem Start gegen den Dauerwert (ohne Synchronisation, im Zeitfenster).
    Es werden `SYNC_PROBE_ZYKLEN` Zyklen simuliert, nicht nur 2 oder 3: Sonst hören die schnellsten Fahrzeuge früh auf, ihre späteren Ankünfte fehlen
    und die Wartezeit der späten Zyklen fällt zu klein aus (Rechtszensierung, wie bei der Zyklenauswertung)."""
    tm = A.tour_mittel_aus_last(V, c, rho0)
    z1, z2, dauer = [], [], []
    for s in seeds:
        lauf = A.simuliere(A.ziehe_flotte(V, tm, kt, ks, SYNC_PROBE_ZYKLEN, s, True), c)
        z1.append(float(lauf.wait[:, 0].mean()))
        z2.append(float(lauf.wait[:, 1].mean()))
        dauer.append(A.fenster_auswertung(A.simuliere(A.ziehe_flotte(V, tm, kt, ks, SYNC_ZYKLEN, s, False), c), SYNC_WARM)[0])
    a, b, d = mittel_se(z1), mittel_se(z2), mittel_se(dauer)
    return {"kt": kt, "z1": a, "z2": b, "dauer": d, "r1": a[0] / d[0], "r2": b[0] / d[0]}


def zyklus_tabelle(V, c, rho0, kt, ks, zyklen, seeds, synchron=True) -> tuple[np.ndarray, np.ndarray]:
    """Mittlere Wartezeit je Zyklus (Mittel über Fahrzeuge, dann Mittel ± Standardfehler über die Seeds), je Form (zyklen,)."""
    tm = A.tour_mittel_aus_last(V, c, rho0)
    je_seed = np.array([A.simuliere(A.ziehe_flotte(V, tm, kt, ks, zyklen, s, synchron), c).wait.mean(axis=0) for s in seeds])
    se = je_seed.std(axis=0, ddof=1) / math.sqrt(len(seeds)) if len(seeds) > 1 else np.zeros(zyklen)
    return je_seed.mean(axis=0), se


def zyklus_verlauf(V, c, rho0, kt, ks, zyklen, seeds, synchron=True) -> np.ndarray:
    """Mittlere Wartezeit je Zyklus (Mittel über Fahrzeuge und Seeds), Form (zyklen,)."""
    return zyklus_tabelle(V, c, rho0, kt, ks, zyklen, seeds, synchron)[0]


def tour_fuer_durchsatz(ziel, V, c, kt, ks, seeds=ABSTIMM_SEEDS, schritte=16, lo=0.05, hi=400.0) -> float:
    """Tourmittel des Sofortstarts, bei dem der gemessene Durchsatz `ziel` erreicht wird (geometrische Bisektion; der Durchsatz fällt mit der Tourdauer).
    Liegt das Ziel außerhalb dessen, was zwischen lo und hi erreichbar ist, gibt es einen ValueError."""
    def d(tm):
        return flotte(V, c, 0.5, kt, ks, seeds, synchron=True, tour_mittel=tm, zyklen=ZYKLEN, warm=WARM)["durchsatz"][0]
    if not d(hi) <= ziel <= d(lo):
        raise ValueError(f"Durchsatz {ziel:.3f} liegt außerhalb des erreichbaren Bereichs")
    for _ in range(schritte):
        mid = math.sqrt(lo * hi)
        if d(mid) > ziel:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def fenster_vergleich(V, c, rho0, kt, ks, W, seeds=SEEDS, abstimm_seeds=ABSTIMM_SEEDS, schritte=16) -> dict:
    """Fenster W gegen Sofortstart bei gleichem Durchsatz (Tourmittel des Sofortstarts abgestimmt). Beide Flotten starten bei 0."""
    tm = A.tour_mittel_aus_last(V, c, rho0)
    mit = flotte(V, c, rho0, kt, ks, seeds, synchron=True, fenster=W, tour_mittel=tm)
    tm2 = tour_fuer_durchsatz(mit["durchsatz"][0], V, c, kt, ks, abstimm_seeds, schritte)
    ohne = flotte(V, c, rho0, kt, ks, seeds, synchron=True, tour_mittel=tm2)
    u, se = abstand_se(mit["wait"], ohne["wait"])
    rel = u / ohne["wait"][0] if ohne["wait"][0] > 0 else float("nan")
    return {"kt": kt, "W": W, "sigma": tm / math.sqrt(kt), "durchsatz_fenster": mit["durchsatz"], "wait_fenster": mit["wait"], "tour_sofort": tm2,
            "durchsatz_sofort": ohne["durchsatz"], "wait_sofort": ohne["wait"], "U": u, "U_se": se, "U_rel": rel, "wirkung": ist_wirkung(u, se, rel)}


def ist_wirkung(u: float, se: float, rel: float) -> bool:
    """„Wirkung“ einer Zelle (vorab festgelegt): mindestens +10 % gegenüber dem Sofortstart UND mindestens 3 Standardfehler."""
    return bool(rel >= WIRKUNG_REL and se > 0 and u >= WIRKUNG_SE * se)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Urteile gegen die vorab festgelegten Hypothesen (netz-planung/HYPOTHESEN.md und HYPOTHESEN-2.md, Nachtrag für Stück 3)
# ---------------------------------------------------------------------------------------------------------------------------------------------

def _nicht_fallend(werte, ses, faktor=2.0) -> bool:
    return all(b >= a - faktor * math.hypot(sa, sb) for (a, sa), (b, sb) in zip(zip(werte, ses), zip(werte[1:], ses[1:])))


def urteile(d: dict) -> list[dict]:
    """Urteil je Hypothese aus den Messdaten `d` (Struktur von tools/messreihe.py). Schwellen stehen im Code, wie sie vorab festgelegt wurden."""
    out = []

    def u(name, ok, text):
        out.append({"name": name, "bestaetigt": bool(ok), "text": text})

    g = d["gegenprobe"]
    u("O2", all(x["abstand_wait"] <= 3 and x["abstand_durchsatz"] <= 3 for x in g),
      "Exakte Lösung (M/M/c//V): größter Abstand " + f"{max(max(x['abstand_wait'], x['abstand_durchsatz']) for x in g):.1f} Standardfehler (V = 6, 12, 24)")
    t = d["tabelle"]
    q = [x["verhaeltnis"] for x in t]
    u("H3a", all(x[0] > 1 for x in q) and _nicht_fallend([-x[0] for x in q], [x[1] for x in q]),
      "Verhältnis offen/Flotte über V = " + ", ".join(str(x["V"]) for x in t) + ": " + ", ".join(f"{x[0]:.2f}" for x in q))
    u("H3b", q[-1][0] < 1.35, f"Verhältnis bei V = {t[-1]['V']}: {q[-1][0]:.2f}")
    u("H3c", t[0]["durchsatz"][0] < 0.98 * t[0]["nominal"], f"Durchsatz bei V = {t[0]['V']}: {t[0]['durchsatz'][0]:.3f} gegen nominal {t[0]['nominal']:.3f}")
    s = {x["kt"]: x for x in d["synchron"]}
    u("H3d", s[64]["r1"] >= 3 and all(abs(x["r2"] - 1) <= 0.25 for x in s.values()),
      "Zyklus 1 / Dauerwert bei Erlang-64: " + f"{s[64]['r1']:.2f}; Zyklus 2 / Dauerwert: " + ", ".join(f"{k}: {x['r2']:.2f}" for k, x in s.items()))
    b = {x["ks"]: x["dauer"][0] for x in d["bedienung"]}
    u("H3e", b[16] <= 0.85 * b[2] and b[64] <= 0.85 * b[16], f"Dauerwert {b[2]:.2f} → {b[16]:.2f} → {b[64]:.2f}")
    zp = d["zensur"]
    u("H3f", zp["abstand_zyklen"] <= -3 and abs(zp["abstand_fenster"]) <= 3,
      f"V = 24 exponentiell: Zyklenmethode {zp['abstand_zyklen']:+.1f}, Zeitfenster {zp['abstand_fenster']:+.1f} Standardfehler gegen die exakte Lösung")

    ra = d["fenster_a"]
    kts = sorted({x["kt"] for x in ra})
    rs = sorted({x["r"] for x in ra})
    zelle = {(x["kt"], x["r"]): x for x in ra}
    u("H4e-a", not any(zelle[(k, r)]["wirkung"] for k in kts for r in rs if r <= 1),
      "Wirkung bei r ≤ 1: " + (", ".join(f"kt={k}, r={r}" for k in kts for r in rs if r <= 1 and zelle[(k, r)]["wirkung"]) or "keine"))
    u("H4e-b", all(zelle[(k, r)]["wirkung"] for k in kts for r in rs if r >= 2),
      "ohne Wirkung trotz r ≥ 2: " + (", ".join(f"kt={k}, r={r}" for k in kts for r in rs if r >= 2 and not zelle[(k, r)]["wirkung"]) or "keine"))
    u("H4e-c", all(zelle[(k, rs[-1])]["wirkung"] for k in kts), "r = " + f"{rs[-1]:g}: " + ", ".join(f"kt={k}: {zelle[(k, rs[-1])]['U_rel'] * 100:+.0f} %" for k in kts))
    fall = []
    for k in kts:
        se_rel = [zelle[(k, r)]["U_se"] / zelle[(k, r)]["wait_sofort"][0] for r in rs]
        if not _nicht_fallend([zelle[(k, r)]["U_rel"] for r in rs], se_rel):
            fall.append(k)
    u("H4e-d", not fall, "U_rel nicht fallend über r für alle kt" if not fall else "fallend bei kt = " + ", ".join(map(str, fall)))
    rstern = {k: next((i for i, r in enumerate(rs) if zelle[(k, r)]["wirkung"]), None) for k in kts}
    ok_e = all(v is not None for v in rstern.values()) and max(rstern.values()) - min(rstern.values()) <= 1
    u("H4e-e", ok_e, "kleinstes r mit Wirkung: " + ", ".join(f"kt={k}: " + (f"{rs[v]:g}" if v is not None else "keines") for k, v in rstern.items()))

    rb = d["fenster_b"]
    wb = {x["W"]: x for x in rb}
    u("H4f", all(not wb[w]["wirkung"] for w in (1, 2, 4, 8)) and wb[16]["wirkung"],
      "Erlang-4: " + ", ".join(f"W = {w}: {wb[w]['U_rel'] * 100:+.0f} %" for w in sorted(wb)))
    dur = [wb[w]["durchsatz_fenster"][0] for w in sorted(wb)]
    u("H4d", all(b2 <= a * 1.01 for a, b2 in zip(dur, dur[1:])), "Durchsatz mit Fenster: " + ", ".join(f"{x:.3f}" for x in dur))
    return out
