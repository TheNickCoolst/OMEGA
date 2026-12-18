"""Load sourced physical constants from datasets/constants.json."""
from __future__ import annotations

import json
from pathlib import Path

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
CONSTANTS_PATH = ROOT / "datasets" / "constants.json"


def load_dataset(path: str | Path | None = None) -> dict:
    p = Path(path) if path else CONSTANTS_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def hp_constants(dps: int = 60) -> dict:
    """Return constants as high-precision mpmath numbers (hbar derived as h/2pi)."""
    mp.mp.dps = max(int(dps), 60)
    data = load_dataset()
    c = data["constants"]
    h = mp.mpf(str(c["h"]["value"]))
    return {
        "c": mp.mpf(str(c["c"]["value"])),
        "h": h,
        "hbar": h / (2 * mp.pi),
        "G": mp.mpf(str(c["G"]["value"])),
        "G_unc": mp.mpf(str(c["G"]["uncertainty"])),
        "k_B": mp.mpf(str(c["k_B"]["value"])),
        "e": mp.mpf(str(c["e"]["value"])),
        "alpha": mp.mpf(str(c["alpha"]["value"])),
        "alpha_inv": mp.mpf(str(c["alpha_inv"]["value"])),
        "GM_sun": mp.mpf(str(c["GM_sun"]["value"])),
    }
