import pytest

from ml.src.cleaning import parse_area, parse_bhk


def test_parse_area_range_and_units():
    assert parse_area("2100 - 2850")[0] == 2475
    assert parse_area("34.46Sq. Meter")[0] == pytest.approx(370.94, abs=0.1)
    assert parse_area("100 sq yd")[0] == 900


def test_parse_bhk():
    assert parse_bhk("2 BHK") == 2
    assert parse_bhk("4 Bedroom") == 4
    assert parse_bhk("Three RK") == 3
