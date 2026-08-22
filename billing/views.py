from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q, F
from django.utils import timezone
from decimal import Decimal
import datetime

from .models import DailyBooking, PaymentInstallment, Driver, TripSheet, TripSheetEntry, Client, Invoice, VehicleRate, InvoiceItem

def index_view(request):
    """
    Public landing page for Divine Travels.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password. Please try again.")

    return render(request, 'billing/index.html')


def login_view(request):
    """
    Dedicated login page.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Logged in successfully as {user.username}.")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid credentials. Please verify your details.")

    return render(request, 'billing/login.html')


def logout_view(request):
    """
    Staff Logout.
    """
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('index')


@login_required
def dashboard_view(request):
    """
    Main Dashboard Overview: Aggregates specific metrics requested by the user.
    """
    from .models import Invoice, DailyBooking, TripSheet, Distributor, PaymentInstallment
    from django.db.models import Sum, Q
    import datetime
    from decimal import Decimal
    
    # --- 1. Daily Booking Entries ---
    all_bookings = DailyBooking.objects.all()
    db_total_bookings = all_bookings.count()
    
    db_total_charged = all_bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
    db_collected_amount = PaymentInstallment.objects.aggregate(Sum('amount_paid'))['amount_paid__sum'] or Decimal('0.00')
    db_pending_balance = max(Decimal('0.00'), db_total_charged - db_collected_amount)
    
    db_pending_clients_count = all_bookings.filter(
        Q(payment_status='Pending') | Q(payment_status='Partial')
    ).count()

    # --- 2. Trip Sheets ---
    all_trips = TripSheet.objects.all()
    ts_total_trips = all_trips.count()
    ts_invoiced = all_trips.filter(invoice__isnull=False).count()
    ts_not_invoiced = all_trips.filter(invoice__isnull=True).count()

    # --- 3. Billing and Invoices ---
    all_invoices = Invoice.objects.all()
    inv_total_invoices = all_invoices.count()
    inv_completed = all_invoices.filter(payment_status='COMPLETED').count()
    inv_not_completed = all_invoices.filter(
        Q(payment_status='PENDING') | Q(payment_status='Partial')
    ).count()
    inv_total_amount = all_invoices.aggregate(Sum('grand_total'))['grand_total__sum'] or Decimal('0.00')

    # --- 4. Distributor Accounts ---
    distributors = list(Distributor.objects.all())
    dist_total_count = len(distributors)
    
    distributor_balances = []
    for dist in distributors:
        distributor_balances.append({
            'name': dist.name,
            'balance': dist.current_balance
        })

    context = {
        'active_tab': 'dashboard',
        
        # Daily Bookings
        'db_total_bookings': db_total_bookings,
        'db_collected_amount': db_collected_amount,
        'db_pending_balance': db_pending_balance,
        'db_pending_clients_count': db_pending_clients_count,
        
        # Trip Sheets
        'ts_total_trips': ts_total_trips,
        'ts_invoiced': ts_invoiced,
        'ts_not_invoiced': ts_not_invoiced,
        
        # Invoices
        'inv_total_invoices': inv_total_invoices,
        'inv_completed': inv_completed,
        'inv_not_completed': inv_not_completed,
        'inv_total_amount': inv_total_amount,
        
        # Distributors
        'dist_total_count': dist_total_count,
        'distributor_balances': distributor_balances,
    }
    return render(request, 'billing/dashboard.html', context)


@login_required
def daily_bookings_view(request):
    """
    Daily Booking Entries Tab & Customer Follow-up List.
    """
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('q', '').strip()
    start_date_q = request.GET.get('start_date', '').strip()
    end_date_q = request.GET.get('end_date', '').strip()

    bookings = DailyBooking.objects.all()

    # Search filter
    if search_query:
        bookings = bookings.filter(
            Q(customer_name__icontains=search_query) |
            Q(customer_phone__icontains=search_query) |
            Q(remarks__icontains=search_query)
        )

    # Status filter
    if status_filter == 'pending':
        bookings = bookings.filter(Q(payment_status='Pending') | Q(payment_status='Partial'))
    elif status_filter == 'fully_paid':
        bookings = bookings.filter(payment_status='Fully Paid')

    # Date filter
    if start_date_q and end_date_q:
        bookings = bookings.filter(booking_date__range=[start_date_q, end_date_q])
    elif start_date_q:
        bookings = bookings.filter(booking_date__gte=start_date_q)
    elif end_date_q:
        bookings = bookings.filter(booking_date__lte=end_date_q)

    # Summary Stats
    all_bookings = DailyBooking.objects.all()
    total_charged = all_bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
    total_collected = PaymentInstallment.objects.aggregate(Sum('amount_paid'))['amount_paid__sum'] or Decimal('0.00')
    total_pending_balance = max(Decimal('0.00'), total_charged - total_collected)
    pending_customers_count = all_bookings.filter(Q(payment_status='Pending') | Q(payment_status='Partial')).count()

    context = {
        'active_tab': 'daily_bookings',
        'bookings': bookings,
        'status_filter': status_filter,
        'search_query': search_query,
        'total_bookings_count': all_bookings.count(),
        'total_charged': total_charged,
        'total_collected': total_collected,
        'total_pending_balance': total_pending_balance,
        'pending_customers_count': pending_customers_count,
        'today_date': timezone.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'billing/daily_bookings.html', context)


