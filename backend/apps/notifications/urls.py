from django.urls import path
from .views import MyNotificationsView, MarkNotificationReadView, MarkAllReadView
urlpatterns = [
    path('mine/', MyNotificationsView.as_view(), name='my-notifications'),
    path('<int:pk>/read/', MarkNotificationReadView.as_view(), name='notification-read'),
    path('read-all/', MarkAllReadView.as_view(), name='notifications-read-all'),
]
