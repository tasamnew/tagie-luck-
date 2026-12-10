from django.contrib import admin
from .models import Payment, Refund, PaymentMethod

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ('name', 'provider_type', 'account_holder_name', 'account_number', 'is_active')
    list_filter = ('provider_type', 'is_active')
    search_fields = ('name', 'account_holder_name', 'account_number')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('transaction_reference', 'user', 'campaign', 'payment_method', 'amount', 'quantity', 'status', 'is_demo', 'created_at')
    list_filter = ('status', 'provider', 'is_demo')
    search_fields = ('transaction_reference', 'provider_transaction_id', 'customer_transaction_reference', 'user__username')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ('reference', 'payment', 'amount', 'status', 'created_at')
