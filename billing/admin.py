from django.contrib import admin
from .models import (
    DailyBooking, PaymentInstallment, Driver, TripSheet, TripSheetEntry, 
    Client, Invoice, InvoiceItem, VehicleRate, Distributor, DistributorTransaction
)

class PaymentInstallmentInline(admin.TabularInline):
    model = PaymentInstallment
    extra = 1

@admin.register(VehicleRate)
class VehicleRateAdmin(admin.ModelAdmin):
    list_display = ('name', 'base_amount', 'extra_km_rate', 'extra_hr_rate')
    search_fields = ('name',)

@admin.register(DailyBooking)
class DailyBookingAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'customer_phone', 'booking_date', 'total_amount', 'get_total_paid', 'get_balance_due', 'payment_status')
    list_filter = ('payment_status', 'booking_date')
    search_fields = ('customer_name', 'customer_phone', 'remarks')
    inlines = [PaymentInstallmentInline]

    def get_total_paid(self, obj):
        return f"₹{obj.total_paid}"
    get_total_paid.short_description = "Total Paid"

    def get_balance_due(self, obj):
        return f"₹{obj.balance_due}"
    get_balance_due.short_description = "Balance Due"

@admin.register(PaymentInstallment)
class PaymentInstallmentAdmin(admin.ModelAdmin):
    list_display = ('booking', 'installment_number', 'amount_paid', 'payment_date', 'payment_mode')
    list_filter = ('payment_mode', 'payment_date')
    search_fields = ('booking__customer_name', 'notes')

@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_number', 'created_at')
    search_fields = ('name', 'contact_number')

class TripSheetEntryInline(admin.TabularInline):
    model = TripSheetEntry
    extra = 1

@admin.register(TripSheet)
class TripSheetAdmin(admin.ModelAdmin):
    list_display = ('trip_sheet_number', 'client_name', 'car_number', 'driver', 'start_date', 'grand_total_amount')
    list_filter = ('start_date', 'driver')
    search_fields = ('trip_sheet_number', 'client_name', 'car_number')
    inlines = [TripSheetEntryInline]

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_number', 'gst_number', 'company_code')
    search_fields = ('name', 'contact_number', 'company_code')

class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'client_name_snapshot', 'invoice_date', 'grand_total', 'payment_status')
    list_filter = ('payment_status', 'invoice_date')
    search_fields = ('invoice_number', 'client_name_snapshot')
    inlines = [InvoiceItemInline]

class DistributorTransactionInline(admin.TabularInline):
    model = DistributorTransaction
    extra = 1

@admin.register(Distributor)
class DistributorAdmin(admin.ModelAdmin):
    list_display = ('name', 'current_balance')
    search_fields = ('name',)
    inlines = [DistributorTransactionInline]