@login_required
def create_booking_view(request):
    """
    Handle creation of a new Daily Booking with optional initial advance payment & proof upload.
    """
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        booking_date = request.POST.get('booking_date') or timezone.now().date()
        remarks = request.POST.get('remarks', '').strip()
        total_amount_raw = request.POST.get('total_amount', '0')

        try:
            total_amount = Decimal(total_amount_raw)
        except Exception:
            messages.error(request, "Invalid total amount enterered.")
            return redirect('daily_bookings')

        booking = DailyBooking.objects.create(
            customer_name=customer_name,
            customer_phone=customer_phone,
            booking_date=booking_date,
            remarks=remarks,
            total_amount=total_amount
        )

        # Check if initial advance was provided
        advance_paid_raw = request.POST.get('advance_paid', '0').strip()
        if advance_paid_raw:
            try:
                advance_paid = Decimal(advance_paid_raw)
                if advance_paid > Decimal('0.00'):
                    payment_mode = request.POST.get('payment_mode', 'GPay / UPI')
                    notes = request.POST.get('payment_notes', 'Initial Advance')
                    payment_proof = request.FILES.get('payment_proof')

                    PaymentInstallment.objects.create(
                        booking=booking,
                        installment_number=1,
                        amount_paid=advance_paid,
                        payment_date=booking_date,
                        payment_mode=payment_mode,
                        payment_proof=payment_proof,
                        notes=notes
                    )
            except Exception as e:
                messages.warning(request, f"Booking created, but advance payment error: {e}")

        booking.update_payment_status()
        messages.success(request, f"Booking for '{customer_name}' added successfully!")
        return redirect('daily_bookings')

    return redirect('daily_bookings')


@login_required
def edit_booking_view(request, booking_id):
    """
    Handle editing of an existing Daily Booking entry.
    """
    booking = get_object_or_404(DailyBooking, id=booking_id)
    if request.method == 'POST':
        booking.customer_name = request.POST.get('customer_name', '').strip()
        booking.customer_phone = request.POST.get('customer_phone', '').strip()
        booking.booking_date = request.POST.get('booking_date') or booking.booking_date
        booking.remarks = request.POST.get('remarks', '').strip()
        
        total_amount_raw = request.POST.get('total_amount', '0')
        try:
            booking.total_amount = Decimal(total_amount_raw)
        except Exception:
            messages.error(request, "Invalid total amount entered.")
            return redirect('daily_bookings')
            
        booking.save()
        booking.update_payment_status()
        messages.success(request, f"Booking for '{booking.customer_name}' updated successfully!")
        
    return redirect('daily_bookings')
@login_required
def add_installment_view(request, booking_id):
    """
    Add a new payment installment to an existing booking.
    """
    booking = get_object_or_404(DailyBooking, id=booking_id)

    if request.method == 'POST':
        amount_paid_raw = request.POST.get('amount_paid', '0').strip()
        payment_date = request.POST.get('payment_date') or timezone.now().date()
        payment_mode = request.POST.get('payment_mode', 'GPay / UPI')
        notes = request.POST.get('notes', '').strip()
        payment_proof = request.FILES.get('payment_proof')

        try:
            amount_paid = Decimal(amount_paid_raw)
            if amount_paid <= Decimal('0.00'):
                messages.error(request, "Please enter an amount greater than zero.")
                return redirect('daily_bookings')

            PaymentInstallment.objects.create(
                booking=booking,
                amount_paid=amount_paid,
                payment_date=payment_date,
                payment_mode=payment_mode,
                payment_proof=payment_proof,
                notes=notes
            )
            messages.success(request, f"Added installment of ₹{amount_paid} for {booking.customer_name}. Balance is now ₹{booking.balance_due}.")
        except Exception as e:
            messages.error(request, f"Failed to record installment: {e}")

    return redirect('daily_bookings')


@login_required
def mark_fully_paid_view(request, booking_id):
    """
    Settle remaining balance in full for a booking.
    """
    booking = get_object_or_404(DailyBooking, id=booking_id)
    balance = booking.balance_due

    if balance <= Decimal('0.00'):
        messages.info(request, f"Booking for {booking.customer_name} is already fully paid!")
        return redirect('daily_bookings')

    payment_mode = request.POST.get('payment_mode', 'Cash') if request.method == 'POST' else 'Cash'
    notes = "Full Final Payment Settle"

    PaymentInstallment.objects.create(
        booking=booking,
        amount_paid=balance,
        payment_date=timezone.now().date(),
        payment_mode=payment_mode,
        notes=notes
    )
    messages.success(request, f"Booking for {booking.customer_name} marked as Fully Paid! Balance settled.")
    return redirect('daily_bookings')


@login_required
def booking_detail_view(request, booking_id):
    """
    Detailed Timeline View of Booking & Installments (including GPay screenshot proofs).
    """
    booking = get_object_or_404(DailyBooking, id=booking_id)
    installments = booking.installments.all()

    context = {
        'active_tab': 'daily_bookings',
        'booking': booking,
        'installments': installments,
        'today_date': timezone.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'billing/booking_detail.html', context)


@login_required
def delete_booking_view(request, booking_id):
    """
    Delete a booking entry.
    """
    booking = get_object_or_404(DailyBooking, id=booking_id)
    name = booking.customer_name
    booking.delete()
    messages.success(request, f"Booking entry for '{name}' deleted.")
    return redirect('daily_bookings')


@login_required
def reports_view(request):
    """
    Daily & Monthly Collection & Booking Reports.
    """
    month_filter = request.GET.get('month') # e.g. "2026-08"
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    installments = PaymentInstallment.objects.select_related('booking').all()
    bookings = DailyBooking.objects.all()

    if month_filter:
        try:
            year, month = map(int, month_filter.split('-'))
            installments = installments.filter(payment_date__year=year, payment_date__month=month)
            bookings = bookings.filter(booking_date__year=year, booking_date__month=month)
        except Exception:
            pass
    elif start_date and end_date:
        installments = installments.filter(payment_date__range=[start_date, end_date])
        bookings = bookings.filter(booking_date__range=[start_date, end_date])

    total_collections = installments.aggregate(Sum('amount_paid'))['amount_paid__sum'] or Decimal('0.00')
    total_booked_value = bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')

    context = {
        'active_tab': 'reports',
        'installments': installments,
        'bookings': bookings,
        'total_collections': total_collections,
        'total_booked_value': total_booked_value,
        'month_filter': month_filter or '',
        'start_date': start_date or '',
        'end_date': end_date or '',
    }
    return render(request, 'billing/reports.html', context)


