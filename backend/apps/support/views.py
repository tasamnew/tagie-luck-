from rest_framework import generics, permissions
from .models import SupportTicket, SupportMessage
from .serializers import SupportTicketSerializer, SupportMessageSerializer

class MySupportTicketsView(generics.ListCreateAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return SupportTicket.objects.filter(user=self.request.user).order_by('-created_at')
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class AdminSupportTicketListView(generics.ListAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = SupportTicket.objects.select_related('user').prefetch_related('messages').all().order_by('-created_at')
    filterset_fields = ['status', 'priority']
    search_fields = ['subject', 'message', 'user__username', 'user__email']
