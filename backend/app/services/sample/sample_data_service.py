from __future__ import annotations

import io
from datetime import date

from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder
from app.services.ingestion.ingestion_service import IngestionService
from app.services.normalization.text_normalization import normalize_vendor_name


class SampleDataService:
    """Creates a deterministic sample dataset and ingests it.

    This avoids committing binary PDF/Excel files to the repo while still exercising OCR/PDF/Excel flows.
    """

    def ingest_sample_pack(self, db: Session) -> dict:
        svc = IngestionService()

        # Purchase orders
        po_rows = [
            {
                "external_id": "PO-001",
                "po_number": "PO-1001",
                "vendor_external_id": "V-ACME",
                "currency": "USD",
                "amount": 1000.00,
                "po_date": str(date(2025, 11, 12)),
            }
        ]
        # Invoices: create mismatches + duplicates + date anomalies + missing approval
        inv_rows = [
            {
                "external_id": "INV-001",
                "invoice_number": "INV-9001",
                "po_number": "PO-1001",
                "vendor_name": "ACME Supplies LLC",
                "vendor_external_id": "V-ACME",
                "currency": "USD",
                "amount": 950.00,
                "invoice_date": str(date(2025, 11, 20)),
                "due_date": str(date(2025, 11, 15)),
                "status": "unpaid",
                "paid_date": "",
                "approval_doc_present": False,
            },
            {
                "external_id": "INV-002",
                "invoice_number": "INV-9002",
                "po_number": "PO-1001",
                "vendor_name": "ACME Supplies LLC",
                "vendor_external_id": "V-ACME",
                "currency": "EUR",
                "amount": 1000.00,
                "invoice_date": str(date(2025, 11, 13)),
                "due_date": str(date(2025, 12, 13)),
                "status": "paid",
                "paid_date": "",
                "approval_doc_present": True,
            },
            {
                "external_id": "INV-003",
                "invoice_number": "INV-DUP-1",
                "po_number": "",
                "vendor_name": "Globex Corp",
                "vendor_external_id": "V-GLOBEX",
                "currency": "USD",
                "amount": 250.00,
                "invoice_date": str(date(2025, 10, 5)),
                "due_date": str(date(2025, 11, 5)),
                "status": "unpaid",
                "paid_date": "",
                "approval_doc_present": True,
            },
            {
                "external_id": "INV-004",
                "invoice_number": "INV-DUP-1",
                "po_number": "",
                "vendor_name": "Globex Corporation",
                "vendor_external_id": "V-GLOBEX",
                "currency": "USD",
                "amount": 250.00,
                "invoice_date": str(date(2025, 10, 6)),
                "due_date": str(date(2025, 11, 6)),
                "status": "unpaid",
                "paid_date": "",
                "approval_doc_present": True,
            },
        ]

        # Ingest PO + invoice data via the ingestion service (tabular pathway)
        svc._ingest_tabular(db, source_filename="sample_po.json", records=po_rows)
        svc._ingest_tabular(db, source_filename="sample_invoices.json", records=inv_rows)

        # Generate an Excel reconciliation sheet and ingest it
        wb = Workbook()
        ws = wb.active
        ws.title = "Reconciliation"
        ws.append(["invoice_number", "vendor_name", "amount", "currency", "status"])
        for r in inv_rows:
            ws.append([r["invoice_number"], r["vendor_name"], r["amount"], r["currency"], r["status"]])
        excel_buf = io.BytesIO()
        wb.save(excel_buf)
        svc.ingest_file(db, filename="recon.xlsx", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", content=excel_buf.getvalue())

        # Generate a PDF invoice (text-based) to exercise PDF extraction (OCR fallback still available)
        pdf_buf = io.BytesIO()
        c = canvas.Canvas(pdf_buf, pagesize=letter)
        c.setFont("Helvetica", 12)
        c.drawString(72, 720, "INVOICE")
        c.drawString(72, 700, "Invoice # INV-9001")
        c.drawString(72, 680, "Vendor: ACME Supplies LLC")
        c.drawString(72, 660, "Amount: 950.00 USD")
        c.drawString(72, 640, "PO: PO-1001")
        c.showPage()
        c.save()
        svc.ingest_file(db, filename="invoice_INV-9001.pdf", content_type="application/pdf", content=pdf_buf.getvalue())

        # Generate a simple email message (.eml)
        eml = (
            "From: ap@acme.example\n"
            "To: finance-ops@example.com\n"
            "Subject: Approval request for INV-9001\n"
            "Message-ID: <sample-inv-9001@acme.example>\n"
            "Date: Mon, 18 Nov 2025 10:00:00 -0500\n"
            "Content-Type: text/plain; charset=utf-8\n"
            "\n"
            "Please approve invoice INV-9001 for PO-1001.\n"
        ).encode("utf-8")
        svc.ingest_file(db, filename="approval_request.eml", content_type="message/rfc822", content=eml)

        # Ensure vendor_normalized is set for any invoices inserted by direct service call.
        for inv in db.query(Invoice).all():
            if not inv.vendor_normalized:
                inv.vendor_normalized = normalize_vendor_name(inv.vendor_name)
        db.commit()

        return {"purchaseOrders": len(po_rows), "invoices": len(inv_rows), "generated": {"excel": 1, "pdf": 1, "email": 1}}
