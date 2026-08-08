from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import HazardMapViewSet, public_maps

router = DefaultRouter()
router.register(r'hazard-maps', HazardMapViewSet, basename='hazard-maps')

urlpatterns = [
    path('', include(router.urls)),
    path('public/hazard-maps/', public_maps, name='public-maps'),
]