@login_required
def trip_sheets_view(request):
    """
    Trip Sheets Tab.
    """
    trip_sheets = TripSheet.objects.prefetch_related('entries').all()
    
    query = request.GET.get('q', '').strip()
    if query:
        # Search across requested fields
        q_objects = Q(client_name__icontains=query) | \
                    Q(ordered_by__icontains=query) | \
                    Q(driver__name__icontains=query) | \
                    Q(car_number__icontains=query) | \
                    Q(driver__contact_number__icontains=query) | \
                    Q(company_code__icontains=query)
        
        # If query is a number, it could be trip_sheet_number
        if query.isdigit():
            q_objects |= Q(trip_sheet_number=int(query))
            
        # Try to parse date
        try:
            date_obj = datetime.datetime.strptime(query, '%Y-%m-%d').date()
            q_objects |= Q(start_date=date_obj)
        except ValueError:
            # Also try matching like '21 Aug' etc
            pass
            
        trip_sheets = trip_sheets.filter(q_objects)
    start_date_q = request.GET.get('start_date', '').strip()
    end_date_q = request.GET.get('end_date', '').strip()
    
    if start_date_q and end_date_q:
        trip_sheets = trip_sheets.filter(start_date__range=[start_date_q, end_date_q])
    elif start_date_q:
        trip_sheets = trip_sheets.filter(start_date__gte=start_date_q)
    elif end_date_q:
        trip_sheets = trip_sheets.filter(start_date__lte=end_date_q)
        
    drivers = Driver.objects.all()
    vehicles = VehicleRate.objects.all()
    
    context = {
        'active_tab': 'trip_sheets',
        'trip_sheets': trip_sheets,
        'drivers': drivers,
        'vehicles': vehicles,
        'today_date': timezone.now().strftime('%Y-%m-%d'),
        'search_query': query,
    }
    return render(request, 'billing/trip_sheets.html', context)


