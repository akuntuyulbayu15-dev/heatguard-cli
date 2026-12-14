"""Core heat-index calculations and guidance for HeatGuard.

Stdlib only. No network access, no file I/O, no dynamic code execution.

Heat index follows the NOAA / National Weather Service formulation:
the Rothfusz (1990) regression, with the low- and high-humidity
adjustments published by NOAA, and the simple Steadman approximation
for conditions where the averaged result is below 80 F.

Reference: NOAA Weather Prediction Center, "The Heat Index Equation"
https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml

This module provides general guidance only. It is not medical advice.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

# Validated input ranges. Values outside these are rejected rather than
# extrapolated, because the regression is not meaningful far outside
# the conditions it was fitted for.
TEMP_C_MIN = -20.0
TEMP_C_MAX = 60.0
HUMIDITY_MIN = 0.0
HUMIDITY_MAX = 100.0

ACTIVITIES = ("light", "moderate", "heavy")

DISCLAIMER = (
    "Guidance only - not medical advice. Heat illness can develop "
    "quickly and affects people differently. When in doubt, stop, "
    "move to shade or a cool place, and seek medical help."
)

EMERGENCY_SYMPTOMS = (
    "confusion or slurred speech",
    "fainting or loss of consciousness",
    "seizures",
    "hot, red skin that may be dry or damp",
    "rapid, strong pulse",
    "nausea or vomiting",
    "chest pain or difficulty breathing",
    "body temperature that feels very high",
)

EMERGENCY_ACTION = (
    "If any emergency symptom is present, call your local emergency "
    "number immediately, move the person to a cool place, and cool "
    "them rapidly (for example with wet cloths or a cool bath) while "
    "waiting for help. Do not give fluids to someone who is confused, "
    "vomiting, or unconscious."
)


def c_to_f(temp_c: float) -> float:
    """Convert Celsius to Fahrenheit."""
    return temp_c * 9.0 / 5.0 + 32.0


def f_to_c(temp_f: float) -> float:
    """Convert Fahrenheit to Celsius."""
    return (temp_f - 32.0) * 5.0 / 9.0


def validate_inputs(temp_c: float, humidity: float, activity: str) -> None:
    """Raise ValueError if any input is outside its accepted range."""
    # bool is a subclass of int; reject it explicitly so True is not
    # silently treated as 1 degree / 1 percent.
    if isinstance(temp_c, bool) or not isinstance(temp_c, (int, float)):
        raise ValueError(f"temperature must be a number, got {temp_c!r}")
    if isinstance(humidity, bool) or not isinstance(humidity, (int, float)):
        raise ValueError(f"humidity must be a number, got {humidity!r}")
    if not math.isfinite(temp_c):
        raise ValueError("temperature must be a finite number")
    if not math.isfinite(humidity):
        raise ValueError("humidity must be a finite number")
    if not TEMP_C_MIN <= temp_c <= TEMP_C_MAX:
        raise ValueError(
            f"temperature {temp_c} C is outside the supported range "
            f"{TEMP_C_MIN:g} to {TEMP_C_MAX:g} C"
        )
    if not HUMIDITY_MIN <= humidity <= HUMIDITY_MAX:
        raise ValueError(
            f"humidity {humidity}% is outside the supported range "
            f"{HUMIDITY_MIN:g} to {HUMIDITY_MAX:g}%"
        )
    if activity not in ACTIVITIES:
        raise ValueError(
            f"activity must be one of {', '.join(ACTIVITIES)}, got {activity!r}"
        )


def heat_index_f(temp_f: float, humidity: float) -> float:
    """Heat index in Fahrenheit for a temperature in F and RH in %.

    Implements the NOAA formulation: simple approximation first; if the
    average of that approximation and the air temperature is at least
    80 F, the Rothfusz regression is used, with NOAA's low-humidity
    and high-humidity adjustments.
    """
    if not math.isfinite(temp_f) or not math.isfinite(humidity):
        raise ValueError("temperature and humidity must be finite numbers")
    if not HUMIDITY_MIN <= humidity <= HUMIDITY_MAX:
        raise ValueError(
            f"humidity {humidity}% is outside the supported range "
            f"{HUMIDITY_MIN:g} to {HUMIDITY_MAX:g}%"
        )

    simple = 0.5 * (temp_f + 61.0 + ((temp_f - 68.0) * 1.2) + (humidity * 0.094))
    if (simple + temp_f) / 2.0 < 80.0:
        return (simple + temp_f) / 2.0

    t = temp_f
    r = humidity
    index = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * r
        - 0.22475541 * t * r
        - 0.00683783 * t * t
        - 0.05481717 * r * r
        + 0.00122874 * t * t * r
        + 0.00085282 * t * r * r
        - 0.00000199 * t * t * r * r
    )

    # NOAA adjustments.
    if r < 13.0 and 80.0 <= t <= 112.0:
        # Low humidity: dry air feels slightly cooler than the
        # regression predicts.
        index -= ((13.0 - r) / 4.0) * math.sqrt((17.0 - abs(t - 95.0)) / 17.0)
    elif r > 85.0 and 80.0 <= t <= 87.0:
        # High humidity at moderate temperatures feels hotter.
        index += ((r - 85.0) / 10.0) * ((87.0 - t) / 5.0)

    return index


def heat_index_c(temp_c: float, humidity: float) -> float:
    """Heat index in Celsius for a temperature in C and RH in %."""
    validate_inputs(temp_c, humidity, "light")
    return f_to_c(heat_index_f(c_to_f(temp_c), humidity))


@dataclass(frozen=True)
class RiskCategory:
    """A NOAA heat-index risk band."""

    key: str
    label: str
    description: str


# NOAA bands, by heat index in Fahrenheit:
#   < 80 low, 80-90 caution, 90-103 extreme caution,
#   103-124 danger, >= 125 extreme danger.
_CATEGORIES = (
    RiskCategory(
        "low",
        "Low",
        "Heat stress is unlikely for most people; normal precautions apply.",
    ),
    RiskCategory(
        "caution",
        "Caution",
        "Fatigue is possible with prolonged exposure and activity.",
    ),
    RiskCategory(
        "extreme_caution",
        "Extreme Caution",
        "Heat cramps and heat exhaustion are possible with prolonged "
        "exposure and activity.",
    ),
    RiskCategory(
        "danger",
        "Danger",
        "Heat cramps and heat exhaustion are likely; heat stroke is "
        "possible with prolonged exposure and activity.",
    ),
    RiskCategory(
        "extreme_danger",
        "Extreme Danger",
        "Heat stroke is highly likely with continued exposure.",
    ),
)


def risk_category(heat_index_f_value: float) -> RiskCategory:
    """Return the NOAA risk category for a heat index in Fahrenheit."""
    if not math.isfinite(heat_index_f_value):
        raise ValueError("heat index must be a finite number")
    if heat_index_f_value < 80.0:
        return _CATEGORIES[0]
    if heat_index_f_value < 90.0:
        return _CATEGORIES[1]
    if heat_index_f_value < 103.0:
        return _CATEGORIES[2]
    if heat_index_f_value < 125.0:
        return _CATEGORIES[3]
    return _CATEGORIES[4]


# Work/rest guidance: minutes of work per hour, by category then activity.
# The remainder of the hour is rest in shade or a cool place. These are
# conservative general-guidance values in the spirit of OSHA/NIOSH heat
# guidance; they do not replace an employer's heat-illness plan or
# medical advice. 0 means: avoid outdoor exertion.
_WORK_MINUTES = {
    "low": {"light": 60, "moderate": 60, "heavy": 55},
    "caution": {"light": 50, "moderate": 45, "heavy": 40},
    "extreme_caution": {"light": 45, "moderate": 40, "heavy": 30},
    "danger": {"light": 30, "moderate": 25, "heavy": 15},
    "extreme_danger": {"light": 0, "moderate": 0, "heavy": 0},
}

# Suggested fluid intake in millilitres per hour while working in the
# heat, by category then activity. Capped at 1000 ml/hour: drinking far
# more than that can itself be dangerous. Electrolytes matter when
# sweating heavily for more than about two hours.
_HYDRATION_ML_PER_HOUR = {
    "low": {"light": 400, "moderate": 600, "heavy": 800},
    "caution": {"light": 500, "moderate": 750, "heavy": 1000},
    "extreme_caution": {"light": 600, "moderate": 900, "heavy": 1000},
    "danger": {"light": 750, "moderate": 1000, "heavy": 1000},
    "extreme_danger": {"light": 1000, "moderate": 1000, "heavy": 1000},
}

# People who are not yet acclimatized to the heat get shorter work
# periods: shift this many minutes per hour from work to rest.
_UNACCLIMATIZED_WORK_REDUCTION = 10


@dataclass(frozen=True)
class Guidance:
    """Work/rest and hydration guidance for one set of conditions."""

    work_minutes_per_hour: int
    rest_minutes_per_hour: int
    hydration_ml_per_hour: int
    notes: tuple[str, ...]


def guidance_for(
    category_key: str, activity: str, acclimatized: bool = True
) -> Guidance:
    """Return work/rest + hydration guidance for a risk category."""
    if category_key not in _WORK_MINUTES:
        raise ValueError(f"unknown risk category {category_key!r}")
    if activity not in ACTIVITIES:
        raise ValueError(
            f"activity must be one of {', '.join(ACTIVITIES)}, got {activity!r}"
        )

    work = _WORK_MINUTES[category_key][activity]
    notes: list[str] = []

    if category_key == "extreme_danger":
        notes.append(
            "Avoid outdoor exertion. Reschedule work or study outdoors "
            "to a cooler time of day if at all possible."
        )
    elif category_key == "danger":
        notes.append(
            "Keep exertion short, rest in shade or a cool place, and "
            "watch each other for symptoms."
        )

    if not acclimatized and work > 0:
        work = max(0, work - _UNACCLIMATIZED_WORK_REDUCTION)
        notes.append(
            "Not acclimatized: work periods are shortened. Build up "
            "exposure gradually over 1-2 weeks and take extra rest "
            "during the first days in the heat."
        )
    elif not acclimatized:
        notes.append(
            "Not acclimatized: build up exposure gradually over 1-2 "
            "weeks once conditions allow outdoor activity again."
        )

    hydration = _HYDRATION_ML_PER_HOUR[category_key][activity]
    notes.append(
        "Drink small amounts often; do not wait until you are very "
        "thirsty. Do not drink more than about 1000 ml per hour."
    )
    if activity == "heavy" or category_key in ("danger", "extreme_danger"):
        notes.append(
            "If sweating heavily for more than about two hours, include "
            "electrolytes (for example a sports drink or salty snack) "
            "as well as water."
        )
    notes.append(
        "Wear light, loose clothing, use shade, and never work alone "
        "in extreme heat without someone able to check on you."
    )

    return Guidance(
        work_minutes_per_hour=work,
        rest_minutes_per_hour=60 - work,
        hydration_ml_per_hour=hydration,
        notes=tuple(notes),
    )


@dataclass(frozen=True)
class Assessment:
    """A complete heat-stress assessment for one set of conditions."""

    temp_c: float
    temp_f: float
    humidity: float
    activity: str
    acclimatized: bool
    heat_index_c: float
    heat_index_f: float
    category: str
    category_label: str
    category_description: str
    work_minutes_per_hour: int
    rest_minutes_per_hour: int
    hydration_ml_per_hour: int
    notes: tuple[str, ...]
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        """Return a JSON-serializable dict with rounded display values."""
        data = asdict(self)
        for key in ("temp_c", "temp_f", "humidity", "heat_index_c", "heat_index_f"):
            data[key] = round(float(data[key]), 1)
        data["notes"] = list(self.notes)
        data["emergency_symptoms"] = list(EMERGENCY_SYMPTOMS)
        data["emergency_action"] = EMERGENCY_ACTION
        return data


def assess(
    temp_c: float,
    humidity: float,
    activity: str = "moderate",
    acclimatized: bool = True,
) -> Assessment:
    """Assess heat stress for the given conditions.

    Raises ValueError for out-of-range or invalid inputs.
    """
    validate_inputs(temp_c, humidity, activity)
    if not isinstance(acclimatized, bool):
        raise ValueError(f"acclimatized must be true or false, got {acclimatized!r}")

    temp_f = c_to_f(temp_c)
    index_f = heat_index_f(temp_f, humidity)
    category = risk_category(index_f)
    guidance = guidance_for(category.key, activity, acclimatized)

    return Assessment(
        temp_c=float(temp_c),
        temp_f=temp_f,
        humidity=float(humidity),
        activity=activity,
        acclimatized=acclimatized,
        heat_index_c=f_to_c(index_f),
        heat_index_f=index_f,
        category=category.key,
        category_label=category.label,
        category_description=category.description,
        work_minutes_per_hour=guidance.work_minutes_per_hour,
        rest_minutes_per_hour=guidance.rest_minutes_per_hour,
        hydration_ml_per_hour=guidance.hydration_ml_per_hour,
        notes=guidance.notes,
    )
