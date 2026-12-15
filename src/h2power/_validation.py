"""Internal input-validation helpers for :mod:`h2power`."""

from __future__ import annotations

import math


def _check_finite(name: str, value: float) -> float:
    """Return ``value`` as a float, raising ``ValueError`` if it is not finite."""
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a real number, not bool")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be a real number") from exc
    if not math.isfinite(numeric):
        raise ValueError(f"{name} must be finite, got {numeric!r}")
    return numeric


def ensure_positive(name: str, value: float) -> float:
    """Validate that ``value`` is finite and strictly greater than zero."""
    numeric = _check_finite(name, value)
    if numeric <= 0.0:
        raise ValueError(f"{name} must be > 0, got {numeric!r}")
    return numeric


def ensure_non_negative(name: str, value: float) -> float:
    """Validate that ``value`` is finite and greater than or equal to zero."""
    numeric = _check_finite(name, value)
    if numeric < 0.0:
        raise ValueError(f"{name} must be >= 0, got {numeric!r}")
    return numeric


def ensure_fraction(name: str, value: float, *, allow_zero: bool = True) -> float:
    """Validate that ``value`` lies in (0, 1] or [0, 1] when ``allow_zero`` is true."""
    numeric = _check_finite(name, value)
    lower = 0.0 if allow_zero else 0.0
    if allow_zero:
        if numeric < 0.0 or numeric > 1.0:
            raise ValueError(f"{name} must be in [0, 1], got {numeric!r}")
    elif numeric <= lower or numeric > 1.0:
        raise ValueError(f"{name} must be in (0, 1], got {numeric!r}")
    return numeric


def ensure_positive_int(name: str, value: int) -> int:
    """Validate that ``value`` is a positive integer (booleans are rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be > 0, got {value!r}")
    return value
