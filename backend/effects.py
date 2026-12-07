"""Describe fitted coefficients in their encoded units for the API response."""

import csv
import math
from pathlib import Path


def _number(value: str) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError):
        return None


def _effect_scale(name, encoder):
    increment = 1.0
    if name.startswith("numeric__"):
        field = name.removeprefix("numeric__")
        increment = float(encoder.scales_[encoder.numeric_.index(field)])
        label = "log1p rupiah" if "_idr_" in field else field
        unit = f"1 fitting SD ({increment:.5g}) of {label}"
    elif name.startswith("category__"):
        field, level = name.removeprefix("category__").split("=", 1)
        reference = encoder.category_rules_[field]["reference"]
        unit = (f"Indicator component {field}={level}, 0→1; coding reference: {reference}; "
                "other columns held fixed")
    else:
        field = name.removeprefix("missing__")
        position = list(encoder.indicator_indices_).index(encoder.numeric_.index(field))
        increment = float(encoder.scales_[len(encoder.numeric_) + position])
        unit = (f"1 fitting SD ({increment:.5g}) of missing indicator; "
                "encoded component, not a complete observed-to-missing profile change")
    return {"comparison_scope": "encoded_component", "raw_increment": increment, "unit": unit}


def cox_effects(path: Path, encoder, profile) -> list[dict]:
    active = dict(zip(encoder.names_, profile.toarray()[0] != 0))
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return [
            {
                "feature": row["encoded_feature"],
                "coefficient": _number(row["coefficient"]),
                "ratio": _number(row["ratio"]),
                "ratio_type": "hazard_ratio",
                **_effect_scale(row["encoded_feature"], encoder),
                "lower": _number(row["ratio_ci_lower"]),
                "upper": _number(row["ratio_ci_upper"]),
                "uncertainty": row["uncertainty"],
                "active": bool(active.get(row["encoded_feature"])),
            }
            for row in csv.DictReader(stream)
        ]


def aft_effects(encoder, coefficients, profile) -> list[dict]:
    import numpy as np

    return [
        {
            "feature": name,
            "coefficient": float(coefficient),
            "ratio": float(np.exp(coefficient)),
            "ratio_type": "time_ratio",
            **_effect_scale(name, encoder),
            "lower": None,
            "upper": None,
            "active": bool(profile[0, index]),
            "uncertainty": "Unavailable",
        }
        for index, (name, coefficient) in enumerate(zip(encoder.names_, coefficients))
    ]
