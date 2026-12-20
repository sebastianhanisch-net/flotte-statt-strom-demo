"""Die Zufallsquelle `fss_zufall.py` ist eine wörtliche Kopie von `tk_zufall.py` (kai-gesamt-demo): Prüfsumme und, wo der Nachbarordner vorhanden ist, Vergleich.

Warum eine Kopie mit Prüfsumme: Die Rechenfunktionen (ln, exp, cos nur aus Grundrechenarten) sind plattformfest; eine stille Änderung würde alle Zahlen der README
verschieben. Wer die Datei ändern muss, ändert die Quelle und kopiert neu."""

import hashlib
from pathlib import Path

import pytest

import fss_zufall as z

ROOT = Path(__file__).resolve().parent.parent
SHA256 = "fcecb9432a68301e6251eb9aaa41041215e9a42d2e6faf6342d3b2a8dea48cd2"


def test_pruefsumme_der_kopie():
    assert hashlib.sha256((ROOT / "fss_zufall.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest() == SHA256  # Zeilenenden: Windows-Checkout mit CRLF


def test_kopie_gleich_quelle_wo_vorhanden():
    quelle = ROOT.parent / "kai-gesamt-demo" / "tk_zufall.py"
    if not quelle.exists():
        pytest.skip("kai-gesamt-demo liegt nicht neben der Demo (CI)")
    assert quelle.read_bytes().replace(b"\r\n", b"\n") == (ROOT / "fss_zufall.py").read_bytes().replace(b"\r\n", b"\n")


def test_splitmix64_erste_ausgabe_gegen_den_bekannten_wert():
    """Bekannter Wert der Referenzimplementierung (Vigna): erste Ausgabe von SplitMix64 mit Zustand 0 ist 0xe220a8397b1dcdaf."""
    assert z.splitmix_erste(0) == 0xE220A8397B1DCDAF


def test_ln_gegen_math_log_auf_einem_gitter():
    import math

    xs = [i / 1000.0 for i in range(1, 1000)] + [1e-9, 0.5, 2.0, 123.456]
    for x in xs:
        assert abs(float(z.ln(x)) - math.log(x)) <= 2e-15 * max(1.0, abs(math.log(x)))
