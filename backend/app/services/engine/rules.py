from __future__ import annotations

from collections import defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder


def run_rules(db: Session) -> list[dict]:
    """Returns a list of issue dicts (not DB models) to keep the engine testable."""
    issues: list[dict] = []

    invoices = db.scalars(select(Invoice)).all()
    pos_by_number = {po.po_number: po for po in db.scalars(select(PurchaseOrder)).all()}

    # Rule: invoice amount != PO amount (when linked)
    for inv in invoices:
        if inv.po_number and inv.po_number in pos_by_number:
            po = pos_by_number[inv.po_number]
            if float(inv.amount) != float(po.amount):
                issues.append(
                    {
                        "issue_type": "invoice_amount_mismatch_po",
                        "severity": "high",
                        "entity_type": "invoice",
                        "entity_external_id": inv.external_id,
                        "title": f"Invoice amount differs from PO ({inv.invoice_number})",
                        "description": "Invoice amount does not match linked purchase order amount.",
                        "evidence": {
                            "invoice_external_id": inv.external_id,
                            "invoice_number": inv.invoice_number,
                            "po_number": inv.po_number,
                            "invoice_amount": float(inv.amount),
                            "po_amount": float(po.amount),
                            "currency": inv.currency,
                        },
                    }
                )

    # Rule: paid/unpaid mismatch
    for inv in invoices:
        if inv.status == "paid" and inv.paid_date is None:
            issues.append(
                {
                    "issue_type": "paid_invoice_missing_paid_date",
                    "severity": "medium",
                    "entity_type": "invoice",
                    "entity_external_id": inv.external_id,
                    "title": f"Paid invoice missing paid date ({inv.invoice_number})",
                    "description": "Invoice is marked paid but has no paid date.",
                    "evidence": {
                        "invoice_external_id": inv.external_id,
                        "invoice_number": inv.invoice_number,
                        "status": inv.status,
                        "paid_date": None,
                    },
                }
            )
        if inv.status == "unpaid" and inv.paid_date is not None:
            issues.append(
                {
                    "issue_type": "unpaid_invoice_has_paid_date",
                    "severity": "medium",
                    "entity_type": "invoice",
                    "entity_external_id": inv.external_id,
                    "title": f"Unpaid invoice has paid date ({inv.invoice_number})",
                    "description": "Invoice is marked unpaid but has a paid date.",
                    "evidence": {
                        "invoice_external_id": inv.external_id,
                        "invoice_number": inv.invoice_number,
                        "status": inv.status,
                        "paid_date": str(inv.paid_date),
                    },
                }
            )

    # Rule: duplicates
    groups = defaultdict(list)
    for inv in invoices:
        key = (inv.invoice_number, inv.vendor_normalized, float(inv.amount), inv.currency)
        groups[key].append(inv)
    for key, grp in groups.items():
        if len(grp) > 1:
            issues.append(
                {
                    "issue_type": "duplicate_invoice",
                    "severity": "high",
                    "entity_type": "invoice",
                    "entity_external_id": grp[0].external_id,
                    "title": f"Possible duplicate invoice ({key[0]})",
                    "description": "Multiple invoices share the same invoice number, vendor, amount, and currency.",
                    "evidence": {
                        "invoice_number": key[0],
                        "vendor": key[1],
                        "amount": key[2],
                        "currency": key[3],
                        "matching_invoice_external_ids": [i.external_id for i in grp],
                    },
                }
            )

    # Rule: currency mismatch
    for inv in invoices:
        if inv.po_number and inv.po_number in pos_by_number:
            po = pos_by_number[inv.po_number]
            if inv.currency and po.currency and inv.currency != po.currency:
                issues.append(
                    {
                        "issue_type": "currency_mismatch",
                        "severity": "high",
                        "entity_type": "invoice",
                        "entity_external_id": inv.external_id,
                        "title": f"Currency mismatch between invoice and PO ({inv.invoice_number})",
                        "description": "Invoice currency does not match linked PO currency.",
                        "evidence": {
                            "invoice_number": inv.invoice_number,
                            "po_number": inv.po_number,
                            "invoice_currency": inv.currency,
                            "po_currency": po.currency,
                        },
                    }
                )

    # Rule: date anomalies
    today = date.today()
    for inv in invoices:
        if inv.invoice_date and inv.due_date and inv.invoice_date > inv.due_date:
            issues.append(
                {
                    "issue_type": "date_anomaly_invoice_after_due",
                    "severity": "medium",
                    "entity_type": "invoice",
                    "entity_external_id": inv.external_id,
                    "title": f"Invoice date after due date ({inv.invoice_number})",
                    "description": "Invoice date is after due date.",
                    "evidence": {"invoice_number": inv.invoice_number, "invoice_date": str(inv.invoice_date), "due_date": str(inv.due_date)},
                }
            )
        if inv.invoice_date and inv.invoice_date > today:
            issues.append(
                {
                    "issue_type": "date_anomaly_invoice_in_future",
                    "severity": "low",
                    "entity_type": "invoice",
                    "entity_external_id": inv.external_id,
                    "title": f"Invoice date in the future ({inv.invoice_number})",
                    "description": "Invoice date is later than today.",
                    "evidence": {"invoice_number": inv.invoice_number, "invoice_date": str(inv.invoice_date), "today": str(today)},
                }
            )

    # Rule: missing approval docs
    for inv in invoices:
        if not bool(inv.approval_doc_present):
            issues.append(
                {
                    "issue_type": "missing_approval_document",
                    "severity": "high",
                    "entity_type": "invoice",
                    "entity_external_id": inv.external_id,
                    "title": f"Missing approval documentation ({inv.invoice_number})",
                    "description": "Invoice has no associated approval documentation in the document store.",
                    "evidence": {
                        "invoice_number": inv.invoice_number,
                        "invoice_external_id": inv.external_id,
                        "approval_doc_present": False,
                    },
                }
            )

    return issues
