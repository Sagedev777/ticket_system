from django.urls import path
from . import views

app_name = 'tickets'

urlpatterns = [
    path('', views.ticket_list, name='ticket_list'),
    path('create/', views.ticket_create, name='ticket_create'),
    path('<int:pk>/', views.ticket_detail, name='ticket_detail'),
    path('<int:pk>/edit/', views.ticket_edit, name='ticket_edit'),
    path('<int:pk>/delete/', views.ticket_delete, name='ticket_delete'),
    path('<int:pk>/toggle-check/', views.toggle_check_status, name='toggle_check_status'),
    path('<int:pk>/toggle-active/', views.toggle_active_status, name='toggle_active_status'),
    path('bulk-check-in/', views.bulk_check_in, name='bulk_check_in'),
    path('<int:pk>/print/', views.print_ticket, name='print_ticket'),
    path('print-list/', views.print_ticket_list, name='print_ticket_list'),
    path('print-list/advanced/', views.print_ticket_list_advanced, name='print_ticket_list_advanced'),
    path('import/', views.import_tickets, name='import_tickets'),
    path('download-template/<str:file_type>/', views.download_template, name='download_template'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('stats/checkin/', views.checkin_stats, name='checkin_stats'),
]