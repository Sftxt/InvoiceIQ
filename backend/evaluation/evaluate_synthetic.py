import json
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

import pymupdf

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.invoice_extraction import extract_invoice

DATASET_PATH = Path(__file__).with_name("synthetic_invoices.json")
SCALAR_FIELDS = (
    "invoice_number",
    "invoice_date",
    "supplier_name",
    "customer_name",
    "currency",
    "subtotal",
    "tax",
    "total",
)


def normalize(value):
    if value is None:
        return None
    if isinstance(value, Decimal):
        return format(value, "f")
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def line_items_match(actual, expected):
    if len(actual) != len(expected):
        return False
    for actual_item, expected_item in zip(actual, expected):
        for key in ("description", "quantity", "unit_price", "amount"):
            if normalize(actual_item.get(key)) != expected_item[key]:
                if key in {"quantity", "unit_price", "amount"}:
                    try:
                        if Decimal(normalize(actual_item.get(key))) != Decimal(expected_item[key]):
                            return False
                    except (ArithmeticError, TypeError, ValueError):
                        return False
                else:
                    return False
    return True


def main():
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    field_matches = {field: 0 for field in SCALAR_FIELDS}
    field_total = {field: 0 for field in SCALAR_FIELDS}
    exact_matches = 0
    line_item_matches = 0
    successful = 0
    processing_times = []

    with tempfile.TemporaryDirectory() as temp_dir:
        for record in dataset:
            pdf_path = Path(temp_dir) / f"{record['id']}.pdf"
            pdf = pymupdf.open()
            page = pdf.new_page(width=595, height=842)
            y = 50
            for line in record["text"].splitlines():
                page.insert_text((50, y), line, fontsize=10)
                y += 18
            pdf.save(pdf_path)
            pdf.close()

            started = time.perf_counter()
            result = extract_invoice(pdf_path)
            elapsed = time.perf_counter() - started
            processing_times.append(elapsed)

            if result.raw_text:
                successful += 1

            ground_truth = record["ground_truth"]
            record_exact = True
            for field in SCALAR_FIELDS:
                field_total[field] += 1
                actual = normalize(getattr(result, field))
                expected = ground_truth[field]
                if actual is not None:
                    if field in {"subtotal", "tax", "total"}:
                        match = Decimal(actual) == Decimal(expected)
                    else:
                        match = actual == expected
                else:
                    match = False
                if match:
                    field_matches[field] += 1
                else:
                    record_exact = False

            if line_items_match(result.line_items, ground_truth["line_items"]):
                line_item_matches += 1
            else:
                record_exact = False

            if record_exact:
                exact_matches += 1

    document_count = len(dataset)
    report = {
        "dataset_type": "synthetic",
        "dataset_size": document_count,
        "document_types": ["digital PDF text"],
        "provider": "local_parser",
        "field_accuracy": {
            field: round(field_matches[field] / field_total[field], 4)
            for field in SCALAR_FIELDS
        },
        "line_item_exact_match_accuracy": round(line_item_matches / document_count, 4),
        "exact_document_match_accuracy": round(exact_matches / document_count, 4),
        "success_rate": round(successful / document_count, 4),
        "failure_rate": round((document_count - successful) / document_count, 4),
        "average_processing_time_seconds": round(sum(processing_times) / document_count, 6),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
