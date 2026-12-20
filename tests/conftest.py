"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fss_algorithm as A  # noqa: E402


def feste_flotte(V: int, Z: int, tour: float, bed: float, start: float = 0.0) -> A.Zug:
    """Flotte ohne Zufall: jede Tour dauert `tour`, jede Bedienung `bed`, alle starten zur Zeit `start`."""
    return A.Zug(np.full((V, Z), float(tour)), np.full((V, Z), float(bed)), np.full(V, float(start)))


@pytest.fixture
def mini():
    """Mini-Instanz von Hand (PLAN-03): c = 1, Bedienzeit 1 fest, Tour 1 fest, V = 2, 6 Zyklen, beide starten bei 0.
    Beide kommen bei 1 an: das erste wird 1 bis 2 bedient, das zweite wartet 1 (bedient 2 bis 3). Danach nie wieder Warten."""
    return feste_flotte(2, 6, 1.0, 1.0)
