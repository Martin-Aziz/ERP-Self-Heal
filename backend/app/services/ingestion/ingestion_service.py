from __future__ import annotations

import os
import re
from datetime import datetime
from typing import Any

from dateutil import parser as date_parser
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.email_message import EmailMessage
from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder
from app.services.docstore.s3_docstore import S3DocStore
from app.services.ingestion.parsers.csv_parser import parse_csv_bytes
from app.services.ingestion.parsers.email_parser import parse_eml_bytes
from app.services.ingestion.parsers.excel_parser import parse_excel_bytes
from app.services.ingestion.parsers.json_parser import parse_json_bytes
from app.services.ingestion.parsers.pdf_parser import extract_pdf_text
from app.services.ingestion.parsers.xml_parser import parse_xml_bytes
from app.services.normalization.entity_resolution import EntityResolutionService
from app.services.normalization.text_normalization import normalize_vendor_name


def _to_float(v: Any) -> float:
    try:
        if isinstance(v, str):
            v = v.replace(",", "").strip()
        return float(v)
    except Exception:
        return 0.0


def _to_date(v: Any) -> Any:
    if not v:
        return None
    try:
        return date_parser.parse(str(v)).date()
    except Exception:
        return None


class IngestionService:
    """Ingests exported ERP data and supporting docs.

    MVP focuses on a small, reliable normalization to support inconsistency detection.
    """

    def __init__(self) -> None:
        self._docstore = S3DocStore()
        self._er = EntityResolutionService()

    def ingest_file(self, db: Session, *, filename: str, content_type: str | None, content: bytes) -> dict:
        ext = os.path.splitext(filename.lower())[1]

        if ext == ".csv":
            records = parse_csv_bytes(content)
            return self._ingest_tabular(db, source_filename=filename, records=records)

        if ext in (".json",):
            records = parse_json_bytes(content)
            return self._ingest_tabular(db, source_filename=filename, records=records)

        if ext in (".xml",):
            records = parse_xml_bytes(content)
            return self._ingest_tabular(db, source_filename=filename, records=records)

        if ext in (".xlsx", ".xlsm", ".xls"):
            records = parse_excel_bytes(content)
            return self._ingest_tabular(db, source_filename=filename, records=records)

        if ext in (".pdf",):
            return self._ingest_pdf(db, filename=filename, content_type=content_type, content=content)

        if ext in (".eml",):
            return self._ingest_email(db, filename=filename, content_type=content_type, content=content)

        # Default: store as opaque document.
        s3_key = self._docstore.put_bytes(content=content, filename=filename, content_type=content_type)
        doc = Document(doc_type="other", filename=filename, content_type=content_type, s3_key=s3_key, text_content=None)
        db.add(doc)
        db.commit()
        return {"documents": 1}

    def _ingest_pdf(self, db: Session, *, filename: str, content_type: str | None, content: bytes) -> dict:
        s3_key = self._docstore.put_bytes(content=content, filename=filename, content_type=content_type or "application/pdf")
        text = extract_pdf_text(content)

        doc = Document(doc_type="invoice_pdf", filename=filename, content_type=content_type or "application/pdf", s3_key=s3_key, text_content=text)
        db.add(doc)

        # Heuristic: detect invoice number in the PDF and mark approval doc present if looks like approval.
        inv_match = re.search(r"invoice\s*#?\s*([A-Z0-9-]{3,})", text, re.IGNORECASE)
        if inv_match:
            inv_num = inv_match.group(1)
            inv = db.scalar(select(Invoice).where(Invoice.invoice_number == inv_num).limit(1))
            if inv:
                inv.approval_doc_present = True

        db.commit()
        return {"documents": 1, "pdfTextChars": len(text)}

    def _ingest_email(self, db: Session, *, filename: str, content_type: str | None, content: bytes) -> dict:
        s3_key = self._docstore.put_bytes(content=content, filename=filename, content_type=content_type or "message/rfc822")
        parsed = parse_eml_bytes(content)

        sent_at = None
        if parsed.get("sent_at"):
            try:
                sent_at = date_parser.parse(str(parsed["sent_at"]))
            except Exception:
                sent_at = None

        em = EmailMessage(
            message_id=parsed.get("message_id"),
            subject=parsed.get("subject"),
            sender=parsed.get("sender"),
            recipients=parsed.get("recipients"),
            sent_at=sent_at,
            body_text=parsed.get("body_text"),
        )
        db.add(em)

        doc = Document(doc_type="email", filename=filename, content_type=content_type or "message/rfc822", s3_key=s3_key, text_content=parsed.get("body_text"))
        db.add(doc)
        db.commit()
        return {"emails": 1, "documents": 1}

    def _ingest_tabular(self, db: Session, *, source_filename: str, records: list[dict]) -> dict:
        # Identify schema by columns. MVP supports invoices and purchase orders.
        ingested = {"invoices": 0, "purchaseOrders": 0}
        for r in records:
            keys = {k.strip().lower() for k in r.keys()}

            if {"invoice_number", "vendor_name", "amount"}.issubset(keys):
                ext_id = str(r.get("external_id") or r.get("id") or f"inv-{r.get('invoice_number')}")
                invoice_number = str(r.get("invoice_number") or "").strip()
                vendor_name = str(r.get("vendor_name") or "").strip()
                vendor_norm = normalize_vendor_name(vendor_name)
                self._er.get_or_create_vendor(db, vendor_name=vendor_name, external_id=str(r.get("vendor_external_id") or "") or None)

                existing = db.scalar(select(Invoice).where(Invoice.external_id == ext_id))
                if existing:
                    continue

                inv = Invoice(
                    external_id=ext_id,
                    invoice_number=invoice_number,
                    po_number=str(r.get("po_number") or "").strip() or None,
                    vendor_name=vendor_name,
                    vendor_normalized=vendor_norm,
                    currency=str(r.get("currency") or "USD").strip() or "USD",
                    amount=_to_float(r.get("amount")),
                    invoice_date=_to_date(r.get("invoice_date")),
                    due_date=_to_date(r.get("due_date")),
                    status=str(r.get("status") or "unpaid").strip().lower() or "unpaid",
                    paid_date=_to_date(r.get("paid_date")),
                    approval_doc_present=bool(r.get("approval_doc_present") or False),
                )
                db.add(inv)
                ingested["invoices"] += 1
                continue

            if {"po_number", "amount"}.issubset(keys):
                ext_id = str(r.get("external_id") or r.get("id") or f"po-{r.get('po_number')}")
                po_number = str(r.get("po_number") or "").strip()
                existing = db.scalar(select(PurchaseOrder).where(PurchaseOrder.external_id == ext_id))
                if existing:
                    continue
                po = PurchaseOrder(
                    external_id=ext_id,
                    vendor_external_id=str(r.get("vendor_external_id") or "").strip() or None,
                    po_number=po_number,
                    currency=str(r.get("currency") or "USD").strip() or "USD",
                    amount=_to_float(r.get("amount")),
                    po_date=_to_date(r.get("po_date")),
                )
                db.add(po)
                ingested["purchaseOrders"] += 1
                continue

        db.commit()
        return ingested
