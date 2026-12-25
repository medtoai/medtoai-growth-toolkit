"""CLI for WHO 0-19y Pediatric Growth & Development evaluation."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from source.core.errors import ValidationError
from source.core.pediatric_growth import analyze_pediatric_growth
from source.i18n import (
    format_error,
    format_pediatric_result,
    parse_float,
    parse_optional_float,
)


def main(lang: str = "TR") -> None:
    print("WHO ÇOCUK BÜYÜME & GELİŞİM DEĞERLENDİRMESİ (0–19 YAŞ)")
    print("------------------------------------------------------")

    try:
        sex = input("Cinsiyet (E/K): ").strip()
        age_years = parse_optional_float(input("Yaş - Yıl (boş=0): "), "field_age_years", lang) or 0.0
        age_months = parse_optional_float(input("Yaş - Ay (boş=0): "), "field_age_months", lang) or 0.0
        height_cm = parse_float(input("Boy / Uzunluk (cm): "), "field_height", lang)
        weight_kg = parse_float(input("Kilo (kg): "), "field_weight", lang)
        head_circ = parse_optional_float(input("Baş çevresi (cm, opsiyonel): "), "field_head_circ", lang)
        mother_h = parse_optional_float(input("Anne boyu (cm, opsiyonel): "), "field_mother_height", lang)
        father_h = parse_optional_float(input("Baba boyu (cm, opsiyonel): "), "field_father_height", lang)

        res = analyze_pediatric_growth(
            sex=sex,
            age_months=age_years * 12.0 + age_months,
            height_cm=height_cm,
            weight_kg=weight_kg,
            head_circ_cm=head_circ,
            mother_height_cm=mother_h,
            father_height_cm=father_h,
        )
    except ValidationError as exc:
        print(f"\n❌ {format_error(exc, lang)}")
        return

    formatted = format_pediatric_result(res, lang)
    print("\n" + formatted["body"])
    print("\nAHBS Özeti:")
    print(formatted["ahbs_note"])


if __name__ == "__main__":
    main()
