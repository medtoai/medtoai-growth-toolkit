# Health Micro-Insights

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-red)
![Build & Release](https://github.com/medtoai/medtoai-growth-toolkit/actions/workflows/release.yml/badge.svg)
![Status](https://img.shields.io/badge/Status-Usable-success)

WHO-based offline primary-care clinical micro-tools with a dependency-free desktop GUI (**TR / EN / FI**) and CLI.

> **Educational, informational & non-commercial evaluation only — not a medical device; does not replace physician judgment.**

## Features

- **Pediatric Growth & Development (WHO 0–19 Years):**
  - Verbatim official **WHO Child Growth Standards (2006, 0–5y)** and **WHO Reference (2007, 5–19y)** LMS tables bundled offline.
  - Exact WHO Z-score (SDS) & percentile calculation with official **$|Z| > 3$ tail adjustment** and **24-month ±0.7 cm recumbent/standing standardization**.
  - **Indicators:** Height/Length-for-Age, Weight-for-Age (0–10y), BMI-for-Age (0–19y), Weight-for-Length/Height (0–5y), Head Circumference (0–5y).
  - **Premature Corrected Age** (<37 gestational weeks, <24 months).
  - **Genetic Target Height (Tanner Mid-Parental Height)** & target SDS gap comparison.
  - **Growth Velocity (cm/year & ΔSDS)** when a previous height is entered.
  - **Clinical Red-Flag & Referral Assessment** (Routine / Close Follow-up / Specialist Evaluation) + **visual Z-score bar chart** + **one-click AHBS clinical summary copy**.
  - Built-in **Data Sources & Reliability** provenance dialog (see [DATA_SOURCES.md](source/data/DATA_SOURCES.md)).
- **Adult BMI Analysis (WHO):** BMI, WHO category, healthy weight range (BMI 18.5–24.9).
- **Sleep Duration Insight:** 5-level adult sleep duration assessment with unique tips.
- **Daily Water Intake Estimate:** Practical daily hydration estimate (~33 ml/kg).
- **Works 100% Offline & Privacy-Safe:** Pure Python standard library (`tkinter` / `ttk`), zero patient identity storage.

## Project Structure

```text
medtoai-growth-toolkit/
├── source/
│   ├── core/
│   │   ├── pediatric_growth.py  # WHO 0-19y LMS engine, Tanner MPH, velocity, red flags
│   │   ├── bmi.py               # WHO adult BMI domain logic
│   │   ├── sleep.py             # Adult sleep duration insight logic
│   │   ├── water.py             # Daily water intake estimation logic
│   │   └── errors.py            # Structured validation errors
│   ├── data/
│   │   ├── DATA_SOURCES.md      # Official WHO commit SHAs & SHA-256 checksums
│   │   └── who_lms/
│   │       ├── who_0_5.json     # Verbatim WHO 2006 (0-1826 days) LMS tables
│   │       └── who_5_19.json    # Verbatim WHO 2007 (60-228 months) LMS tables
│   ├── cli/
│   │   ├── pediatric_cli.py
│   │   ├── bmi_cli.py
│   │   ├── sleep_cli.py
│   │   ├── water_cli.py
│   │   └── main_menu.py
│   ├── i18n.py                  # TR / EN / FI translations, formatters, AHBS notes
│   ├── gui.py                   # Modern Tkinter desktop UI + Z-score chart canvas
│   └── main.py                  # Entry point (GUI by default, --cli for terminal)
├── tests/
│   ├── test_core_and_i18n.py
│   └── test_pediatric_growth.py # WHO accuracy, edge cases, red flags, GUI tests
├── run_gui.bat                  # One-click Windows launcher
└── HealthMicroInsights.spec     # PyInstaller spec (bundles offline WHO JSON tables)
```

## Live Web App (No Install — 100% Browser-Local)

Try directly in any browser (PC, Mac, tablet, or phone) without downloading an `.exe` or installing Python:
**https://medtoai.github.io/medtoai-growth-toolkit/**

- All WHO LMS calculations run **100% locally in your browser** — zero data is sent to any server.
- Supports **TR / EN / FI**, visual Z-score chart, one-click AHBS summary copy, and first-launch license/medical disclaimer consent.

## Quick Start (Windows Desktop)

### Option 1 — One-click launch

1. Install **Python 3.11+** (make sure **"Add Python to PATH"** is checked).
2. Download or clone this repository.
3. Double-click **`run_gui.bat`**.

### Option 2 — Run from terminal

Launch the desktop GUI:

```bat
python source\main.py
```

Launch the interactive CLI menu:

```bat
python source\main.py --cli
```

## Running Tests

```bat
python -m unittest discover -s tests -v
```

## Building the Windows EXE

```bat
python -m PyInstaller --clean HealthMicroInsights.spec
```

The standalone executable (with embedded WHO offline LMS tables) will be generated in `dist\HealthMicroInsights.exe`.

## Download (Windows EXE)

Prebuilt standalone Windows executables are **automatically built from source via GitHub Actions** and published with `SHA256SUMS.txt` on the **Releases** page:
https://github.com/medtoai/medtoai-growth-toolkit/releases

> **Security & Transparency Note:** Unsigned PyInstaller executables may trigger a Windows SmartScreen warning. Because this repository is source-available and builds run transparently on GitHub Actions, you can either verify the downloaded `.exe` against `SHA256SUMS.txt` (`certutil -hashfile HealthMicroInsights.exe SHA256`) or inspect the source and run directly via `run_gui.bat` with Python 3.11+.

## Medical Disclaimer & Legal Notice

This software is provided strictly for **educational, informational, and non-commercial evaluation purposes**. It is **not a certified medical device** (not certified or approved under EU MDR, FDA, TİTCK, or any other medical device regulatory framework) and does **not** provide medical advice, clinical decision support, diagnosis, prognosis, or treatment. It must **not** be used for real-world clinical care or patient management. All clinical decisions, diagnoses, treatments, and referrals remain the sole responsibility of a licensed healthcare professional. The software is provided **"AS IS"** and **"AS AVAILABLE"** without warranty of any kind, and the Licensor accepts no liability for any direct or indirect harm, injury, or loss arising from its use or misuse.

The application runs **100% offline** and does not collect, store, or transmit any patient identity or health records. Users must **not** enter real patient names, national identification numbers, or personally identifiable health information into the software.

## License & Copyright

Copyright © 2026 **Mehmet Said Gözel** ([@medtoai](https://github.com/medtoai)). **All Rights Reserved.**  
Licensed strictly under the **[Non-Commercial, No-Derivatives Software License (EN / TR / FI)](LICENSE)**:
- Permitted strictly for personal, educational, academic, or non-commercial evaluation of unmodified copies.
- Modification, derivative works, redistribution, and any direct or indirect commercial or institutional production use are prohibited without prior written permission via GitHub ([@medtoai](https://github.com/medtoai)).
