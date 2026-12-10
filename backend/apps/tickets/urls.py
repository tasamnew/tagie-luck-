from django.urls import path
from .views import MyTicketsView, AdminTicketListView

urlpatterns = [
    path('mine/', MyTicketsView.as_view(), name='my-tickets'),
    path('admin/', AdminTicketListView.as_view(), name='admin-tickets'),
]
