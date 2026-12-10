from rest_framework import serializers
from .models import LegalAuthorization

class LegalAuthorizationSerializer(serializers.ModelSerializer):
    is_valid = serializers.BooleanField(read_only=True)
    class Meta:
        model = LegalAuthorization
        fields = [
            'id', 'name', 'authority_name', 'reference_number', 'description', 'status',
            'valid_from', 'valid_to', 'document', 'verified_by', 'verified_at', 'notes', 'is_valid', 'created_at'
        ]
        read_only_fields = ['verified_by', 'verified_at', 'created_at']
