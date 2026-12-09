"""Core water-level classification and validation logic for Urban Flood Early Warning."""

import math
from typing import Any, Dict, Optional

VALIDATION_ERROR_MSG = (
    "Input error handled: Please enter a valid non-negative number in cm"
)

STATUS_MESSAGES = {
    "SAFE": "Normal condition: Underpass clear",
    "CAUTION": "Warning: Water accumulating, monitor closely",
    "DANGER": "ALERT: Close the underpass and warn road users!",
}


def validate_water_level(raw_value: Any) -> float:
    """Validate and parse a water level input into a non-negative float (cm).

    Raises ValueError with VALIDATION_ERROR_MSG for empty, non-numeric, NaN/Inf,
    boolean, or negative inputs.
    """
    if raw_value is None or isinstance(raw_value, bool):
        raise ValueError(VALIDATION_ERROR_MSG)

    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            raise ValueError(VALIDATION_ERROR_MSG)
        try:
            level = float(stripped)
        except ValueError as exc:
            raise ValueError(VALIDATION_ERROR_MSG) from exc
    elif isinstance(raw_value, (int, float)):
        level = float(raw_value)
    else:
        raise ValueError(VALIDATION_ERROR_MSG)

    if math.isnan(level) or math.isinf(level) or level < 0:
        raise ValueError(VALIDATION_ERROR_MSG)

    return level


def classify_water_level(level_cm: Any) -> str:
    """Classify water level (cm) into SAFE, CAUTION, or DANGER.

    Thresholds:
      - < 10 cm      -> "SAFE"
      - 10 to 24.9   -> "CAUTION"
      - >= 25 cm     -> "DANGER"
    """
    level = validate_water_level(level_cm)

    if level < 10:
        return "SAFE"
    elif level < 25:
        return "CAUTION"
    else:
        return "DANGER"


def evaluate_reading(raw_value: Any) -> Dict[str, Any]:
    """Validate, classify, and build a structured response for a reading."""
    try:
        level = validate_water_level(raw_value)
        status = classify_water_level(level)
        alert_triggered = status == "DANGER"
        return {
            "valid": True,
            "level_cm": round(level, 2),
            "status": status,
            "message": STATUS_MESSAGES[status],
            "alert_triggered": alert_triggered,
            "error": None,
        }
    except ValueError as exc:
        return {
            "valid": False,
            "level_cm": None,
            "status": "ERROR",
            "message": str(exc),
            "alert_triggered": False,
            "error": str(exc),
        }