@login_required
def create_trip_sheet_view(request):
    if request.method == 'POST':
        client_name = request.POST.get('client_name', '').strip()
        client_phone = request.POST.get('client_phone', '').strip()
        ordered_by = request.POST.get('ordered_by', '').strip()
        ordered_by_phone = request.POST.get('ordered_by_phone', '').strip()
        client_gst = request.POST.get('client_gst', '').strip()
        contact_details = request.POST.get('contact_details', '').strip()
        company_code = request.POST.get('company_code', '').strip()
        
        agency_name = request.POST.get('agency_name', 'DIVINE TRAVELS').strip()
        agency_address = request.POST.get('agency_address', 'A/9 Pancharatna Building,\nBehind Borker Super Stores, Margao - Goa').strip()
        agency_contact = request.POST.get('agency_contact', 'Mob.: 9422061916 / 9527762817').strip()
        agency_email = request.POST.get('agency_email', 'E-mail: divineservices@gmail.com').strip()
        
        driver_id = request.POST.get('driver_id')
        new_driver_name = request.POST.get('new_driver_name', '').strip()
        new_driver_contact = request.POST.get('new_driver_contact', '').strip()
        
        driver = None
        if driver_id:
            driver = Driver.objects.filter(id=driver_id).first()
        elif new_driver_name:
            driver, created = Driver.objects.get_or_create(
                name=new_driver_name,
                defaults={'contact_number': new_driver_contact}
            )

        vehicle_id = request.POST.get('vehicle_id')
        vehicle = VehicleRate.objects.filter(id=vehicle_id).first() if vehicle_id else None
        car_number = request.POST.get('car_number', '').strip()
        start_date = request.POST.get('start_date') or timezone.now().date()
        
        extra_km_rate = Decimal(request.POST.get('extra_km_rate') or '0.00')
        extra_hr_rate = Decimal(request.POST.get('extra_hr_rate') or '0.00')
        
        remarks = request.POST.get('remarks', '').strip()
        proof_document = request.FILES.get('proof_document')

        trip_sheet = TripSheet.objects.create(
            client_name=client_name,
            client_phone=client_phone,
            ordered_by=ordered_by,
            ordered_by_phone=ordered_by_phone,
            client_gst=client_gst,
            contact_details=contact_details,
            company_code=company_code,
            agency_name=agency_name,
            agency_address=agency_address,
            agency_contact=agency_contact,
            agency_email=agency_email,
            driver=driver,
            vehicle=vehicle,
            car_number=car_number,
            start_date=start_date,
            extra_km_rate=extra_km_rate,
            extra_hr_rate=extra_hr_rate,
            remarks=remarks,
            proof_document=proof_document
        )

        # Handle multiple entries
        entry_dates = request.POST.getlist('entry_date[]')
        start_times = request.POST.getlist('start_time[]')
        close_times = request.POST.getlist('close_time[]')
        start_kms_list = request.POST.getlist('start_kms[]')
        close_kms_list = request.POST.getlist('close_kms[]')
        total_kms_list = request.POST.getlist('total_kms[]')
        total_hrs_list = request.POST.getlist('total_hrs[]')
        
        extra_kms_list = request.POST.getlist('extra_kms[]')
        extra_hrs_list = request.POST.getlist('extra_hrs[]')
        extra_kms_amt_list = request.POST.getlist('extra_kms_amount[]')
        extra_hrs_amt_list = request.POST.getlist('extra_hrs_amount[]')
        basic_amt_list = request.POST.getlist('basic_amount[]')
        misc_charges_list = request.POST.getlist('misc_charges[]')
        night_charges_list = request.POST.getlist('night_charges[]')
        row_total_list = request.POST.getlist('row_total_amount[]')

        grand_total_kms = 0
        grand_total_hrs = Decimal('0.00')
        grand_extra_kms = 0
        grand_extra_hrs = Decimal('0.00')
        grand_extra_kms_amt = Decimal('0.00')
        grand_extra_hrs_amt = Decimal('0.00')
        grand_basic_amt = Decimal('0.00')
        grand_misc = Decimal('0.00')
        grand_night = Decimal('0.00')
        grand_total_amt = Decimal('0.00')

        for i in range(len(start_kms_list)):
            start_km = int(start_kms_list[i] or 0)
            close_km = int(close_kms_list[i] or 0)
            tot_km = int(total_kms_list[i] or 0)
            
            s_time = start_times[i] if i < len(start_times) and start_times[i] else None
            c_time = close_times[i] if i < len(close_times) and close_times[i] else None
            e_date = entry_dates[i] if i < len(entry_dates) and entry_dates[i] else None
            t_hrs = Decimal(total_hrs_list[i] or '0.00') if i < len(total_hrs_list) else Decimal('0.00')
            
            e_kms = int(extra_kms_list[i] or 0) if i < len(extra_kms_list) else 0
            e_hrs = Decimal(extra_hrs_list[i] or '0.00') if i < len(extra_hrs_list) else Decimal('0.00')
            e_kms_amt = Decimal(extra_kms_amt_list[i] or '0.00') if i < len(extra_kms_amt_list) else Decimal('0.00')
            e_hrs_amt = Decimal(extra_hrs_amt_list[i] or '0.00') if i < len(extra_hrs_amt_list) else Decimal('0.00')
            b_amt = Decimal(basic_amt_list[i] or '0.00') if i < len(basic_amt_list) else Decimal('0.00')
            m_chg = Decimal(misc_charges_list[i] or '0.00') if i < len(misc_charges_list) else Decimal('0.00')
            n_chg = Decimal(night_charges_list[i] or '0.00') if i < len(night_charges_list) else Decimal('0.00')
            r_tot = Decimal(row_total_list[i] or '0.00') if i < len(row_total_list) else Decimal('0.00')

            # Only save rows that have some valid data (e.g., KMs > 0 or time is set or amounts exist)
            if start_km > 0 or close_km > 0 or s_time or c_time or e_date or r_tot > 0:
                TripSheetEntry.objects.create(
                    trip_sheet=trip_sheet,
                    entry_date=e_date,
                    start_time=s_time,
                    close_time=c_time,
                    start_kms=start_km,
                    close_kms=close_km,
                    total_kms=tot_km,
                    total_hrs=t_hrs,
                    extra_kms=e_kms,
                    extra_hrs=e_hrs,
                    extra_kms_amount=e_kms_amt,
                    extra_hrs_amount=e_hrs_amt,
                    basic_amount=b_amt,
                    misc_charges=m_chg,
                    night_charges=n_chg,
                    row_total_amount=r_tot
                )
                grand_total_kms += tot_km
                grand_total_hrs += t_hrs
                grand_extra_kms += e_kms
                grand_extra_hrs += e_hrs
                grand_extra_kms_amt += e_kms_amt
                grand_extra_hrs_amt += e_hrs_amt
                grand_basic_amt += b_amt
                grand_misc += m_chg
                grand_night += n_chg
                grand_total_amt += r_tot

        # Update grand totals on the trip sheet
        manual_kms = request.POST.get('grand_total_kms')
        manual_hrs = request.POST.get('grand_total_hrs')
        trip_sheet.total_kms = int(manual_kms) if manual_kms and manual_kms.strip() else grand_total_kms
        trip_sheet.total_hrs = Decimal(manual_hrs) if manual_hrs and manual_hrs.strip() else grand_total_hrs
        trip_sheet.grand_extra_kms = grand_extra_kms
        trip_sheet.grand_extra_hrs = grand_extra_hrs
        trip_sheet.grand_extra_kms_amount = grand_extra_kms_amt
        trip_sheet.grand_extra_hrs_amount = grand_extra_hrs_amt
        trip_sheet.grand_basic_amount = grand_basic_amt
        trip_sheet.grand_misc_charges = grand_misc
        trip_sheet.grand_night_charges = grand_night
        
        manual_gtotal = request.POST.get('grand_total_amount')
        trip_sheet.grand_total_amount = Decimal(manual_gtotal) if manual_gtotal and manual_gtotal.strip() else grand_total_amt
        trip_sheet.save()
        
        messages.success(request, f"Trip sheet for {client_name} created successfully.")
        return redirect('trip_sheets')
    return redirect('trip_sheets')


@login_required
def view_trip_sheet_view(request, trip_id):
    trip_sheet = get_object_or_404(TripSheet, id=trip_id)
    drivers = Driver.objects.all()
    vehicles = VehicleRate.objects.all()
    context = {
        'active_tab': 'trip_sheets',
        'trip': trip_sheet,
        'drivers': drivers,
        'vehicles': vehicles,
        'today_date': trip_sheet.start_date.strftime('%Y-%m-%d') if trip_sheet.start_date else timezone.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'billing/view_trip_sheet.html', context)


