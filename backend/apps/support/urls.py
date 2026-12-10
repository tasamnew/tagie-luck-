from django.urls import path
from .views import MySupportTicketsView, AdminSupportTicketListView
urlpatterns = [
    path('mine/', MySupportTicketsView.as_view(), name='my-support-tickets'),
    path('admin/', AdminSupportTicketListView.as_view(), name='admin-support-tickets'),
]
