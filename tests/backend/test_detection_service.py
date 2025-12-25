"""
Unit tests for DetectionService
Tests all 7 detection rules with various edge cases.
"""
import pytest
from datetime import datetime, timedelta
from decimal import Decimal

from app.services.engine.detection_service import DetectionService
from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder
from app.models.vendor import Vendor


class TestInvoiceAmountMismatchPO:
    """Test rule: invoice_amount_mismatch_po"""
    
    def test_exact_match_no_issue(self, db):
        """Test that matching amounts don't create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        po = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add_all([po, invoice])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        # Should find no issues for this rule
        issues = [i for i in result['issues'] if i['issue_type'] == 'invoice_amount_mismatch_po']
        assert len(issues) == 0
    
    def test_amount_mismatch_creates_issue(self, db):
        """Test that mismatched amounts create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        po = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1500.00"),  # Mismatch!
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add_all([po, invoice])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'invoice_amount_mismatch_po']
        assert len(issues) == 1
        assert issues[0]['severity'] == 'high'
        assert '1500.00' in issues[0]['title']
        assert '1000.00' in issues[0]['title']
    
    def test_small_difference_still_detected(self, db):
        """Test that even small differences are detected"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        po = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1000.01"),  # $0.01 difference
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add_all([po, invoice])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'invoice_amount_mismatch_po']
        assert len(issues) == 1


class TestDuplicateInvoice:
    """Test rule: duplicate_invoice"""
    
    def test_unique_invoices_no_issue(self, db):
        """Test that unique invoices don't create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        inv1 = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime(2025, 1, 1)
        )
        inv2 = Invoice(
            invoice_number="INV-002",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime(2025, 1, 2)
        )
        db.add_all([inv1, inv2])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'duplicate_invoice']
        assert len(issues) == 0
    
    def test_duplicate_vendor_amount_date_creates_issue(self, db):
        """Test that duplicate invoices (same vendor, amount, date) create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        inv1 = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime(2025, 1, 1)
        )
        inv2 = Invoice(
            invoice_number="INV-002",  # Different number
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),  # Same amount
            currency="USD",
            invoice_date=datetime(2025, 1, 1)  # Same date
        )
        db.add_all([inv1, inv2])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'duplicate_invoice']
        assert len(issues) > 0  # Should detect duplicate


class TestCurrencyMismatch:
    """Test rule: currency_mismatch"""
    
    def test_matching_currency_no_issue(self, db):
        """Test that matching currencies don't create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        po = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add_all([po, invoice])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'currency_mismatch']
        assert len(issues) == 0
    
    def test_currency_mismatch_creates_issue(self, db):
        """Test that mismatched currencies create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        po = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1000.00"),
            currency="EUR",  # Mismatch!
            invoice_date=datetime.now()
        )
        db.add_all([po, invoice])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'currency_mismatch']
        assert len(issues) == 1
        assert issues[0]['severity'] == 'medium'


class TestMissingApprovalDocument:
    """Test rule: missing_approval_document"""
    
    def test_invoice_with_document_no_issue(self, db):
        """Test that invoice with approval document doesn't create issue"""
        from app.models.document import Document
        
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add(invoice)
        db.flush()
        
        doc = Document(
            entity_type="invoice",
            entity_id=invoice.id,
            filename="approval.pdf",
            s3_key="docs/approval.pdf",
            content_type="application/pdf"
        )
        db.add(doc)
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'missing_approval_document']
        assert len(issues) == 0
    
    def test_invoice_without_document_creates_issue(self, db):
        """Test that invoice without approval document creates issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now()
        )
        db.add(invoice)
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'missing_approval_document']
        assert len(issues) == 1
        assert issues[0]['severity'] == 'low'


class TestPaidInvoiceStatuses:
    """Test rules: paid_invoice_missing_paid_date and unpaid_invoice_has_paid_date"""
    
    def test_paid_invoice_with_date_no_issue(self, db):
        """Test that paid invoice with paid_date doesn't create issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now(),
            payment_status="paid",
            paid_date=datetime.now()
        )
        db.add(invoice)
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'paid_invoice_missing_paid_date']
        assert len(issues) == 0
    
    def test_paid_invoice_without_date_creates_issue(self, db):
        """Test that paid invoice without paid_date creates issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now(),
            payment_status="paid",
            paid_date=None  # Missing!
        )
        db.add(invoice)
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'paid_invoice_missing_paid_date']
        assert len(issues) == 1
        assert issues[0]['severity'] == 'medium'
    
    def test_unpaid_invoice_with_date_creates_issue(self, db):
        """Test that unpaid invoice with paid_date creates issue"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        invoice = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD",
            invoice_date=datetime.now(),
            payment_status="unpaid",
            paid_date=datetime.now()  # Shouldn't have this!
        )
        db.add(invoice)
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        issues = [i for i in result['issues'] if i['issue_type'] == 'unpaid_invoice_has_paid_date']
        assert len(issues) == 1
        assert issues[0]['severity'] == 'medium'


class TestDetectionServiceIntegration:
    """Integration tests for DetectionService"""
    
    def test_multiple_issues_detected(self, db):
        """Test that multiple different issues are detected in one run"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        # Issue 1: Amount mismatch
        po1 = PurchaseOrder(
            po_number="PO-001",
            vendor_id=vendor.id,
            total_amount=Decimal("1000.00"),
            currency="USD"
        )
        inv1 = Invoice(
            invoice_number="INV-001",
            vendor_id=vendor.id,
            po_number="PO-001",
            total_amount=Decimal("1500.00"),
            currency="USD",
            invoice_date=datetime.now()
        )
        
        # Issue 2: Currency mismatch
        po2 = PurchaseOrder(
            po_number="PO-002",
            vendor_id=vendor.id,
            total_amount=Decimal("2000.00"),
            currency="USD"
        )
        inv2 = Invoice(
            invoice_number="INV-002",
            vendor_id=vendor.id,
            po_number="PO-002",
            total_amount=Decimal("2000.00"),
            currency="EUR",
            invoice_date=datetime.now()
        )
        
        # Issue 3: Paid invoice missing paid_date
        inv3 = Invoice(
            invoice_number="INV-003",
            vendor_id=vendor.id,
            total_amount=Decimal("500.00"),
            currency="USD",
            invoice_date=datetime.now(),
            payment_status="paid",
            paid_date=None
        )
        
        db.add_all([po1, inv1, po2, inv2, inv3])
        db.commit()
        
        service = DetectionService()
        result = service.run(db)
        
        # Should have at least 3 issues
        assert len(result['issues']) >= 3
        
        # Verify different issue types
        issue_types = [i['issue_type'] for i in result['issues']]
        assert 'invoice_amount_mismatch_po' in issue_types
        assert 'currency_mismatch' in issue_types
        assert 'paid_invoice_missing_paid_date' in issue_types
    
    def test_empty_database_no_issues(self, db):
        """Test that empty database creates no issues"""
        service = DetectionService()
        result = service.run(db)
        
        assert result['issues'] == []
        assert result['count'] == 0
