from django.urls import path
from .views import (
    InitiatePaymentView, SandboxConfirmPaymentView, ManualVerifyPaymentView,
    MyPaymentsView, AdminPaymentListView, PaymentConfigView,
    PaymentMethodListView, AdminPaymentMethodListCreateView, AdminPaymentMethodDetailView,
    SubmitPaymentProofView, ApprovePaymentView, RejectPaymentView,
)

urlpatterns = [
    path('initiate/', InitiatePaymentView.as_view(), name='payment-initiate'),
    path('submit-proof/', SubmitPaymentProofView.as_view(), name='payment-submit-proof'),
    path('<int:pk>/sandbox-confirm/', SandboxConfirmPaymentView.as_view(), name='payment-sandbox-confirm'),
    path('<int:pk>/approve/', ApprovePaymentView.as_view(), name='payment-approve'),
    path('<int:pk>/reject/', RejectPaymentView.as_view(), name='payment-reject'),
    path('<int:pk>/manual-verify/', ManualVerifyPaymentView.as_view(), name='payment-manual-verify'),
    path('mine/', MyPaymentsView.as_view(), name='my-payments'),
    path('admin/', AdminPaymentListView.as_view(), name='admin-payments'),
    path('methods/', PaymentMethodListView.as_view(), name='payment-methods'),
    path('admin/methods/', AdminPaymentMethodListCreateView.as_view(), name='admin-payment-methods'),
    path('admin/methods/<int:pk>/', AdminPaymentMethodDetailView.as_view(), name='admin-payment-method-detail'),
    path('config/', PaymentConfigView.as_view(), name='payment-config'),
]
