import math

import pytest

from h2power.constants import GAS_CONSTANT_J_PER_MOL_K
from h2power.storage import (
    compression_energy_kwh,
    compression_work_with_efficiency_j,
    isothermal_compression_work_j,
    usable_stored_energy_kwh,
)


def test_isothermal_compression_work_reference():
    # 1 mol H2 compressed isothermally at 298.15 K from 1 bar to 200 bar.
    expected = 1.0 * GAS_CONSTANT_J_PER_MOL_K * 298.15 * math.log(200.0)
    work = isothermal_compression_work_j(1.0, 298.15, 1.0e5, 2.0e7)
    assert work == pytest.approx(expected, rel=1e-12)
    assert work == pytest.approx(13134.1, rel=1e-4)


def test_compression_work_scaling_and_zero_pressure_change():
    assert isothermal_compression_work_j(2.0, 298.15, 1.0e5, 2.0e7) == pytest.approx(
        2.0 * isothermal_compression_work_j(1.0, 298.15, 1.0e5, 2.0e7)
    )
    assert isothermal_compression_work_j(1.0, 298.15, 5.0e5, 5.0e5) == 0.0


def test_compression_work_with_efficiency():
    ideal = isothermal_compression_work_j(1.0, 298.15, 1.0e5, 2.0e7)
    assert compression_work_with_efficiency_j(1.0, 298.15, 1.0e5, 2.0e7, 0.5) == (
        pytest.approx(2.0 * ideal)
    )
    assert compression_work_with_efficiency_j(1.0, 298.15, 1.0e5, 2.0e7, 1.0) == (
        pytest.approx(ideal)
    )
    assert compression_energy_kwh(1.0, 298.15, 1.0e5, 2.0e7, 0.75) == pytest.approx(
        ideal / 0.75 / 3_600_000.0
    )


def test_usable_stored_energy():
    assert usable_stored_energy_kwh(1.0) == pytest.approx(33.33)
    assert usable_stored_energy_kwh(1.0, usable_fraction=0.9) == pytest.approx(29.997)
    assert usable_stored_energy_kwh(2.0, basis="HHV") == pytest.approx(78.82)
    assert usable_stored_energy_kwh(0.0) == 0.0


def test_storage_input_validation():
    with pytest.raises(ValueError):
        isothermal_compression_work_j(-1.0, 298.15, 1.0e5, 2.0e7)
    with pytest.raises(ValueError):
        isothermal_compression_work_j(1.0, 0.0, 1.0e5, 2.0e7)
    with pytest.raises(ValueError):
        isothermal_compression_work_j(1.0, 298.15, 0.0, 2.0e7)
    with pytest.raises(ValueError):
        isothermal_compression_work_j(1.0, 298.15, 2.0e7, 1.0e5)
    with pytest.raises(ValueError):
        compression_work_with_efficiency_j(1.0, 298.15, 1.0e5, 2.0e7, 0.0)
    with pytest.raises(ValueError):
        compression_work_with_efficiency_j(1.0, 298.15, 1.0e5, 2.0e7, 1.1)
    with pytest.raises(ValueError):
        usable_stored_energy_kwh(-1.0)
    with pytest.raises(ValueError):
        usable_stored_energy_kwh(1.0, usable_fraction=1.1)
    with pytest.raises(ValueError):
        usable_stored_energy_kwh(1.0, basis="other")
    with pytest.raises(TypeError):
        usable_stored_energy_kwh(1.0, basis=3)  # type: ignore[arg-type]
