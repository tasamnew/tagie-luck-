from rest_framework.routers import DefaultRouter
from .views import LegalAuthorizationViewSet
router = DefaultRouter()
router.register('authorizations', LegalAuthorizationViewSet, basename='legal-authorization')
urlpatterns = router.urls
