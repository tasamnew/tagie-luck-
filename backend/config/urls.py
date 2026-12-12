from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.http import JsonResponse
from django.views.static import serve
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def root_status(request):
    return JsonResponse({'status': 'ok', 'api': '/api/'})


urlpatterns = [
    path('', root_status, name='root-status'),
    path('admin/', admin.site.urls),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/products/', include('apps.products.urls')),
    path('api/campaigns/', include('apps.campaigns.urls')),
    path('api/tickets/', include('apps.tickets.urls')),
    path('api/payments/', include('apps.payments.urls')),
    path('api/draws/', include('apps.draws.urls')),
    path('api/notifications/', include('apps.notifications.urls')),
    path('api/support/', include('apps.support.urls')),
    path('api/compliance/', include('apps.compliance.urls')),
    path('api/admin/reports/', include('apps.auditlog.urls')),
]

# Serve local media (Render disk / development). When Supabase storage is
# active, image URLs point directly at Supabase and this route only serves the
# local mirror (or legacy files already on disk).
urlpatterns += [
    re_path(
        r'^media/(?P<path>.*)$',
        serve,
        {'document_root': settings.MEDIA_ROOT},
    ),
]
