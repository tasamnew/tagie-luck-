from rest_framework import viewsets, permissions
from .models import LegalAuthorization
from .serializers import LegalAuthorizationSerializer

class LegalAuthorizationViewSet(viewsets.ModelViewSet):
    queryset = LegalAuthorization.objects.all().order_by('-created_at')
    serializer_class = LegalAuthorizationSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['status']
    search_fields = ['name', 'authority_name', 'reference_number']
