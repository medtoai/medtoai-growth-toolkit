"""CLI for Adult Sleep Duration insight."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from source.core.errors import ValidationError
from source.core.sleep import analyze_sleep
from source.i18n import format_error, format_sleep_result, parse_float


def read_float(prompt: str, field_key: str, lang: str = "EN") -> float:
    while True:
        raw = input(prompt)
        try:
            return parse_float(raw, field_key, lang)
        except ValidationError as exc:
            print(f"❌ {format_error(exc, lang)}")


def main(lang: str = "EN") -> None:
    print("HEALTH MICRO-INSIGHTS — SLEEP DURATION (CLI)")
    print("--------------------------------------------")
    print("Educational only — not medical advice.\n")

    hours = read_float("How many hours did you sleep last night? ", "field_sleep", lang)

    try:
        insight = analyze_sleep(hours)
    except ValidationError as exc:
        print(f"\n❌ {format_error(exc, lang)}")
        return

    formatted = format_sleep_result(insight, lang)
    print("\n✅ Insight Result")
    print(formatted["body"])


if __name__ == "__main__":
    main()
