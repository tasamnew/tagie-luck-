from django.urls import path
from .views import DashboardStatsView, AuditLogListView

urlpatterns = [
    path('dashboard/', DashboardStatsView.as_view(), name='admin-dashboard-stats'),
    path('audit-logs/', AuditLogListView.as_view(), name='audit-log-list'),
]
