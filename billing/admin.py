from django.contrib import admin
from .models import DailyBooking, PaymentInstallment, Driver, TripSheet, TripSheetEntry, Client, Invoice, VehicleRate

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
    list_display = ('booking', 'installment_number', 'amount_paid', 'payment_date', 'payment_mode', 'payment_proof')
    list_filter = ('payment_mode', 'payment_date')
    search_fields = ('booking__customer_name', 'notes')
