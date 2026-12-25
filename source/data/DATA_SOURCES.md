# WHO Anthropometric Data Sources & Verification

All pediatric growth LMS tables bundled in this application are sourced verbatim from the official **World Health Organization (WHO)** R packages maintained under the official `WorldHealthOrganization` GitHub organization. No values were hand-entered or approximated.

## Primary Sources

1. **WHO Child Growth Standards (2006) — 0 to 5 years (0–1856 days)**
   - Official portal: https://www.who.int/tools/child-growth-standards
   - Official repository: https://github.com/WorldHealthOrganization/anthro
   - Pinned commit SHA: `b776d8a12b1c97369c748b561159fd2ec4f4db58`
   - Indicators: Length/Height-for-age (`lenanthro`), Weight-for-age (`weianthro`), BMI-for-age (`bmianthro`), Head circumference-for-age (`hcanthro`), Weight-for-length (`wflanthro`), Weight-for-height (`wfhanthro`).

2. **WHO Growth Reference Data (2007) — 5 to 19 years (60–228 months)**
   - Official portal: https://www.who.int/tools/growth-reference-data-for-5-19-years
   - Official repository: https://github.com/WorldHealthOrganization/anthroplus
   - Pinned commit SHA: `7cfcdb39026e9a55de55732bc3cf14c82261bcf7`
   - Indicators: Height-for-age (`hfawho2007`), Weight-for-age 5–10y (`wfawho2007`), BMI-for-age (`bfawho2007`).

## Methodology & Clinical References

- **Z-score Calculation:** Exact WHO LMS Box-Cox method with official WHO tail adjustment for $|Z| > 3$ (`SD3pos/SD23pos` and `SD3neg/SD23neg`) on skewed indicators (Weight-for-age, BMI-for-age, Weight-for-length/height), matching `WorldHealthOrganization/anthro` and `WorldHealthOrganization/anthroplus`.
- **Recumbent Length vs. Standing Height:** Automatic ±0.7 cm WHO standardization at 24 months (731 days).
- **Mid-Parental (Genetic Target) Height:** Tanner formula — Boys: `(mother + father + 13) / 2 ± 8.5 cm`; Girls: `(mother + father - 13) / 2 ± 8.5 cm`. Target SDS evaluated against WHO 19-year (228-month) reference height.
- **Clinical Referral Red Flags:** Aligned with WHO anthropometric cutoffs, Pediatric Endocrinology & Diabetes Society (ÇEDD) / Turkish Ministry of Health Infant & Child Follow-up Protocols.

## Raw Source Checksums (SHA-256)

| Source File | Size (bytes) | SHA-256 |
| :--- | ---: | :--- |
| `anthro/lenanthro.txt` | 100,323 | `709f7a11881451daf7820f022d363d5bdb93746b5361d6bd9218af6ff838e0c2` |
| `anthro/weianthro.txt` | 111,813 | `bc15a6a623dd1d5beaeed1497666332aa54bc4ccd15ff9658c487d79694ab77b` |
| `anthro/bmianthro.txt` | 120,786 | `78a4364e99303114fb2c458d28d64c6d10ac33832a5d5b2d437bc5cea1c93a0d` |
| `anthro/hcanthro.txt` | 91,947 | `e794e46f06b91223ad2c6435148dc08794a1d75b67613a652c3151201a98bf7c` |
| `anthro/wflanthro.txt` | 43,302 | `ad470cf41b147bd2a16026e57fd17968df7bf746b9f0bf2ff85df95239643778` |
| `anthro/wfhanthro.txt` | 37,158 | `0050d31041c2f7d4f8a34f27e8066fd73a24806835b9e4a0de1a7ee46d54d582` |
| `anthroplus/hfawho2007.txt` | 8,775 | `9ac02aa4908f8ec3c6ba2362a4c7e1356043408b2873548ca22eedc016c235ad` |
| `anthroplus/wfawho2007.txt` | 3,779 | `9234dc640ba54001a9afd42ef15ab675b211a721c8f3c0a07c3431fd9cea0e1c` |
| `anthroplus/bfawho2007.txt` | 10,475 | `70ef3260df08e48ce560c28cff4e733db78fb952cbd881eba63c9d3a15f38a6a` |

## Bundled Offline JSON Checksums

| Bundled File | Size (bytes) | SHA-256 |
| :--- | ---: | :--- |
| `source/data/who_lms/who_0_5.json` | 518,314 | `13bcfc6dadf2ca99588d7c111a84581644d9c067e6b4876667dd8d185bbca207` |
| `source/data/who_lms/who_5_19.json` | 24,560 | `222d08a7008a8720743e9342ac6f74bfa43bc1d3839186d2e74a656edc60ba6a` |

> **Clinical Note:** WHO 0–5 years charts are international growth *standards* (prescriptive); 5–19 years charts are growth *references*. In Turkey, national **Neyzi (2015)** charts are also commonly used in pediatric clinics and may show slight differences (especially around puberty). This tool is an educational clinical decision-support aid and does not replace physician judgment.
