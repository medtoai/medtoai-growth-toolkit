"""CLI for Daily Water Intake estimation."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from source.core.errors import ValidationError
from source.core.water import analyze_water_intake
from source.i18n import format_error, format_water_result, parse_float


def read_float(prompt: str, field_key: str, lang: str = "EN") -> float:
    while True:
        raw = input(prompt)
        try:
            return parse_float(raw, field_key, lang)
        except ValidationError as exc:
            print(f"❌ {format_error(exc, lang)}")


def main(lang: str = "EN") -> None:
    print("HEALTH MICRO-INSIGHTS — DAILY WATER INTAKE (CLI)")
    print("------------------------------------------------")
    print("Educational only — not medical advice.\n")

    weight_kg = read_float("Your weight (kg): ", "field_weight", lang)

    try:
        insight = analyze_water_intake(weight_kg)
    except ValidationError as exc:
        print(f"\n❌ {format_error(exc, lang)}")
        return

    formatted = format_water_result(insight, lang)
    print("\n✅ Insight Result")
    print(formatted["body"])


if __name__ == "__main__":
    main()
