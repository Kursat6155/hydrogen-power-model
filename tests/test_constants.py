import pytest

from h2power import constants as c


def test_fundamental_constants():
    assert c.FARADAY_C_PER_MOL == pytest.approx(96485.33212)
    assert c.GAS_CONSTANT_J_PER_MOL_K == pytest.approx(8.314462618)
    assert c.H2_MOLAR_MASS_G_PER_MOL == pytest.approx(2.01588)
    assert c.H2_MOLAR_MASS_KG_PER_MOL == pytest.approx(0.00201588)


def test_heating_values_and_voltages():
    assert c.HHV_MJ_PER_KG == pytest.approx(141.88)
    assert c.LHV_MJ_PER_KG == pytest.approx(119.96)
    assert c.HHV_KWH_PER_KG == pytest.approx(141.88 / 3.6, abs=0.01)
    assert c.LHV_KWH_PER_KG == pytest.approx(119.96 / 3.6, abs=0.01)
    assert c.THERMONEUTRAL_VOLTAGE_V == pytest.approx(1.481)
    assert c.REVERSIBLE_VOLTAGE_25C_V == pytest.approx(1.229)
    assert c.LHV_THERMONEUTRAL_VOLTAGE_V == pytest.approx(1.253, abs=0.001)
    assert c.LHV_THERMONEUTRAL_VOLTAGE_V > c.REVERSIBLE_VOLTAGE_25C_V
    assert c.LHV_THERMONEUTRAL_VOLTAGE_V < c.THERMONEUTRAL_VOLTAGE_V