@login_required
def edit_trip_sheet_view(request, trip_id):
    trip_sheet = get_object_or_404(TripSheet, id=trip_id)
    
    if request.method == 'POST':
        trip_sheet.client_name = request.POST.get('client_name', '').strip()
        trip_sheet.client_phone = request.POST.get('client_phone', '').strip()
        trip_sheet.ordered_by = request.POST.get('ordered_by', '').strip()
        trip_sheet.ordered_by_phone = request.POST.get('ordered_by_phone', '').strip()
        trip_sheet.client_gst = request.POST.get('client_gst', '').strip()
        trip_sheet.contact_details = request.POST.get('contact_details', '').strip()
        trip_sheet.company_code = request.POST.get('company_code', '').strip()
        
        trip_sheet.agency_name = request.POST.get('agency_name', 'DIVINE TRAVELS').strip()
        trip_sheet.agency_address = request.POST.get('agency_address', 'A/9 Pancharatna Building,\nBehind Borker Super Stores, Margao - Goa').strip()
        trip_sheet.agency_contact = request.POST.get('agency_contact', 'Mob.: 9422061916 / 9527762817').strip()
        trip_sheet.agency_email = request.POST.get('agency_email', 'E-mail: divineservices@gmail.com').strip()
        
        driver_id = request.POST.get('driver_id')
        new_driver_name = request.POST.get('new_driver_name', '').strip()
        new_driver_contact = request.POST.get('new_driver_contact', '').strip()
        
        if driver_id:
            trip_sheet.driver = Driver.objects.filter(id=driver_id).first()
        elif new_driver_name:
            driver, created = Driver.objects.get_or_create(
                name=new_driver_name,
                defaults={'contact_number': new_driver_contact}
            )
            trip_sheet.driver = driver

        vehicle_id = request.POST.get('vehicle_id')
        if vehicle_id:
            trip_sheet.vehicle = VehicleRate.objects.filter(id=vehicle_id).first()
        else:
            trip_sheet.vehicle = None
            
        trip_sheet.car_number = request.POST.get('car_number', '').strip()
        trip_sheet.start_date = request.POST.get('start_date') or timezone.now().date()
        trip_sheet.extra_km_rate = Decimal(request.POST.get('extra_km_rate') or '0.00')
        trip_sheet.extra_hr_rate = Decimal(request.POST.get('extra_hr_rate') or '0.00')
        trip_sheet.remarks = request.POST.get('remarks', '').strip()
        
        proof_document = request.FILES.get('proof_document')
        if proof_document:
            trip_sheet.proof_document = proof_document

        # Handle multiple entries - Delete existing and recreate
        trip_sheet.entries.all().delete()
        
        entry_dates = request.POST.getlist('entry_date[]')
        start_times = request.POST.getlist('start_time[]')
        close_times = request.POST.getlist('close_time[]')
        start_kms_list = request.POST.getlist('start_kms[]')
        close_kms_list = request.POST.getlist('close_kms[]')
        total_kms_list = request.POST.getlist('total_kms[]')
        total_hrs_list = request.POST.getlist('total_hrs[]')
        
        extra_kms_list = request.POST.getlist('extra_kms[]')
        extra_hrs_list = request.POST.getlist('extra_hrs[]')
        extra_kms_amt_list = request.POST.getlist('extra_kms_amount[]')
        extra_hrs_amt_list = request.POST.getlist('extra_hrs_amount[]')
        basic_amt_list = request.POST.getlist('basic_amount[]')
        misc_charges_list = request.POST.getlist('misc_charges[]')
        night_charges_list = request.POST.getlist('night_charges[]')
        row_total_list = request.POST.getlist('row_total_amount[]')

        grand_total_kms = 0
        grand_total_hrs = Decimal('0.00')
        grand_extra_kms = 0
        grand_extra_hrs = Decimal('0.00')
        grand_extra_kms_amt = Decimal('0.00')
        grand_extra_hrs_amt = Decimal('0.00')
        grand_basic_amt = Decimal('0.00')
        grand_misc = Decimal('0.00')
        grand_night = Decimal('0.00')
        grand_total_amt = Decimal('0.00')

        for i in range(len(start_kms_list)):
            start_km = int(start_kms_list[i] or 0)
            close_km = int(close_kms_list[i] or 0)
            tot_km = int(total_kms_list[i] or 0)
            
            s_time = start_times[i] if i < len(start_times) and start_times[i] else None
            c_time = close_times[i] if i < len(close_times) and close_times[i] else None
            e_date = entry_dates[i] if i < len(entry_dates) and entry_dates[i] else None
            t_hrs = Decimal(total_hrs_list[i] or '0.00') if i < len(total_hrs_list) else Decimal('0.00')
            
            e_kms = int(extra_kms_list[i] or 0) if i < len(extra_kms_list) else 0
            e_hrs = Decimal(extra_hrs_list[i] or '0.00') if i < len(extra_hrs_list) else Decimal('0.00')
            e_kms_amt = Decimal(extra_kms_amt_list[i] or '0.00') if i < len(extra_kms_amt_list) else Decimal('0.00')
            e_hrs_amt = Decimal(extra_hrs_amt_list[i] or '0.00') if i < len(extra_hrs_amt_list) else Decimal('0.00')
            b_amt = Decimal(basic_amt_list[i] or '0.00') if i < len(basic_amt_list) else Decimal('0.00')
            m_chg = Decimal(misc_charges_list[i] or '0.00') if i < len(misc_charges_list) else Decimal('0.00')
            n_chg = Decimal(night_charges_list[i] or '0.00') if i < len(night_charges_list) else Decimal('0.00')
            r_tot = Decimal(row_total_list[i] or '0.00') if i < len(row_total_list) else Decimal('0.00')

            if start_km > 0 or close_km > 0 or s_time or c_time or e_date or r_tot > 0:
                TripSheetEntry.objects.create(
                    trip_sheet=trip_sheet,
                    entry_date=e_date,
                    start_time=s_time,
                    close_time=c_time,
                    start_kms=start_km,
                    close_kms=close_km,
                    total_kms=tot_km,
                    total_hrs=t_hrs,
                    extra_kms=e_kms,
                    extra_hrs=e_hrs,
                    extra_kms_amount=e_kms_amt,
                    extra_hrs_amount=e_hrs_amt,
                    basic_amount=b_amt,
                    misc_charges=m_chg,
                    night_charges=n_chg,
                    row_total_amount=r_tot
                )
                grand_total_kms += tot_km
                grand_total_hrs += t_hrs
                grand_extra_kms += e_kms
                grand_extra_hrs += e_hrs
                grand_extra_kms_amt += e_kms_amt
                grand_extra_hrs_amt += e_hrs_amt
                grand_basic_amt += b_amt
                grand_misc += m_chg
                grand_night += n_chg
                grand_total_amt += r_tot

        manual_kms = request.POST.get('grand_total_kms')
        manual_hrs = request.POST.get('grand_total_hrs')
        trip_sheet.total_kms = int(manual_kms) if manual_kms and manual_kms.strip() else grand_total_kms
        trip_sheet.total_hrs = Decimal(manual_hrs) if manual_hrs and manual_hrs.strip() else grand_total_hrs
        trip_sheet.grand_extra_kms = grand_extra_kms
        trip_sheet.grand_extra_hrs = grand_extra_hrs
        trip_sheet.grand_extra_kms_amount = grand_extra_kms_amt
        trip_sheet.grand_extra_hrs_amount = grand_extra_hrs_amt
        trip_sheet.grand_basic_amount = grand_basic_amt
        trip_sheet.grand_misc_charges = grand_misc
        trip_sheet.grand_night_charges = grand_night
        
        manual_gtotal = request.POST.get('grand_total_amount')
        trip_sheet.grand_total_amount = Decimal(manual_gtotal) if manual_gtotal and manual_gtotal.strip() else grand_total_amt
        trip_sheet.save()
        
        messages.success(request, f"Trip sheet for {trip_sheet.client_name} updated successfully.")
        
        if hasattr(trip_sheet, 'invoice'):
            messages.info(request, "Trip Sheet updated! Please review the new totals and save the Invoice.")
            return redirect('generate_invoice', trip_id=trip_sheet.id)
            
        return redirect('trip_sheets')
        
    drivers = Driver.objects.all()
    vehicles = VehicleRate.objects.all()
    context = {
        'active_tab': 'trip_sheets',
        'trip': trip_sheet,
        'drivers': drivers,
        'vehicles': vehicles,
        'today_date': trip_sheet.start_date.strftime('%Y-%m-%d') if trip_sheet.start_date else timezone.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'billing/edit_trip_sheet.html', context)


