"""Rigorous interval arithmetic with mpmath.iv."""
from __future__ import annotations

import mpmath as mp


def _mpf(value) -> mp.mpf:
    return mp.mpf(str(value))


def iv_point(value) -> mp.iv.mpf:
    return mp.iv.mpf(str(value))


def iv_value_unc(value, uncertainty) -> mp.iv.mpf:
    """Interval [value - uncertainty, value + uncertainty]."""
    center = _mpf(value)
    half = abs(_mpf(uncertainty))
    return mp.iv.mpf([center - half, center + half])


def iv_from_bounds(lo, hi) -> mp.iv.mpf:
    return mp.iv.mpf([_mpf(lo), _mpf(hi)])


def contains(interval: mp.iv.mpf, value) -> bool:
    v = _mpf(value)
    lo, hi = interval.a, interval.b
    return bool(lo <= v <= hi)


def overlaps(a: mp.iv.mpf, b: mp.iv.mpf) -> bool:
    return bool(a.a <= b.b and b.a <= a.b)


def bounds(interval: mp.iv.mpf) -> tuple[float, float]:
    lo, hi = interval.a, interval.b
    return float(lo), float(hi)


def relative_width(interval: mp.iv.mpf) -> float:
    lo, hi = bounds(interval)
    mid = (lo + hi) / 2.0
    if mid == 0:
        return float("inf")
    return abs((hi - lo) / mid)


def midpoint(interval: mp.iv.mpf) -> float:
    lo, hi = bounds(interval)
    return (lo + hi) / 2.0


def sqrt(x: mp.iv.mpf) -> mp.iv.mpf:
    return mp.iv.sqrt(x)


def power(x: mp.iv.mpf, p) -> mp.iv.mpf:
    return x ** p


def is_positive(x: mp.iv.mpf) -> bool:
    return bool(x.a > 0)


def is_negative(x: mp.iv.mpf) -> bool:
    return bool(x.b < 0)


def contains_zero(x: mp.iv.mpf) -> bool:
    return bool(x.a <= 0 <= x.b)



def iv_planck_units(constants: dict) -> dict:
    """Enclose the Planck units using interval arithmetic from sourced constants.

    constants follows datasets/constants.json: c, h, G, k_B with value/uncertainty.
    """
    c = iv_value_unc(constants["c"]["value"], constants["c"]["uncertainty"])
    h = iv_value_unc(constants["h"]["value"], constants["h"]["uncertainty"])
    G = iv_value_unc(constants["G"]["value"], constants["G"]["uncertainty"])
    kB = iv_value_unc(constants["k_B"]["value"], constants["k_B"]["uncertainty"])
    hbar = h / (2 * mp.iv.pi)
    return {
        "l_P": mp.iv.sqrt(hbar * G / c**3),
        "t_P": mp.iv.sqrt(hbar * G / c**5),
        "m_P": mp.iv.sqrt(hbar * c / G),
        "E_P": mp.iv.sqrt(hbar * c**5 / G),
        "T_P": mp.iv.sqrt(hbar * c**5 / G) / kB,
    }
