from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import HouseholdViewSet, HouseholdMemberViewSet, VulnerabilityViewSet

router = DefaultRouter()
router.register(r'households', HouseholdViewSet, basename='households')
router.register(r'household-members', HouseholdMemberViewSet, basename='household-members')
router.register(r'vulnerability-indicators', VulnerabilityViewSet, basename='vulnerability')

urlpatterns = [
    path('', include(router.urls)),
]
