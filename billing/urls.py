from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_view, name='index'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # Daily Booking Entries & Installments
    path('daily-bookings/', views.daily_bookings_view, name='daily_bookings'),
    path('daily-bookings/create/', views.create_booking_view, name='create_booking'),
    path('daily-bookings/<int:booking_id>/', views.booking_detail_view, name='booking_detail'),
    path('daily-bookings/<int:booking_id>/edit/', views.edit_booking_view, name='edit_booking'),
    path('daily-bookings/<int:booking_id>/add-installment/', views.add_installment_view, name='add_installment'),
    path('daily-bookings/<int:booking_id>/mark-fully-paid/', views.mark_fully_paid_view, name='mark_fully_paid'),
    path('daily-bookings/<int:booking_id>/delete/', views.delete_booking_view, name='delete_booking'),
    
    # Reports
    path('reports/', views.reports_view, name='reports'),
    
    # Trip Sheets
    path('trip-sheets/', views.trip_sheets_view, name='trip_sheets'),
    path('trip-sheets/create/', views.create_trip_sheet_view, name='create_trip_sheet'),
    path('trip-sheets/<int:trip_id>/', views.view_trip_sheet_view, name='view_trip_sheet'),
    path('trip-sheets/<int:trip_id>/edit/', views.edit_trip_sheet_view, name='edit_trip_sheet'),
    path('trip-sheets/<int:trip_id>/delete/', views.delete_trip_sheet_view, name='delete_trip_sheet'),
    path('trip-sheets/<int:trip_id>/generate-invoice/', views.generate_invoice_view, name='generate_invoice'),
    
    path('invoices/<int:invoice_id>/view/', views.view_invoice_view, name='view_invoice'),
    
    # Other Tabs
    path('billing/', views.billing_view, name='billing'),
    path('invoices/<int:invoice_id>/update-payment/', views.update_invoice_payment, name='update_invoice_payment'),
    path('invoices/<int:invoice_id>/delete/', views.delete_invoice_view, name='delete_invoice'),
    
    # Distributor Accounts
    path('distributor-accounts/', views.distributor_accounts_view, name='distributor_accounts'),
    path('distributor-accounts/<int:distributor_id>/', views.distributor_passbook_view, name='distributor_passbook'),
    path('distributor-accounts/<int:distributor_id>/transaction/', views.create_distributor_transaction, name='create_distributor_transaction'),
]
