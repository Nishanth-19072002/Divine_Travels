from django.db import models
from django.utils import timezone
from django.db.models import Max, Sum
from decimal import Decimal

class DailyBooking(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Partial', 'Partial'),
        ('Fully Paid', 'Fully Paid'),
    ]

    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=20)
    booking_date = models.DateField(default=timezone.now)
    remarks = models.TextField(blank=True, null=True, help_text="Booking / Service Details")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Total Charged Amount")
    payment_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-booking_date', '-created_at']

    def __str__(self):
        return f"{self.customer_name} - ₹{self.total_amount} ({self.payment_status})"

    @property
    def total_paid(self):
        total = self.installments.aggregate(models.Sum('amount_paid'))['amount_paid__sum']
        return total if total is not None else Decimal('0.00')

    @property
    def balance_due(self):
        balance = Decimal(str(self.total_amount)) - self.total_paid
        return max(Decimal('0.00'), balance)

    def update_payment_status(self):
        paid = self.total_paid
        total = Decimal(str(self.total_amount))
        
        if paid <= Decimal('0.00'):
            self.payment_status = 'Pending'
        elif paid >= total:
            self.payment_status = 'Fully Paid'
        else:
            self.payment_status = 'Partial'
        self.save()


class PaymentInstallment(models.Model):
    PAYMENT_MODE_CHOICES = [
        ('GPay / UPI', 'GPay / UPI'),
        ('Cash', 'Cash'),
        ('Bank Transfer', 'Bank Transfer'),
        ('Card', 'Card'),
        ('Other', 'Other'),
    ]

    booking = models.ForeignKey(DailyBooking, on_delete=models.CASCADE, related_name='installments')
    installment_number = models.PositiveIntegerField(default=1)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateField(default=timezone.now)
    payment_mode = models.CharField(max_length=50, choices=PAYMENT_MODE_CHOICES, default='GPay / UPI')
    payment_proof = models.ImageField(upload_to='payment_proofs/', blank=True, null=True, help_text="GPay/UPI screenshot or receipt")
    notes = models.CharField(max_length=255, blank=True, null=True, help_text="Reference/Txn ID or remark")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['installment_number', 'created_at']

    def __str__(self):
        return f"Installment #{self.installment_number} - ₹{self.amount_paid} for {self.booking.customer_name}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        if is_new and not self.installment_number:
            existing_count = self.booking.installments.count()
            self.installment_number = existing_count + 1
        super().save(*args, **kwargs)
        # Auto-update status of parent booking
        self.booking.update_payment_status()


class Driver(models.Model):
    name = models.CharField(max_length=150, unique=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.contact_number})"


class VehicleRate(models.Model):
    name = models.CharField(max_length=50, unique=True)
    base_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    extra_km_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    extra_hr_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    def __str__(self):
        return self.name

class TripSheet(models.Model):
    vehicle = models.ForeignKey(VehicleRate, on_delete=models.SET_NULL, null=True, blank=True)

    client_name = models.CharField(max_length=200)
    client_phone = models.CharField(max_length=50, blank=True, null=True)
    ordered_by = models.CharField(max_length=200, blank=True, null=True)
    ordered_by_phone = models.CharField(max_length=50, blank=True, null=True)
    client_gst = models.CharField(max_length=50, blank=True, null=True)
    contact_details = models.CharField(max_length=100, blank=True, null=True)
    company_code = models.CharField(max_length=100, blank=True, null=True)
    
    trip_sheet_number = models.PositiveIntegerField(unique=True, blank=True, null=True)
    
    # Agency / Header Details for the specific trip sheet printout
    agency_name = models.CharField(max_length=200, default='DIVINE TRAVELS')
    agency_address = models.TextField(default='A/9 Pancharatna Building,\nBehind Borker Super Stores, Margao - Goa')
    agency_contact = models.CharField(max_length=100, default='Mob.: 9422061916 / 9527762817')
    agency_email = models.CharField(max_length=100, default='E-mail: divineservices@gmail.com')
    
    driver = models.ForeignKey(Driver, on_delete=models.SET_NULL, null=True, related_name='trip_sheets')
    
    car_number = models.CharField(max_length=50)
    
    start_date = models.DateField(default=timezone.now)
    total_kms = models.IntegerField(default=0)
    total_hrs = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    extra_km_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    extra_hr_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    # Financial Totals
    grand_extra_kms = models.IntegerField(default=0)
    grand_extra_hrs = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_extra_kms_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_extra_hrs_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_basic_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_misc_charges = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_night_charges = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    grand_total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    remarks = models.TextField(blank=True, null=True)
    proof_document = models.FileField(upload_to='trip_sheets/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-trip_sheet_number', '-created_at']

    def __str__(self):
        return f"Trip {self.trip_sheet_number:03d}: {self.client_name}"

    def save(self, *args, **kwargs):
        if not self.trip_sheet_number:
            last_sheet = TripSheet.objects.order_by('-trip_sheet_number').first()
            if last_sheet and last_sheet.trip_sheet_number:
                self.trip_sheet_number = last_sheet.trip_sheet_number + 1
            else:
                self.trip_sheet_number = 1
        super().save(*args, **kwargs)


