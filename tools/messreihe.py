"""Bau-Messreihe der Demo: rechnet alle Zahlen der README und der vorgerechneten Tabellen mit den FRISCHEN Seeds 14200 bis 14239 (Abstimmung 14240 bis 14249)
und schreibt `precomputed.json`. Aufruf (aus dem Demo-Ordner):  python tools/messreihe.py   (dauert einige Minuten, kein Teil der Tests).

Die Hypothesen und Schwellen standen vorab in netz-planung/HYPOTHESEN.md und HYPOTHESEN-2.md (Nachtrag für Stück 3)."""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fss_messung as M  # noqa: E402

C, RHO0, KT, KS = 2, 0.9, 4, 2
VS = (6, 12, 24, 48, 96, 192)


def main(ziel: Path) -> dict:
    t0 = time.time()
    d: dict = {"meta": {"seeds": [M.SEEDS[0], M.SEEDS[-1]], "abstimm_seeds": [M.ABSTIMM_SEEDS[0], M.ABSTIMM_SEEDS[-1]], "c": C, "rho0": RHO0, "kt": KT, "ks": KS,
                        "zyklen": M.ZYKLEN, "warm": M.WARM, "n_offen": M.N_OFFEN, "warm_offen": M.WARM_OFFEN}}
    d["gegenprobe"] = [M.engset_probe(V) for V in (6, 12, 24)]
    print("Engset", round(time.time() - t0), "s", flush=True)
    d["zensur"] = M.zensur_probe()
    d["tabelle"] = [M.vergleich_offen(V, C, RHO0, KT, KS) for V in VS]
    print("Tabelle", round(time.time() - t0), "s", flush=True)
    d["synchron"] = [M.synchron_probe(24, C, 0.8, kt, KS) for kt in (2, 16, 64)]
    d["bedienung"] = []
    for ks in (2, 16, 64):
        f = M.flotte(24, C, 0.8, 64, ks, M.SEEDS, zyklen=M.SYNC_ZYKLEN, warm=M.SYNC_WARM)
        d["bedienung"].append({"ks": ks, "dauer": f["wait"]})
    d["welle_verlauf"] = []
    for kt in (2, 16, 64):
        # 40 Zyklen gerechnet, die ersten 8 gezeigt: In den letzten Zyklen eines kurzen Laufs schrumpft die Flotte (Rechtszensierung), die Wartezeit je Zyklus fiele dort ab.
        m, se = M.zyklus_tabelle(24, C, 0.8, kt, KS, 40, M.SEEDS, True)
        d["welle_verlauf"].append({"kt": kt, "zyklus": [[float(a), float(b)] for a, b in list(zip(m, se))[:8]]})
    print("Synchron", round(time.time() - t0), "s", flush=True)
    d["fenster_a"] = []
    tm = (24 / (RHO0 * C)) - 1.0
    for kt in (4, 16, 64):
        sigma = tm / math.sqrt(kt)
        for r in (0.5, 1, 2, 4, 8):
            z = M.fenster_vergleich(24, C, RHO0, kt, KS, r * sigma)
            z["r"] = r
            d["fenster_a"].append(z)
            print("Fenster A", kt, r, round(z["U_rel"] * 100), "%", round(time.time() - t0), "s", flush=True)
    d["fenster_b"] = [M.fenster_vergleich(24, C, RHO0, 4, KS, W) for W in (1, 2, 4, 8, 16)]
    print("Fenster B", round(time.time() - t0), "s", flush=True)
    ziel.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")  # erst die Messdaten sichern, dann urteilen
    d["urteile"] = M.urteile(d)
    ziel.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(__file__).resolve().parent.parent / "precomputed.json"
    res = main(out)
    for u in res["urteile"]:
        print(f"{u['name']}: {'bestätigt' if u['bestaetigt'] else 'WIDERLEGT'} – {u['text']}")
