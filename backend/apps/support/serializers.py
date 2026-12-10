from rest_framework import serializers
from .models import SupportTicket, SupportMessage

class SupportMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    class Meta:
        model = SupportMessage
        fields = ['id', 'sender', 'sender_name', 'message', 'is_staff_reply', 'created_at']
        read_only_fields = ['sender', 'is_staff_reply', 'created_at']

class SupportTicketSerializer(serializers.ModelSerializer):
    messages = SupportMessageSerializer(many=True, read_only=True)
    class Meta:
        model = SupportTicket
        fields = ['id', 'subject', 'message', 'status', 'priority', 'assigned_to', 'messages', 'created_at', 'updated_at']
        read_only_fields = ['status', 'assigned_to', 'created_at', 'updated_at']
