"""Tabellenzeilen der README aus `precomputed.json` (Dezimalkomma). `tests/test_claims.py` prüft, dass jede dieser Zeilen wörtlich in der README steht.
Aufruf:  python tools/readme_tabellen.py <block>   (haupt, gegenprobe, zensur, synchron, welle, bedienung, fenster_a, fenster_b)"""
import json
import sys
from pathlib import Path

DATEI = Path(__file__).resolve().parent.parent / "precomputed.json"


def k(x: float, n: int = 2, vz: bool = False) -> str:
    x = round(x, n)
    x = 0.0 if x == 0 else x  # kein „-0,00“
    return f"{x:{'+' if vz else ''}.{n}f}".replace(".", ",")


def pm(t, n: int = 2) -> str:
    return f"{k(t[0], n)} ± {k(t[1], n)}"


def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def haupt(d) -> list[str]:
    return [f"| {r['V']} | {k(r['durchsatz'][0], 3)} | {k(r['auslastung'])} | {pm(r['wait_flotte'])} | {pm(r['wait_offen'])} | {pm(r['verhaeltnis'])} |" for r in d["tabelle"]]


def gegenprobe(d) -> list[str]:
    return [f"| {r['V']} | {pm(r['wait'], 3)} | {k(r['wait_exakt'], 3)} | {k(r['abstand_wait'], 1)} | {pm(r['durchsatz'], 3)} | {k(r['durchsatz_exakt'], 3)} | {k(r['abstand_durchsatz'], 1)} |"
            for r in d["gegenprobe"]]


def zensur(d) -> list[str]:
    z = d["zensur"]
    return [f"| im Zeitfenster (richtig) | {pm(z['fenster'], 3)} | {k(z['abstand_fenster'], 1, True)} |",
            f"| nach fester Zyklenzahl (Zyklen 31 bis 360, rechtszensiert) | {pm(z['zyklen'], 3)} | {k(z['abstand_zyklen'], 1, True)} |"]


def synchron(d) -> list[str]:
    return [f"| Erlang-{r['kt']} | {pm(r['z1'])} | {pm(r['z2'])} | {pm(r['dauer'])} | {k(r['r1'])} | {k(r['r2'])} |" for r in d["synchron"]]


def welle(d) -> list[str]:
    return [f"| Erlang-{w['kt']} | " + " | ".join(k(m) for m, _ in w["zyklus"]) + " |" for w in d["welle_verlauf"]]


def bedienung(d) -> list[str]:
    return [f"| Erlang-{r['ks']} | {pm(r['dauer'])} |" for r in d["bedienung"]]


def fenster_a(d) -> list[str]:
    out = []
    for z in sorted(d["fenster_a"], key=lambda z: (z["kt"], z["r"])):
        out.append(f"| Erlang-{z['kt']} | {k(z['r'], 1)} | {k(z['W'], 1)} | {k(z['durchsatz_fenster'][0], 3)} | {k(z['wait_fenster'][0])} | {k(z['wait_sofort'][0])} | "
                   f"{k(z['U'], 3, True)} ± {k(z['U_se'], 3)} ({k(100 * z['U_rel'], 0, True)} %) | {'ja' if z['wirkung'] else 'nein'} |")
    return out


def fenster_b(d) -> list[str]:
    return [f"| {z['W']:g} | {k(z['durchsatz_fenster'][0], 3)} | {k(z['wait_fenster'][0])} | {k(z['wait_sofort'][0])} | {k(z['U'], 3, True)} ± {k(z['U_se'], 3)} ({k(100 * z['U_rel'], 0, True)} %) | {'ja' if z['wirkung'] else 'nein'} |"
            for z in d["fenster_b"]]


BLOECKE = {f.__name__: f for f in (haupt, gegenprobe, zensur, synchron, welle, bedienung, fenster_a, fenster_b)}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(BLOECKE[sys.argv[1]](daten())))
