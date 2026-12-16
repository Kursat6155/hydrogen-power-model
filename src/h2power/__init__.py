"""h2power: a transparent, educational model of electricity from hydrogen.

Modules cover an electrolyser, PEM fuel cell, hydrogen compression/storage,
power-to-H2-to-power chain efficiency, and simple LCOH economics. Every
default parameter is documented in ``ASSUMPTIONS.md``.
"""

from . import chain, constants, economics, electrolyser, fuel_cell, solar_h2, storage

__version__ = "0.2.0"

__all__ = [
    "chain",
    "constants",
    "economics",
    "electrolyser",
    "fuel_cell",
    "solar_h2",
    "storage",
    "__version__",
]
