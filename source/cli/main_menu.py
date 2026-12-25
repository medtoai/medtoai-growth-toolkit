"""Interactive terminal menu for Health Micro-Insights CLI tools."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from source.cli import bmi_cli, pediatric_cli, sleep_cli, water_cli


def menu() -> None:
    while True:
        print("\nHEALTH MICRO-INSIGHTS")
        print("---------------------")
        print("1 - Pediatric growth & development (WHO 0–19y)")
        print("2 - Adult BMI insight (WHO)")
        print("3 - Sleep duration insight")
        print("4 - Daily water intake")
        print("0 - Exit")

        choice = input("\nSelect an option: ").strip()

        if choice == "1":
            pediatric_cli.main()
        elif choice == "2":
            bmi_cli.main()
        elif choice == "3":
            sleep_cli.main()
        elif choice == "4":
            water_cli.main()
        elif choice == "0":
            print("\n👋 Bye!")
            return
        else:
            print("❌ Invalid option. Please choose 1, 2, 3, 4, or 0.")


if __name__ == "__main__":
    menu()
