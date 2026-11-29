# Invoice Extraction Evaluation Report

## Dataset and scope

No labeled production or real-user invoice dataset was included in the repository. This report therefore documents a reproducible synthetic benchmark, not production accuracy.

Dataset location:

- `backend/evaluation/synthetic_invoices.json`
- `backend/evaluation/evaluate_synthetic.py`

Synthetic dataset characteristics:

- Dataset size: 3 invoice documents
- Document type: digitally generated PDF text
- Provider measured: local parser fallback
- Gemini/live-model accuracy: not measured
- OCR quality: not measured
- Real customer information: none

The synthetic PDFs contain clear labels and line-item text. They are ground-truth fixtures, not evidence of layout robustness or OCR quality.

## Reproduction

```powershell
cd "C:\Users\HP\portfolio\document extraction"
.\.venv\Scripts\python.exe backend\evaluation\evaluate_synthetic.py
```

## Synthetic results

Local parser run on 2026-11-29:

| Metric | Result |
|---|---:|
| Documents | 3 |
| Successful processing | 3 |
| Failed processing | 0 |
| Processing success rate | 100% |
| Processing failure rate | 0% |
| Average processing time | 0.021694 seconds per synthetic PDF |
| Invoice number accuracy | 100% |
| Invoice date accuracy | 100% |
| Supplier/customer accuracy | 100% |
| Currency accuracy | 66.67% |
| Subtotal accuracy | 100% |
| Tax accuracy | 100% |
| Total accuracy | 100% |
| Line-item exact-match accuracy | 100% |
| Exact-document match accuracy | 66.67% |

Currency was missed on the synthetic BDT record. The local fallback's currency regex does not include BDT, although Pydantic would accept BDT if the value was supplied. This is a parser gap, not evidence that Pydantic validation is failing.

## Metric formulas

### Field-level accuracy

$$
\text{Field Accuracy}_f = \frac{\text{documents where extracted}_f = \text{groundTruth}_f}{\text{documents evaluated}}
$$

Exact values are used. Decimal monetary fields are normalized by numeric value. Dates are compared in ISO `YYYY-MM-DD` form.

### Line-item exact-match accuracy

$$
\text{LineItemAccuracy} = \frac{\text{documents with exact ordered line-item match}}{\text{documents evaluated}}
$$

Exact match requires the same line-item count and equal description, quantity, unit price, and amount values.

### Exact-document match accuracy

$$
\text{ExactDocumentMatch} = \frac{\text{documents where every scalar field and line item match}}{\text{documents evaluated}}
$$

### Processing success rate

$$
\text{Success Rate} = \frac{\text{documents with readable extracted text}}{\text{documents evaluated}}
$$

### Processing failure rate

$$
\text{Failure Rate} = \frac{\text{documents with no readable extracted text or processing exception}}{\text{documents evaluated}}
$$

### Average processing time

$$
\text{Average Processing Time} = \frac{\sum_{i=1}^{n}\text{processingTime}_i}{n}
$$

## Interpretation

- These values measure only the local parser against clear synthetic PDFs.
- They do not measure Gemini accuracy, OCR accuracy, layout robustness, or real-world failures.
- The 21.694 ms average is a synthetic local-machine timing measurement, not a production latency estimate.
- Gemini extraction should receive a larger labeled dataset and independent ground-truth review before accuracy claims are made.

## Recommended next benchmark

A production-ready evaluation should include:

1. 50–100 labeled PDFs, JPG/PNG scans, and high-quality/damaged images.
2. Ground-truth JSON for each document.
3. Separate local, OCR, Gemini, and combined-provider runs.
4. Field-level exact-match, normalized-match, and partial line-item match metrics.
5. Processing time percentiles: p50, p95, and p99.
6. OCR confidence or quality measurements where available.
7. Success/failure counts by format and page count.
8. Human-reviewed discrepancy reports without exposing customer data.
