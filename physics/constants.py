"""Load sourced physical constants from datasets/constants.json."""
from __future__ import annotations

import json
from pathlib import Path


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
CONSTANTS_PATH = ROOT / "datasets" / "constants.json"


def load_dataset(path: str | Path | None = None) -> dict:
    p = Path(path) if path else CONSTANTS_PATH
    if p.is_symlink():
        raise ValueError(f"refusing to read symlink: {p.name}")
    if not p.exists():
        raise ValueError(f"constants dataset missing: {p}")
    if not p.is_file():
        raise ValueError(f"constants dataset is not a regular file: {p}")
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read constants dataset {p.name}: {exc}") from exc
    try:
        data = json.loads(text, parse_constant=_reject_constant)
    except ValueError as exc:
        raise ValueError(f"invalid constants dataset {p.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"constants dataset {p.name} must contain a JSON object")
    return data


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