@login_required
def delete_trip_sheet_view(request, trip_id):
    trip = get_object_or_404(TripSheet, id=trip_id)
    trip.delete()
    messages.success(request, "Trip sheet deleted successfully.")
    return redirect('trip_sheets')


@login_required
def generate_invoice_view(request, trip_id):
    trip = get_object_or_404(TripSheet, id=trip_id)
    existing_invoice = getattr(trip, 'invoice', None)
        
    clients = Client.objects.all()
    
    if request.method == 'POST':
        client_id = request.POST.get('client_id')
        new_client_name = request.POST.get('new_client_name', '').strip()
        client_address = request.POST.get('client_address', '').strip()
        client_gst = request.POST.get('client_gst', '').strip()
        client_phone = request.POST.get('client_phone', '').strip()
        company_code = request.POST.get('company_code', '').strip()
        
        # Provider Details
        provider_name = request.POST.get('provider_name', 'DIVINE TRAVELS')
        provider_address = request.POST.get('provider_address', '')
        provider_contact = request.POST.get('provider_contact', '')
        provider_email = request.POST.get('provider_email', '')
        provider_gst = request.POST.get('provider_gst', '')
        provider_pan = request.POST.get('provider_pan', 'AQSPK9476G')
        provider_bank_details = request.POST.get('provider_bank_details', '')
        sac_code = request.POST.get('sac_code', '996601')
        
        # Billed To Names
        billed_client_name = request.POST.get('billed_client_name', '')
        billed_customer_name = request.POST.get('billed_customer_name', '')
        
        # Financials
        subtotal = Decimal(request.POST.get('subtotal') or '0.00')
        gst_rate = Decimal(request.POST.get('gst_rate') or '0.00')
        cgst_rate = gst_rate / Decimal('2.0')
        sgst_rate = gst_rate / Decimal('2.0')
        igst_rate = Decimal('0.00')
        
        gst_amount = Decimal(request.POST.get('gst_amount') or '0.00')
        cgst_amount = gst_amount / Decimal('2.0')
        sgst_amount = gst_amount / Decimal('2.0')
        igst_amount = Decimal('0.00')
        
        grand_total = Decimal(request.POST.get('grand_total') or '0.00')
        
        # Resolve Client
        selected_client = None
        if client_id:
            selected_client = get_object_or_404(Client, id=client_id)
            c_name = selected_client.name
            c_addr = selected_client.address
            c_gst = selected_client.gst_number
            c_code = selected_client.company_code
        else:
            c_name = new_client_name
            c_addr = client_address
            c_gst = client_gst
            c_code = company_code
            
            # Save new client for future use
            if new_client_name:
                selected_client, created = Client.objects.get_or_create(
                    name=new_client_name,
                    defaults={
                        'contact_number': client_phone,
                        'address': client_address,
                        'gst_number': client_gst,
                        'company_code': company_code
                    }
                )
                
        # Create or Update Invoice
        if existing_invoice:
            existing_invoice.client = selected_client
            existing_invoice.provider_name = provider_name
            existing_invoice.provider_address = provider_address
            existing_invoice.provider_contact = provider_contact
            existing_invoice.provider_email = provider_email
            existing_invoice.provider_gst = provider_gst
            existing_invoice.provider_pan = provider_pan
            existing_invoice.provider_bank_details = provider_bank_details
            existing_invoice.sac_code = sac_code
            existing_invoice.client_name_snapshot = c_name
            existing_invoice.client_address_snapshot = c_addr
            existing_invoice.client_gst_snapshot = c_gst
            existing_invoice.company_code_snapshot = c_code
            existing_invoice.billed_client_name = billed_client_name
            existing_invoice.billed_customer_name = billed_customer_name
            existing_invoice.subtotal = subtotal
            existing_invoice.cgst_rate = cgst_rate
            existing_invoice.sgst_rate = sgst_rate
            existing_invoice.igst_rate = igst_rate
            existing_invoice.cgst_amount = cgst_amount
            existing_invoice.sgst_amount = sgst_amount
            existing_invoice.igst_amount = igst_amount
            existing_invoice.grand_total = grand_total
            existing_invoice.save()
            messages.success(request, f"Invoice {existing_invoice.invoice_number:03d} updated successfully.")
            return redirect('view_invoice', invoice_id=existing_invoice.id)
        else:
            invoice = Invoice.objects.create(
                trip_sheet=trip,
                client=selected_client,
                provider_name=provider_name,
                provider_address=provider_address,
                provider_contact=provider_contact,
                provider_email=provider_email,
                provider_gst=provider_gst,
                provider_pan=provider_pan,
                provider_bank_details=provider_bank_details,
                sac_code=sac_code,
                client_name_snapshot=c_name,
                client_address_snapshot=c_addr,
                client_gst_snapshot=c_gst,
                company_code_snapshot=c_code,
                billed_client_name=billed_client_name,
                billed_customer_name=billed_customer_name,
                subtotal=subtotal,
                cgst_rate=cgst_rate,
                sgst_rate=sgst_rate,
                igst_rate=igst_rate,
                cgst_amount=cgst_amount,
                sgst_amount=sgst_amount,
                igst_amount=igst_amount,
                grand_total=grand_total
            )
            messages.success(request, f"Invoice {invoice.invoice_number:03d} generated successfully.")
            return redirect('view_invoice', invoice_id=invoice.id)

    raw_bank_details = Invoice.objects.exclude(provider_bank_details__isnull=True).exclude(provider_bank_details__exact='').values_list('provider_bank_details', flat=True)
    bank_details_list = []
    seen_details = set()
    for bd in raw_bank_details:
        norm_bd = bd.strip().replace('\r\n', '\n')
        if norm_bd not in seen_details:
            seen_details.add(norm_bd)
            bank_details_list.append(norm_bd)
    
    last_invoice = Invoice.objects.order_by('-created_at').first()

    context = {
        'active_tab': 'trip_sheets',
        'trip': trip,
        'clients': clients,
        'existing_invoice': existing_invoice,
        'last_invoice': last_invoice,
        'bank_details_list': bank_details_list,
        'existing_gst_rate': (existing_invoice.cgst_rate + existing_invoice.sgst_rate) if existing_invoice else 0,
        'today_date': existing_invoice.invoice_date.strftime('%Y-%m-%d') if existing_invoice else timezone.now().strftime('%Y-%m-%d'),
    }
    return render(request, 'billing/generate_invoice.html', context)


