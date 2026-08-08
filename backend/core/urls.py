from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BarangayViewSet, DisasterViewSet, AuditLogViewSet, public_stats

router = DefaultRouter()
router.register(r'barangays', BarangayViewSet)
router.register(r'disasters', DisasterViewSet)
router.register(r'audit-logs', AuditLogViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('public-stats/', public_stats, name='public-stats'),
]
