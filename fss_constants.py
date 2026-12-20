"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

ALLE Anlagenwerte (Zahl der Bediener, Tourdauern, Streuungen, Last) sind angenommen, nicht gemessen: die Demo zeigt, wie ein Knoten
seine eigene Quelle bremst, nicht, wie viel das an einem bestimmten Standort kostet. Zeiten sind in mittleren Bedienzeiten angegeben."""

# Regler der Seitenleiste
V_MIN, V_MAX, DEFAULT_V = 3, 48, 24        # Live-Lauf bis V = 48 (P3-E2); größere Flotten nur als vorgerechnete Tabelle (bis 192)
C_MIN, C_MAX, DEFAULT_C = 1, 3, 2          # Bediener am Knoten; V_MIN > C_MAX · RHO_MAX, damit die Tour immer länger als null ist
RHO_MIN, RHO_MAX, DEFAULT_RHO, RHO_STEP = 50, 95, 90, 5   # nominale Last je Bediener ohne Warten, in Prozent
KT_STEPS = (1, 2, 4, 8, 16, 64)            # Streuung der Tourdauer: Erlang-k (k = 1 exponentiell, k = 64 fast fest); Variationskoeffizient 1/√k
DEFAULT_KT = 4
KS_STEPS = (1, 2, 4, 16)                   # Streuung der Bedienzeit: Erlang-k
DEFAULT_KS = 2
SEED_MAX, DEFAULT_SEED = 999999, 14200
W_MIN, W_MAX, W_STEP, DEFAULT_W = 0.0, 2.0, 0.25, 0.5   # Abfahrtsfenster in Tourdauern (Reiter Abfahrtsfenster, nicht in der Seitenleiste)

# Live-Läufe: wenige feste Seeds (Mittel ± Standardfehler); die vorgerechnete Tabelle nutzt alle 40 Seeds aus fss_messung.SEEDS
LIVE_ANZAHL = 12
LIVE_SYNC_ANZAHL = 8
LIVE_ABSTIMM_ANZAHL = 5
ZEITFENSTER_ANZEIGE = 160                  # Länge des angezeigten Ausschnitts der Schlange (Bedienzeiten)

COLOR_FLOTTE = "#2F6B65"
COLOR_OFFEN = "#c4642c"
COLOR_EXAKT = "#4c78a8"
COLOR_GRAU = "rgba(150,150,150,0.8)"

PRESETS = {
    "Standardfall (Voreinstellung)": {"v": DEFAULT_V, "c": DEFAULT_C, "rho": DEFAULT_RHO, "kt": DEFAULT_KT, "ks": DEFAULT_KS, "seed": DEFAULT_SEED},
    "Kleine Flotte (V = 6)": {"v": 6},
    "Große Flotte (V = 48)": {"v": 48},
    "Fast feste Tour, Morgenwelle": {"rho": 80, "kt": 64},
    "Exponentiell (Engset exakt)": {"v": 12, "kt": 1, "ks": 1},
}
PRESET_HELP = {
    "Standardfall (Voreinstellung)": "24 Fahrzeuge, 2 Bediener, Tour mit Erlang-4-Streuung, Bedienzeit Erlang-2; ohne Warten läge die Last bei 90 %. Alle Werte sind angenommen.",
    "Kleine Flotte (V = 6)": "Sechs Fahrzeuge für zwei Bediener: Wartet ein Fahrzeug, fehlt es sofort. Hier täuscht das offene Modell in der vorgerechneten Reihe (V = 6 bis 192) am stärksten; mit noch weniger Fahrzeugen wird es noch deutlicher.",
    "Große Flotte (V = 48)": "48 Fahrzeuge: Die Rückkopplung wird schwächer, das offene Modell liegt näher an der Flotte.",
    "Fast feste Tour, Morgenwelle": "Tourdauer fast fest (Erlang-64), Last 80 %: Wenn alle Fahrzeuge zugleich starten, zahlt die Flotte die Welle im ersten Zyklus (Reiter Morgenwelle).",
    "Exponentiell (Engset exakt)": "12 Fahrzeuge mit exponentieller Tour und Bedienzeit: Für diesen Fall gibt es eine exakte Lösung, die App zeigt sie neben dem Lauf.",
}
