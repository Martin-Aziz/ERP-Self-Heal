from __future__ import annotations

from dataclasses import dataclass

from app.core.config import settings


@dataclass
class SuggestionDraft:
    action: str
    payload: dict
    reasoning: str
    confidence: float


class SuggestionService:
    """Deterministic suggestions only.

    LLM is used (optionally) for explanations, not for write-back actions.
    """

    def build_suggestions(self, *, issue_type: str, evidence: dict) -> list[SuggestionDraft]:
        drafts: list[SuggestionDraft] = []

        if issue_type == "invoice_amount_mismatch_po":
            diff = abs(float(evidence.get("invoice_amount", 0.0)) - float(evidence.get("po_amount", 0.0)))
            base = 0.92 if diff > 0 else 0.0
            drafts.append(
                SuggestionDraft(
                    action="investigate_amount_mismatch",
                    payload={"invoiceExternalId": evidence.get("invoice_external_id"), "poNumber": evidence.get("po_number")},
                    reasoning="Invoice amount differs from PO amount. Suggested next step: verify PO, invoice lines, and any credit memos; correct source data in ERP after human approval.",
                    confidence=min(0.99, base),
                )
            )

        elif issue_type in ("paid_invoice_missing_paid_date", "unpaid_invoice_has_paid_date"):
            drafts.append(
                SuggestionDraft(
                    action="reconcile_payment_status",
                    payload={"invoiceExternalId": evidence.get("invoice_external_id")},
                    reasoning="Payment fields are internally inconsistent. Suggested next step: reconcile against bank/payment batch and ensure invoice status/date fields are aligned.",
                    confidence=0.88,
                )
            )

        elif issue_type == "duplicate_invoice":
            drafts.append(
                SuggestionDraft(
                    action="deduplicate_invoice",
                    payload={"matchingInvoiceExternalIds": evidence.get("matching_invoice_external_ids", [])},
                    reasoning="Invoices appear duplicated by vendor+invoice number+amount+currency. Suggested next step: confirm duplicates and void/credit the extra entries in ERP after review.",
                    confidence=0.93,
                )
            )

        elif issue_type == "currency_mismatch":
            drafts.append(
                SuggestionDraft(
                    action="verify_currency_and_fx",
                    payload={"invoiceCurrency": evidence.get("invoice_currency"), "poCurrency": evidence.get("po_currency")},
                    reasoning="Invoice currency does not match PO currency. Suggested next step: verify vendor billing currency and FX handling; correct PO or invoice currency in ERP after approval.",
                    confidence=0.9,
                )
            )

        elif issue_type.startswith("date_anomaly_"):
            drafts.append(
                SuggestionDraft(
                    action="verify_invoice_dates",
                    payload={"invoiceExternalId": evidence.get("invoice_external_id")},
                    reasoning="Invoice dates appear anomalous. Suggested next step: verify invoice document date vs entry date and update ERP fields after review.",
                    # Intentionally below default threshold to force manual review behavior in UI.
                    confidence=0.8,
                )
            )

        elif issue_type == "missing_approval_document":
            drafts.append(
                SuggestionDraft(
                    action="request_or_attach_approval",
                    payload={"invoiceExternalId": evidence.get("invoice_external_id")},
                    reasoning="No approval document is present. Suggested next step: request/locate approval and attach to invoice record; do not pay until approved.",
                    confidence=0.95,
                )
            )

        # Thresholding happens at persistence time.
        return drafts

    def eligible(self, confidence: float) -> bool:
        return confidence >= settings.confidence_threshold