@login_required
def view_invoice_view(request, invoice_id):
    from num2words import num2words
    invoice = get_object_or_404(Invoice, id=invoice_id)
    grand_total_words = ""
    if invoice.grand_total > 0:
        grand_total_words = num2words(invoice.grand_total, lang='en_IN').title() + " Rupees Only"

    context = {
        'active_tab': 'billing',
        'invoice': invoice,
        'grand_total_words': grand_total_words,
    }
    return render(request, 'billing/view_invoice.html', context)


@login_required
def billing_view(request):
    """
    Billing Tab. Displays all generated invoices.
    """
    from django.db.models import Q
    invoices = Invoice.objects.all().order_by('-invoice_number')
    
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', 'all')
    
    if status == 'pending':
        invoices = invoices.filter(payment_status='PENDING')
    elif status == 'completed':
        invoices = invoices.filter(payment_status='COMPLETED')

    if query:
        q_objects = Q(client_name_snapshot__icontains=query) | \
                    Q(grand_total__icontains=query) | \
                    Q(invoice_date__icontains=query)
        
        # Extract digits from query to search exact integer fields (e.g. "003" or "INV-003" -> 3)
        query_digits = ''.join(filter(str.isdigit, query))
        if query_digits:
            num = int(query_digits)
            q_objects |= Q(invoice_number=num) | Q(trip_sheet__trip_sheet_number=num)
            
        invoices = invoices.filter(q_objects)
        
    start_date_q = request.GET.get('start_date', '').strip()
    end_date_q = request.GET.get('end_date', '').strip()
    
    if start_date_q and end_date_q:
        invoices = invoices.filter(invoice_date__range=[start_date_q, end_date_q])
    elif start_date_q:
        invoices = invoices.filter(invoice_date__gte=start_date_q)
    elif end_date_q:
        invoices = invoices.filter(invoice_date__lte=end_date_q)
        
    context = {
        'active_tab': 'billing',
        'invoices': invoices,
        'status_filter': status,
    }
    return render(request, 'billing/billing.html', context)


