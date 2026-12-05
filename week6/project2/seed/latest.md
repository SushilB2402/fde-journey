# Pipeline & Data Quality Report

- **Run time (UTC):** `2026-11-28 17:54:33 UTC`
- **Git commit:** `37bf5b1`
- **Runtime:** `7.11s`
- **Quality gate status:** **PASS**

## Per-Source Summary

| Source | Rows Read | Rows Loaded | Rows Rejected |
| :--- | ---: | ---: | ---: |
| `epd` | 63,839 | 63,839 | 0 |
| `registrations` | 6,128 | 6,128 | 0 |
| `epraccur` | 15,717 | 15,717 | 0 |
| **Total** | **85,684** | **85,684** | **0** |

## Reconciliation

| Source | Source Rows | Loaded | Rejected | Diff | Status |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `epd` | 63,839 | 63,839 | 0 | 0 | OK |
| `registrations` | 6,128 | 6,128 | 0 | 0 | OK |
| `epraccur` | 15,717 | 15,717 | 0 | 0 | OK |
| **Total** | **85,684** | **85,684** | **0** | **0** | **OK** |

## Quality Rule Results

| ID | Rule | Severity | Status | Failed | Total |
| :--- | :--- | :--- | :--- | ---: | ---: |
| QR-01 | Active practice missing postcode | ERROR | PASS | 0 | 15,717 |
| QR-02 | EPD SNOMED null rate exceeds 1% | WARNING | PASS | 38 | 63,839 |
| QR-03 | Duplicate practice_code in EPRACCUR | ERROR | PASS | 0 | 15,717 |
| QR-04 | Duplicate practice_code in registrations | ERROR | PASS | 0 | 6,128 |
| QR-05 | Patient count exceeds 100,000 | WARNING | FAIL | 1 | 6,128 |
| QR-06 | EPD quantity <= 0 or actual_cost < 0.01 | WARNING | FAIL | 1 | 63,839 |
| QR-07 | Postcode fails UK postcode format | ERROR | PASS | 0 | 85,606 |
| QR-08 | Practice code missing from EPRACCUR lookup | WARNING | FAIL | 20 | 69,967 |
| QR-09 | Non-EPRACCUR row references non-ACTIVE practice | WARNING | PASS | 74 | 69,967 |
| QR-10 | Source volume outside +-15% baseline | WARNING | PASS | 0 | 3 |

## Rejection Reasons Breakdown

| Reason | Count | Share |
| :--- | ---: | ---: |
| `none` | 0 | 0.0% |

## Sample Bad Rows (Failed Rules)

### QR-05 - Patient count exceeds 100,000 (`WARNING`)
- Failed count: `1` / `6,128`
- Sample rows:
  - `{"source": "registrations", "source_row": "1805", "practice_code": "E84066", "postcode": "HA9 6PW", "status": null, "patient_count": "120539.0", "quantity": null, "actual_cost": null, "snomed_code": null}`

### QR-06 - EPD quantity <= 0 or actual_cost < 0.01 (`WARNING`)
- Failed count: `1` / `63,839`
- Sample rows:
  - `{"source": "epd", "source_row": "63272", "practice_code": "Y07523", "postcode": "BN2 3EW", "status": null, "patient_count": null, "quantity": "2.0", "actual_cost": "0.0", "snomed_code": "34661511000001101"}`

### QR-08 - Practice code missing from EPRACCUR lookup (`WARNING`)
- Failed count: `20` / `69,967`
- Sample rows:
  - `{"source": "epd", "source_row": "1", "practice_code": "10Q998", "postcode": "OX4 2LH", "status": null, "patient_count": null, "quantity": "28.0", "actual_cost": "9.04274", "snomed_code": "42356411000001102"}`
  - `{"source": "epd", "source_row": "2", "practice_code": "10Q998", "postcode": "OX4 2LH", "status": null, "patient_count": null, "quantity": "12.0", "actual_cost": "47.52765", "snomed_code": "38750911000001103"}`
  - `{"source": "epd", "source_row": "3", "practice_code": "10Q998", "postcode": "OX4 2LH", "status": null, "patient_count": null, "quantity": "3.0", "actual_cost": "1.81126", "snomed_code": "41787011000001104"}`
  - `{"source": "epd", "source_row": "4", "practice_code": "10Q998", "postcode": "OX4 2LH", "status": null, "patient_count": null, "quantity": "28.0", "actual_cost": "12.42402", "snomed_code": "39689811000001104"}`
  - `{"source": "epd", "source_row": "5", "practice_code": "10Q998", "postcode": "OX4 2LH", "status": null, "patient_count": null, "quantity": "28.0", "actual_cost": "5.65213", "snomed_code": "39698311000001101"}`
