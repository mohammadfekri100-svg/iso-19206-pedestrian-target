# PT-Breakaway-Simulator — Phase 01 Audit

- Source: ISO 19206-2:2018 Review Pack v03
- Mechanism: `mechA_hip`
- Generated (UTC): 2026-12-31T16:22:37.447740+00:00

## Recorded baseline

| Parameter | Recorded value |
|---|---:|
| Carrier envelope | 0.760 × 0.520 × 0.065 m |
| Shell wall | 5.0 mm |
| Carrier mass | 16.390 kg |
| Dummy mass | 6.150 kg |
| Stated combined mass | 22.540 kg |
| Connector inventory | 6 magnets, 2 dowel pins, 1 Hall sensor |

## Audit summary

- PASS: 6
- REVIEW: 3
- FAIL: 0

## Checks

| ID | Category | Status | Check |
|---|---|---|---|
| MASS-001 | mass | **PASS** | Carrier + dummy mass consistency |
| GEO-001 | geometry | **PASS** | Dimensions are finite and positive |
| GEO-002 | geometry | **PASS** | Shell thickness is smaller than carrier height |
| GEO-003 | geometry | **PASS** | Ramp angle is within a broad bookkeeping range |
| GEO-004 | geometry | **PASS** | Hip reference is below total height |
| CON-001 | connector_inventory | **PASS** | Connector component inventory is populated |
| EVID-001 | evidence | **REVIEW** | Magnet force-distance characterization is not supplied |
| EVID-002 | evidence | **REVIEW** | Material allowables and joint test data are not supplied |
| EVID-003 | evidence | **REVIEW** | Standards conformity is not established by this program |

## Details

### MASS-001 — Carrier + dummy mass consistency

16.390 + 6.150 = 22.540 kg; stated total = 22.540 kg.

### GEO-001 — Dimensions are finite and positive

Invalid fields: none

### GEO-002 — Shell thickness is smaller than carrier height

Wall = 5.0 mm; carrier height = 65.0 mm.

### GEO-003 — Ramp angle is within a broad bookkeeping range

Recorded ramp angle = 18.00 deg. This check does not establish ramp strength or safe operation.

### GEO-004 — Hip reference is below total height

Hip datum = 0.9230 m; overall height = 1.8000 m.

### CON-001 — Connector component inventory is populated

Magnets=6, dowel pins=2, Hall sensors=1. Inventory only; no release-force or strength inference is made.

### EVID-001 — Magnet force-distance characterization is not supplied

The source brief does not provide a verified force-distance curve, test method, uncertainty, or validated release threshold.

### EVID-002 — Material allowables and joint test data are not supplied

Material grades, certified allowables, manufacturing tolerances, and repeatable connector test results require controlled evidence.

### EVID-003 — Standards conformity is not established by this program

This script checks recorded data consistency only. It is not a standards interpretation, certification, or compliance assessment.

## Engineering limitations

This report is a consistency audit of values transcribed from the project review brief. It does not calculate impact behavior, trajectory, breakaway force, connector strength, or certification.

Unknown values must remain marked as unknown until supported by traceable drawings, supplier data, calibrated measurements, and documented laboratory results.