class TripSheetEntry(models.Model):
    trip_sheet = models.ForeignKey(TripSheet, on_delete=models.CASCADE, related_name='entries')
    
    entry_date = models.DateField(blank=True, null=True)
    start_time = models.TimeField(blank=True, null=True)
    close_time = models.TimeField(blank=True, null=True)
    
    start_kms = models.IntegerField(default=0)
    close_kms = models.IntegerField(default=0)
    total_kms = models.IntegerField(default=0)
    total_hrs = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    
    # Financial Row Details
    extra_kms = models.IntegerField(default=0)
    extra_hrs = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    extra_kms_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    extra_hrs_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    basic_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    misc_charges = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    night_charges = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    row_total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    def __str__(self):
        return f"Entry for Trip {self.trip_sheet.trip_sheet_number}"


class Client(models.Model):
    name = models.CharField(max_length=200, unique=True)
    contact_number = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    company_code = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    invoice_number = models.PositiveIntegerField(unique=True, blank=True, null=True)
    trip_sheet = models.OneToOneField(TripSheet, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice')
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    
    invoice_date = models.DateField(default=timezone.now)
    
    # Provider Details
    provider_name = models.CharField(max_length=200, default='DIVINE TRAVELS')
    provider_address = models.TextField(default='A/9 Pancharatna Building,\nBehind Borker Super Stores, Margao - Goa')
    provider_contact = models.CharField(max_length=100, default='Mob.: 9422061916 / 9527762817')
    provider_email = models.CharField(max_length=100, default='E-mail: divineservices@gmail.com')
    provider_gst = models.CharField(max_length=50, blank=True, null=True)
    provider_pan = models.CharField(max_length=50, blank=True, null=True, default='AQSPK9476G')
    provider_bank_details = models.TextField(blank=True, null=True)
    sac_code = models.CharField(max_length=50, default='996601')
    
    # Client/Company Details Snapshot
    client_name_snapshot = models.CharField(max_length=200) # This is the Company Name
    client_address_snapshot = models.TextField(blank=True, null=True)
    client_gst_snapshot = models.CharField(max_length=50, blank=True, null=True)
    company_code_snapshot = models.CharField(max_length=100, blank=True, null=True)
    billed_client_name = models.CharField(max_length=200, blank=True, null=True) # Ordered By
    billed_customer_name = models.CharField(max_length=200, blank=True, null=True) # Client Name
    
    # Financials
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    cgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    sgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    igst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    
    cgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    sgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    igst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Payment Tracking
    PAYMENT_CHOICES = (
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
    )
    payment_status = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='PENDING')
    payment_proof = models.FileField(upload_to='invoice_payments/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-invoice_number']

    def __str__(self):
        return f"Invoice {self.invoice_number:03d} - {self.client_name_snapshot}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            last_inv = Invoice.objects.order_by('-invoice_number').first()
            if last_inv and last_inv.invoice_number:
                self.invoice_number = last_inv.invoice_number + 1
            else:
                self.invoice_number = 1
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'))
    rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"{self.description} for INV-{self.invoice.invoice_number:03d}"

class Distributor(models.Model):
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def current_balance(self):
        advances = self.transactions.filter(transaction_type='ADVANCE').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        repayments = self.transactions.filter(transaction_type='REPAYMENT').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        return advances - repayments
        
    @property
    def balance_29(self):
        advances = self.transactions.filter(transaction_type='ADVANCE', account='29').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        repayments = self.transactions.filter(transaction_type='REPAYMENT', account='29').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        return advances - repayments

    @property
    def balance_71(self):
        advances = self.transactions.filter(transaction_type='ADVANCE', account='71').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        repayments = self.transactions.filter(transaction_type='REPAYMENT', account='71').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        return advances - repayments
        
    @property
    def balance_other(self):
        advances = self.transactions.exclude(account__in=['29', '71']).filter(transaction_type='ADVANCE').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        repayments = self.transactions.exclude(account__in=['29', '71']).filter(transaction_type='REPAYMENT').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        return advances - repayments

    def __str__(self):
        return self.name


class DistributorTransaction(models.Model):
    TRANSACTION_TYPES = (
        ('ADVANCE', 'Advance Received'),
        ('REPAYMENT', 'Repayment Made'),
    )
    ACCOUNT_CHOICES = (
        ('29', 'Account 29'),
        ('71', 'Account 71'),
        ('OTHER', 'Other / Cash'),
    )
    distributor = models.ForeignKey(Distributor, on_delete=models.CASCADE, related_name='transactions')
    date = models.DateField(default=timezone.now)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    account = models.CharField(max_length=20, choices=ACCOUNT_CHOICES, default='OTHER')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True, null=True, help_text="Bank details, how it was credited, etc.")
    payment_proof = models.FileField(upload_to='distributor_proofs/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.transaction_type} of {self.amount} for {self.distributor.name}"
