"""Pytest unit tests for Urban Flood Early Warning classifier."""

import pytest

from classifier import (
    VALIDATION_ERROR_MSG,
    classify_water_level,
    evaluate_reading,
)


def test_safe_level():
    assert classify_water_level(5) == "SAFE"


def test_caution_level():
    assert classify_water_level(15) == "CAUTION"


def test_danger_level():
    assert classify_water_level(30) == "DANGER"


@pytest.mark.parametrize("bad_input", ["invalid", "abc", "", "   ", -5, None, True])
def test_invalid_inputs_raise_validation_error(bad_input):
    with pytest.raises(ValueError, match=VALIDATION_ERROR_MSG):
        classify_water_level(bad_input)


def test_evaluate_reading_responses():
    safe_res = evaluate_reading("5")
    assert safe_res["valid"] is True
    assert safe_res["status"] == "SAFE"
    assert safe_res["alert_triggered"] is False

    caution_res = evaluate_reading("15")
    assert caution_res["valid"] is True
    assert caution_res["status"] == "CAUTION"
    assert caution_res["alert_triggered"] is False

    danger_res = evaluate_reading("30")
    assert danger_res["valid"] is True
    assert danger_res["status"] == "DANGER"
    assert danger_res["alert_triggered"] is True

    invalid_res = evaluate_reading("invalid")
    assert invalid_res["valid"] is False
    assert invalid_res["error"] == VALIDATION_ERROR_MSG