@login_required
def update_invoice_payment(request, invoice_id):
    if request.method == 'POST':
        invoice = get_object_or_404(Invoice, id=invoice_id)
        status = request.POST.get('payment_status')
        proof = request.FILES.get('payment_proof')
        
        if status in ['PENDING', 'COMPLETED']:
            invoice.payment_status = status
            
        if proof:
            invoice.payment_proof = proof
            
        invoice.save()
        messages.success(request, f"Payment status for Invoice #{invoice.invoice_number:03d} updated to {status}.")
        
    return redirect('billing')


@login_required
def delete_invoice_view(request, invoice_id):
    from .models import Invoice
    invoice = get_object_or_404(Invoice, id=invoice_id)
    trip_sheet = invoice.trip_sheet
    invoice_num = invoice.invoice_number
    
    # Delete the invoice
    invoice.delete()
    
    # If a trip sheet is linked, delete it as well
    if trip_sheet:
        trip_sheet.delete()
        messages.success(request, f"Invoice #{invoice_num:03d} and its related Trip Sheet have been deleted.")
    else:
        messages.success(request, f"Invoice #{invoice_num:03d} has been deleted.")
        
    return redirect('billing')

@login_required
def distributor_accounts_view(request):
    """
    Distributor Accounts Tab - Shows list of Distributors and their total balances.
    """
    from django.db.models import Q
    from .models import Distributor
    
    # Process creating a new distributor
    if request.method == 'POST':
        name = request.POST.get('distributor_name', '').strip()
        if name:
            Distributor.objects.get_or_create(name=name)
            messages.success(request, f"Distributor '{name}' added successfully.")
        return redirect('distributor_accounts')
    
    distributors = Distributor.objects.all().order_by('name')
    
    query = request.GET.get('q', '').strip()
    if query:
        distributors = distributors.filter(name__icontains=query)

    context = {
        'active_tab': 'distributor_accounts',
        'distributors': distributors,
        'search_query': query,
    }
    return render(request, 'billing/distributor_accounts.html', context)


@login_required
def distributor_passbook_view(request, distributor_id):
    """
    The Ledger/Passbook view for a specific distributor.
    """
    from django.db.models import Q
    from .models import Distributor, DistributorTransaction
    
    distributor = get_object_or_404(Distributor, id=distributor_id)
    
    account_filter = request.GET.get('account', '29')
    if account_filter == 'ALL':
        account_filter = '29'
    
    # Calculate running balance across transactions chronologically
    transactions_qs = distributor.transactions.all().order_by('date', 'created_at')
    
    transactions_qs = transactions_qs.filter(account=account_filter)
        
    transactions_list = list(transactions_qs)
    running_balance = Decimal('0.00')
    
    for txn in transactions_list:
        if txn.transaction_type == 'ADVANCE':
            running_balance += txn.amount
        else:
            running_balance -= txn.amount
        txn.snapshot_balance = running_balance
        
    # Reverse so newest is at the top
    transactions_list.reverse()
    
    # Now apply filters in Python (so snapshot_balance remains correct)
    query = request.GET.get('q', '').strip()
    start_date_q = request.GET.get('start_date', '').strip()
    end_date_q = request.GET.get('end_date', '').strip()
    
    if start_date_q:
        start_dt = timezone.datetime.strptime(start_date_q, '%Y-%m-%d').date()
        transactions_list = [t for t in transactions_list if t.date >= start_dt]
    if end_date_q:
        end_dt = timezone.datetime.strptime(end_date_q, '%Y-%m-%d').date()
        transactions_list = [t for t in transactions_list if t.date <= end_dt]
        
    if query:
        query_lower = query.lower()
        transactions_list = [
            t for t in transactions_list 
            if query_lower in (t.notes or '').lower() 
            or query_lower in str(t.amount)
            or query_lower in t.get_transaction_type_display().lower()
        ]

    # Handle Print/Download Request
    is_download = request.GET.get('download') == '1'
    with_proof = request.GET.get('with_proof') == '1'
    
    if is_download:
        context = {
            'distributor': distributor,
            'transactions': transactions_list,
            'current_balance': running_balance, # Latest balance for filtered account
            'with_proof': with_proof,
            'start_date': start_date_q,
            'end_date': end_date_q,
            'account_filter': account_filter,
        }
        return render(request, 'billing/distributor_statement_print.html', context)
    
    context = {
        'active_tab': 'distributor_accounts',
        'distributor': distributor,
        'transactions': transactions_list,
        'current_balance': running_balance,
        'today_date': timezone.now().strftime('%Y-%m-%d'),
        'search_query': query,
        'start_date': start_date_q,
        'end_date': end_date_q,
        'account_filter': account_filter,
    }
    return render(request, 'billing/distributor_passbook.html', context)


@login_required
def create_distributor_transaction(request, distributor_id):
    """
    Handle creating an Advance or a Repayment for a distributor.
    """
    from .models import Distributor, DistributorTransaction
    
    distributor = get_object_or_404(Distributor, id=distributor_id)
    
    if request.method == 'POST':
        txn_type = request.POST.get('transaction_type')
        account = request.POST.get('account', 'OTHER')
        date = request.POST.get('date') or timezone.now().date()
        amount = request.POST.get('amount')
        notes = request.POST.get('notes', '').strip()
        proof = request.FILES.get('payment_proof')
        
        if txn_type in ['ADVANCE', 'REPAYMENT'] and amount:
            DistributorTransaction.objects.create(
                distributor=distributor,
                transaction_type=txn_type,
                account=account,
                date=date,
                amount=amount,
                notes=notes,
                payment_proof=proof if txn_type == 'REPAYMENT' else None
            )
            verb = "Advance received" if txn_type == 'ADVANCE' else "Repayment made"
            messages.success(request, f"{verb} of ₹{amount} recorded successfully.")
        else:
            messages.error(request, "Invalid transaction details.")
            
    return redirect('distributor_passbook', distributor_id=distributor.id)
