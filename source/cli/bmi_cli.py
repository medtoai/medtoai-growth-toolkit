"""CLI for WHO Adult BMI analysis."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from source.core.bmi import analyze_bmi
from source.core.errors import ValidationError
from source.i18n import format_bmi_result, format_error, parse_float


def read_float(prompt: str, field_key: str, lang: str = "EN") -> float:
    while True:
        raw = input(prompt)
        try:
            return parse_float(raw, field_key, lang)
        except ValidationError as exc:
            print(f"❌ {format_error(exc, lang)}")


def main(lang: str = "EN") -> None:
    print("WHO Adult BMI Calculator")
    print("------------------------")

    height_cm = read_float("Height (cm): ", "field_height", lang)
    weight_kg = read_float("Weight (kg): ", "field_weight", lang)

    try:
        result = analyze_bmi(weight_kg=weight_kg, height_cm=height_cm)
    except ValidationError as exc:
        print(f"❌ {format_error(exc, lang)}")
        return

    formatted = format_bmi_result(result, lang)
    print("\n✅ Result")
    print(formatted["body"])


if __name__ == "__main__":
    main()
