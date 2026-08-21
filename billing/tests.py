from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from decimal import Decimal
from billing.models import DailyBooking, PaymentInstallment

class DailyBookingAndInstallmentTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser("Nishanth", "nishanth@divinetravels.com", "Nishanth@123")
        self.client.login(username="Nishanth", password="Nishanth@123")

    def test_booking_creation_and_balance_math(self):
        # 1. Create booking with total 10000 and initial advance 3000
        booking = DailyBooking.objects.create(
            customer_name="John Doe",
            customer_phone="9876543210",
            total_amount=Decimal('10000.00'),
            remarks="Flight + Hotel Package"
        )
        PaymentInstallment.objects.create(
            booking=booking,
            amount_paid=Decimal('3000.00'),
            payment_mode="GPay / UPI",
            notes="Initial Advance"
        )

        booking.refresh_from_db()
        self.assertEqual(booking.total_paid, Decimal('3000.00'))
        self.assertEqual(booking.balance_due, Decimal('7000.00'))
        self.assertEqual(booking.payment_status, 'Partial')

        # 2. Add second installment of 7000
        PaymentInstallment.objects.create(
            booking=booking,
            amount_paid=Decimal('7000.00'),
            payment_mode="Cash",
            notes="Second Installment"
        )

        booking.refresh_from_db()
        self.assertEqual(booking.total_paid, Decimal('10000.00'))
        self.assertEqual(booking.balance_due, Decimal('0.00'))
        self.assertEqual(booking.payment_status, 'Fully Paid')

    def test_create_booking_view_post(self):
        response = self.client.post(reverse('create_booking'), {
            'customer_name': 'Anita Roy',
            'customer_phone': '9123456789',
            'total_amount': '25000.00',
            'remarks': 'Kerala Tour Package',
            'advance_paid': '5000.00',
            'payment_mode': 'GPay / UPI',
            'payment_notes': 'Advance via PhonePe'
        })
        self.assertRedirects(response, reverse('daily_bookings'))
        booking = DailyBooking.objects.get(customer_name='Anita Roy')
        self.assertEqual(booking.total_paid, Decimal('5000.00'))
        self.assertEqual(booking.balance_due, Decimal('20000.00'))
        self.assertEqual(booking.payment_status, 'Partial')

    def test_reports_view(self):
        response = self.client.get(reverse('reports'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Daily & Monthly Collection Reports")
