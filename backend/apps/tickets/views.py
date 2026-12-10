from rest_framework import generics, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Ticket
from .serializers import TicketSerializer


class MyTicketsView(generics.ListAPIView):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status', 'campaign', 'is_demo']
    ordering_fields = ['created_at']

    def get_queryset(self):
        return Ticket.objects.filter(user=self.request.user).select_related('campaign', 'campaign__product', 'payment', 'campaign__draw_record', 'campaign__draw_record__winner').order_by('-created_at')


class AdminTicketListView(generics.ListAPIView):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = Ticket.objects.select_related('campaign', 'campaign__product', 'user', 'payment', 'campaign__draw_record', 'campaign__draw_record__winner').all().order_by('-created_at')
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'campaign', 'is_demo']
    search_fields = ['ticket_number', 'user__username', 'user__email', 'campaign__title']
    ordering_fields = ['created_at']
